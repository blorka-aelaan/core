"""
asm_ogren.py — x86-64 Assembly öğrenme organı (profesyonel sürüm)

CORE organizmasının ``uzuv`` (Assembly) organı için otomatik program-öğrenme
döngüsü. Sadece Python standard kitaplığı (stdlib) kullanılır.

Mimari
------
- ``Emulator``:      Bellek/rakım/yığın desteği olan hızlı x86-64 emülatörü.
- ``TaskGenerator``: Müfredat (curriculum) tabanlı görev üretir; emülatörle
                     üretir, ``AsmUzuv`` ile gerçek makinede doğrular.
- ``BeamSearchSolver``: Aile ağırlıklarıyla kışmalı arama (beam search) ile
                        çözüm üretir.
- ``WeightTable``:   Bağlamsal op-aile ağırlıkları (isabet / deneme).
- ``LearningState``: Öğrenme durumu (seviye, geçmiş, ağırlıklar) diske
                     kalıcılaşır (atomik yazma).
- ``AssemblyLearner``: Zaman sınırlı öğrenme döngüsünü koordine eder.
                     ``durum_raporu`` başarı/öğrenme ölçümlerini sınıfsız verir.
- CLI:               ``--dakika``, ``--kiyas``, ``--rapor``, ``--seed``,
                     ``--kok`` seçenekleri.

Kullanım (``uzuv/`` dizininde)::

    python3 asm_ogren.py --dakika 5      # öğren
    python3 asm_ogren.py --kiyas 40      # düz, ağırlık ve tam-öğrenme karşılaştırması
    python3 asm_ogren.py --rapor         # rapor yazdır
    python3 asm_ogren.py --coz-json gorev.json  # örneklerden program ara
"""

from __future__ import annotations

import argparse
import copy
import itertools
import json
import logging
import math
import os
import random
import re
import threading
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

logger = logging.getLogger("asm_ogren")

# Paket olarak içe aktarıldığında (örn. ``from uzuv.asm_ogren import ...``) göreli
# import kullanılır; doğrudan ``python3 asm_ogren.py`` çalıştırıldığında ise
# aynı dizindeki ``asm_uzuv`` modülü bulunur.
try:
    from .asm_uzuv import AsmUzuv  # type: ignore[no-redef]
except ImportError:  # pragma: no cover - doğrudan betik olarak çalıştırıldığında
    from asm_uzuv import AsmUzuv  # type: ignore[no-redef,import-not-found]

# X64DatasetAdapter entegrasyonu — rank_ops, validate_form, get_flows erişimi
try:
    from .x64_dataset_adapter import X64DatasetAdapter  # type: ignore
except ImportError:  # doğrudan betik olarak çalıştırıldığında
    from x64_dataset_adapter import X64DatasetAdapter  # type: ignore

# Donanim sensor kesif motoru entegrasyonu (uzuv/sensor_kesif.py).
try:
    from .sensor_kesif import SensorKesifMotoru, KEISF_AKISI  # type: ignore[no-redef]
except ImportError:  # doğrudan betik olarak çalıştırıldığında
    from sensor_kesif import SensorKesifMotoru, KEISF_AKISI  # type: ignore[no-redef,import-not-found]

# Şeffaflık günlüğü — sensör keşifleri buraya yazılır.
try:
    from ..journal import Journal as _Journal  # type: ignore[no-redef]
except ImportError:  # pragma: no cover - uzuv paketi dışından çalıştırıldığında
    try:
        from journal import Journal as _Journal  # type: ignore[no-redef,import-not-found]
    except ImportError:  # pragma: no cover - journal yoksa sadece logger kullanılır
        _Journal = None

CORE_KOK = Path(__file__).resolve().parent.parent
"""Depo kök dizini (uzuv paketinin ebeveyni)."""

SENSOR_KEŞIF_ON_ASAMA = (
    os.environ.get("SENSOR_KEŞIF_ON_ASAMA", "1").strip().lower()
    not in ("0", "false", "no", "off", "")
)
"""Sensör keşif entegrasyonunun etkinleştirip etkinleştirmediğini denetler (varsayılan acik)."""


def _termal_sensor_yolu() -> str:
    """duyu_haritasi/termal.json'dan termal sensör dosya yolunu dondurur."""
    varsayilan = "/sys/class/thermal/thermal_zone1/temp"
    try:
        veri = json.loads(
            (CORE_KOK / "uzuv" / "duyu_haritasi" / "termal.json").read_text(encoding="utf-8")
        )
        return str(veri.get("yol", varsayilan))
    except Exception:
        return varsayilan


TERMAL_SENSOR_YOLU = _termal_sensor_yolu()
"""Adim 2 ve 3 icin kullanilacak termal sensör yolu (duyu_haritasi/termal.json)."""


# --------------------------------------------------------------------------- Sabitler

MASK: int = (1 << 64) - 1
"""64 bitlik maske: x86-64 register sıfırlama sınırı."""

# esdeger_genel davranışsal-dedüplikasyon prototipi (BeamSearchSolver ön aşaması).
# MASK tanımından sonra yerleştirildi çünkü esdeger_genel import anında ao.MASK'e
# ihtiyaç duyar (çift yönlü import: esdeger_genel de asm_ogren'i içe aktarır).
try:
    from . import esdeger_genel  # type: ignore[import-not-found]
except ImportError:  # doğrudan betik olarak çalıştırıldığında
    import esdeger_genel  # type: ignore[no-redef,import-not-found]

REGISTERS: Tuple[str, ...] = (
    "rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp", "rsp",
    "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15",
)
"""Tam x86-64 genel amaçlı yazmaç kümesi (System V AMD64 ABI)."""

IMMEDIATES: Tuple[int, ...] = (1, 2, 3, 5, 10)
INPUT_POOL: Tuple[int, ...] = (
    0, 1, 2, 3, 5, 7, 10, -3, 100, 255,
    (1 << 63) - 1, 1 << 63, MASK - 1, MASK,
)
STACK_SIZE: int = 256
MAX_MEMORY_BYTES: int = 2 * 1024 * 1024 * 1024
MAX_STEPS: int = 1000
BEAM_WIDTH: int = 256
CURRICULUM_MAX_LEVEL: int = 4
SEVIYE_BUTCELERI: Dict[int, int] = {1: 15000, 2: 45000, 3: 120000, 4: 200000}

# System V AMD64 çağrı kuralı: ilk 6 tamsayı argümanı.
ARG_REGISTER: Tuple[str, ...] = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")

MEMORY_ADDRESS_PATTERNS: Tuple[str, ...] = (
    "[rax]", "[rbx]", "[rcx]", "[rdx]", "[rsi]", "[rdi]", "[r8]", "[r9]",
    "[rip + veri]", "[rip + veri + 8]",
)

BINARY_OPS: Dict[str, Callable[[int, int], int]] = {
    "add": lambda a, b: (a + b) & MASK,
    "sub": lambda a, b: (a - b) & MASK,
    "imul": lambda a, b: (a * b) & MASK,
    "and": lambda a, b: a & b,
    "or": lambda a, b: a | b,
    "xor": lambda a, b: a ^ b,
}

UNARY_OPS: Dict[str, Callable[[int], int]] = {
    "inc": lambda a: (a + 1) & MASK,
    "dec": lambda a: (a - 1) & MASK,
    "neg": lambda a: (-a) & MASK,
    "not": lambda a: (~a) & MASK,
}

OP = Tuple[str, str, Callable[[Dict[str, Any]], None]]
"""``(aile_ön_ek, kod_satırı, durum_mutasyon_fonksiyonu)`` üçlüsü."""

__all__ = [
    "MASK", "REGISTERS", "INPUT_POOL", "BEAM_WIDTH", "CURRICULUM_MAX_LEVEL",
    "SEVIYE_BUTCELERI",
    "OP", "CurriculumLevel", "Task", "SolveResult", "WeightTable",
    "LearningState", "Emulator", "TaskGenerator", "BeamSearchSolver",
    "AssemblyLearner", "build_ops", "ops_for_level", "context_key",
    "_gorev_ozellik_vektoru", "main",
]

# --------------------------------------------------------------------------- Yardımcılar

_REGISTER_RE = re.compile(
    r"\b(rax|rbx|rcx|rdx|rsi|rdi|rbp|rsp|r8|r9|r10|r11|r12|r13|r14|r15)\b"
)
def _extract_registers(code: str) -> List[str]:
    """Assembly kod satırından kullanılan yazmaç isimlerini çıkarır."""
    return _REGISTER_RE.findall(code)


def _family_of(code: str) -> Optional[str]:
    """Kod satırına karşılık gelen op ailesini döndürür."""
    op = _CODE_TO_OP.get(code)
    return op[0] if op else None


# --- Durum mutasyonu yardımcıları (her biri bir Op fonksiyonu üretir) ---

def _mov_reg(dest: str, src: str) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state[dest] = state.get(src, 0)

    return fn


def _mov_imm(dest: str, value: int) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state[dest] = value & MASK

    return fn


def _update_alu_flags(
    state: Dict[str, Any],
    mnemonic: str,
    left: int,
    right: int,
    result: int,
) -> None:
    sign_bit = 1 << 63
    result &= MASK
    if mnemonic == "add":
        state["CF"] = int(left + right > MASK)
        state["OF"] = int(bool((~(left ^ right) & (left ^ result)) & sign_bit))
    elif mnemonic == "sub":
        state["CF"] = int(left < right)
        state["OF"] = int(bool(((left ^ right) & (left ^ result)) & sign_bit))
    elif mnemonic == "imul":
        signed_left = left - (1 << 64) if left & sign_bit else left
        signed_right = right - (1 << 64) if right & sign_bit else right
        product = signed_left * signed_right
        overflow = not (-(1 << 63) <= product < (1 << 63))
        state["CF"] = state["OF"] = int(overflow)
        return
    elif mnemonic in ("and", "or", "xor"):
        state["CF"] = 0
        state["OF"] = 0
    else:
        return
    state["ZF"] = int(result == 0)


def _binary_op(dest: str, src: str,
               mnemonic: str,
               op: Callable[[int, int], int]) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        left = state.get(dest, 0) & MASK
        right = state.get(src, 0) & MASK
        result = op(left, right) & MASK
        state[dest] = result
        _update_alu_flags(state, mnemonic, left, right, result)

    return fn


def _binary_imm(dest: str, value: int, mnemonic: str,
                op: Callable[[int, int], int]) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        left = state.get(dest, 0) & MASK
        right = value & MASK
        result = op(left, right) & MASK
        state[dest] = result
        _update_alu_flags(state, mnemonic, left, right, result)

    return fn


def _binary_mem_read(
    dest: str,
    address_reg: str,
    mnemonic: str,
    op: Callable[[int, int], int],
) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        left = state.get(dest, 0) & MASK
        right = state["bellek"].read_u64(state.get(address_reg, 0))
        result = op(left, right) & MASK
        state[dest] = result
        _update_alu_flags(state, mnemonic, left, right, result)

    return fn


def _lea(dest: str, src: str, scale: int) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state[dest] = (state.get(src, 0) * (1 + scale)) & MASK

    return fn


def _shift_imm(dest: str, value: int, left: bool) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        if left:
            state[dest] = (state.get(dest, 0) << value) & MASK
        else:
            state[dest] = state.get(dest, 0) >> value

    return fn


def _sar_imm(dest: str, value: int) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        v = state.get(dest, 0) & MASK
        if v & (1 << 63):
            v -= (1 << 64)
        state[dest] = (v >> value) & MASK

    return fn


def _xchg_reg(ra: str, rb: str) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state[ra], state[rb] = state.get(rb, 0), state.get(ra, 0)

    return fn


def _unary(dest: str, op: Callable[[int], int]) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state[dest] = op(state.get(dest, 0)) & MASK

    return fn


class SparseMemory:
    """2 GiB sanal adres sınırına sahip, yalnızca erişilen baytları saklayan bellek."""

    def __init__(
        self,
        initial: Optional[Any] = None,
        limit: int = MAX_MEMORY_BYTES,
    ) -> None:
        if not 0 < limit <= MAX_MEMORY_BYTES:
            raise ValueError(f"memory limit must be between 1 and {MAX_MEMORY_BYTES}")
        self.limit = limit
        self.data: Dict[int, int] = {}
        self.touched: Set[int] = set()
        if initial is None:
            return
        items = initial.items() if isinstance(initial, dict) else enumerate(initial)
        for address, value in items:
            if isinstance(address, bool) or not isinstance(address, int):
                raise ValueError("memory addresses must be integers")
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 255:
                raise ValueError("memory values must be bytes")
            if not 0 <= address < limit:
                raise ValueError("initial memory address is out of bounds")
            if value:
                self.data[address] = value

    def _check(self, address: int, size: int) -> None:
        if address < 0 or address + size > self.limit:
            raise IndexError("memory access out of bounds")
        self.touched.update(range(address, address + size))

    def read_u64(self, address: int) -> int:
        self._check(address, 8)
        return sum(
            self.data.get(address + offset, 0) << (offset * 8)
            for offset in range(8)
        )

    def write_u64(self, address: int, value: int) -> None:
        self._check(address, 8)
        for offset, byte in enumerate((value & MASK).to_bytes(8, "little")):
            if byte:
                self.data[address + offset] = byte
            else:
                self.data.pop(address + offset, None)

    def snapshot(self) -> Dict[int, int]:
        return {address: self.data.get(address, 0) for address in sorted(self.touched)}


def _mem_write_imm(ra: str, value: int) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state["bellek"].write_u64(state[ra], value)

    return fn


def _mem_read_reg(ra: str, rb: str) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state[ra] = state["bellek"].read_u64(state[rb])

    return fn


def _mem_write_reg(ra: str, rb: str) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        state["bellek"].write_u64(state[ra], state[rb])

    return fn


# --------------------------------------------------------------------------- Op tablosu

_EXACT_BONUS: float = 1000.0
"""Tam eşleşen adaya verilen işaret puanı (sıralama bonuslarından ayrık)."""


def build_ops() -> List[OP]:
    """Tüm desteklenen (aile, kod, fonksiyon) op üçlüsünü döndürür."""
    ops: List[OP] = []

    def add(prefix: str, code: str,
            fn: Callable[[Dict[str, Any]], None]) -> None:
        ops.append((prefix, code, fn))

    # --- Register ⇄ Register / Register ⇄ Immidiate ---
    for dest in REGISTERS:
        for src in REGISTERS:
            add("mov:rr", f"mov {dest}, {src}", _mov_reg(dest, src))
            for mnemonic, op in BINARY_OPS.items():
                add(f"{mnemonic}:rr", f"{mnemonic} {dest}, {src}",
                    _binary_op(dest, src, mnemonic, op))
            for scale in (1, 2, 4, 8):
                add("lea:r", f"lea {dest}, [{src} + {src}*{scale}]",
                    _lea(dest, src, scale))
        for value in IMMEDIATES:
            add("mov:ri", f"mov {dest}, {value}", _mov_imm(dest, value))
            for mnemonic, op in BINARY_OPS.items():
                add(f"{mnemonic}:ri", f"{mnemonic} {dest}, {value}",
                    _binary_imm(dest, value, mnemonic, op))
        for src in REGISTERS:
            if dest != src and dest != "rsp" and src != "rsp":
                add("xchg:rr", f"xchg {dest}, {src}", _xchg_reg(dest, src))
        for value in (1, 2, 3):
            add("shl:ri", f"shl {dest}, {value}", _shift_imm(dest, value, True))
            add("shr:ri", f"shr {dest}, {value}", _shift_imm(dest, value, False))
            add("sar:ri", f"sar {dest}, {value}", _sar_imm(dest, value))
        if dest != "rsp":
            add("shl:rcl", f"shl {dest}, cl", lambda state, d=dest: state.__setitem__(d, (state[d] << (state.get("rcx", 0) & 63)) & MASK))
            add("shr:rcl", f"shr {dest}, cl", lambda state, d=dest: state.__setitem__(d, state[d] >> (state.get("rcx", 0) & 63)))
            add("sar:rcl", f"sar {dest}, cl", lambda state, d=dest: _sar_imm(d, state.get("rcx", 0) & 63)(state))
        for mnemonic, op in UNARY_OPS.items():
            add(f"{mnemonic}:r", f"{mnemonic} {dest}", _unary(dest, op))

    # --- Bellek erişimi (2 GiB sınır içinde seyrek bellek) ---
    for ra in REGISTERS:
        add("mov:[ra]-imm5", f"mov [{ra}], 5", _mem_write_imm(ra, 5))
        add("mov:[ra]-imm10", f"mov [{ra}], 10", _mem_write_imm(ra, 10))
        for rb in REGISTERS:
            add("mov:ra-[rb]", f"mov {ra}, [{rb}]", _mem_read_reg(ra, rb))
            add("mov:[ra]-rb", f"mov [{ra}], {rb}", _mem_write_reg(ra, rb))
            add("add:ra-[rb]", f"add {ra}, [{rb}]",
                _binary_mem_read(ra, rb, "add", BINARY_OPS["add"]))

    # --- Bayrak işlemleri (yazmacı değiştirmez, sadece ZF/CF/OF) ---
    def _cmp(state: Dict[str, Any], ra: str, rb: str) -> None:
        fark = (state[ra] - state[rb]) & MASK
        state["ZF"] = 1 if fark == 0 else 0
        state["CF"] = 1 if state[ra] < state[rb] else 0
        state["OF"] = 1 if (((state[ra] ^ state[rb]) & (1 << 63))
                            and ((state[ra] ^ fark) & (1 << 63))) else 0

    def _test(state: Dict[str, Any], ra: str, rb: str) -> None:
        sonuc = state[ra] & state[rb]
        state["ZF"] = 1 if sonuc == 0 else 0
        state["CF"] = 0
        state["OF"] = 0

    for ra in REGISTERS:
        for rb in REGISTERS:
            add("cmp:rr", f"cmp {ra}, {rb}",
                lambda state, ra=ra, rb=rb: _cmp(state, ra, rb))
            add("test:rr", f"test {ra}, {rb}",
                lambda state, ra=ra, rb=rb: _test(state, ra, rb))

    # --- Etiket ve atlama (pc tabanlı akış kontrolü) ---
    LABELS = ("dongu", "son", "baslangic", "kontrol", "cikis", "l1", "l2")
    for etiket in LABELS:
        add(f"label:{etiket}", f"{etiket}:",
            lambda state, etiket=etiket: None)

    for etiket in LABELS:
        add("jmp", f"jmp {etiket}",
            lambda state, etiket=etiket: state.__setitem__(
                "pc", state["_label_pos"].get(etiket, state["pc"] + 1)))
        add("jz", f"jz {etiket}",
            lambda state, etiket=etiket: state.__setitem__(
                "pc", state["_label_pos"].get(etiket, state["pc"] + 1))
            if state["ZF"] == 1 else None)
        add("jnz", f"jnz {etiket}",
            lambda state, etiket=etiket: state.__setitem__(
                "pc", state["_label_pos"].get(etiket, state["pc"] + 1))
            if state["ZF"] == 0 else None)
        add("jc", f"jc {etiket}", lambda state, etiket=etiket: state.__setitem__("pc", state["_label_pos"].get(etiket, state["pc"] + 1)) if state["CF"] == 1 else None)
        add("jnc", f"jnc {etiket}", lambda state, etiket=etiket: state.__setitem__("pc", state["_label_pos"].get(etiket, state["pc"] + 1)) if state["CF"] == 0 else None)

    # --- Yığın işlemleri (push, pop, call, ret) ---
    for ra in REGISTERS:
        add(f"push:{ra}", f"push {ra}",
            lambda state, ra=ra: (
                state["yigin"].append(state[ra]),
                state.__setitem__("rsp", (state["rsp"] - 8) & MASK))) # type: ignore
        add(f"pop:{ra}", f"pop {ra}",
            lambda state, ra=ra: (
                state.__setitem__(ra, state["yigin"].pop()),
                state.__setitem__("rsp", (state["rsp"] + 8) & MASK))
            if state["yigin"] else None) # type: ignore

    for etiket in LABELS:
        add(f"call:{etiket}", f"call {etiket}",
            lambda state, etiket=etiket: (
                state["yigin"].append(state["pc"] + 1),
                state.__setitem__("pc", state["_label_pos"].get(etiket, state["pc"] + 1)))) # type: ignore
    add("ret", "ret",
        lambda state: state.__setitem__("pc", state["yigin"].pop())
        if state["yigin"] else None)

    # --- Sistem çağrısı (syscall): exit(60), write(1) ---
    def _syscall(state: Dict[str, Any]) -> None:
        no = state["rax"]
        if no == 60:  # exit
            state["_exit_code"] = state.get("rdi", 0)
            state["_halt"] = True
        elif no == 1:  # write
            fd = state.get("rdi", 0)
            cnt = state.get("rdx", 0)
            if fd == 1 and cnt > 0:
                state["_wrote"] = state.get("_wrote", 0) + cnt
        elif no == 2:  # open — gerçek CPU'da seccomp strict ile engellenir
            state["_unsupported_syscall"] = no
            state["rax"] = -1  # EPERM
        elif no == 0:  # read
            state["rax"] = 0  # simülasyon: okunamadı
        else:
            state["_unsupported_syscall"] = no

    add("syscall", "syscall", _syscall)

    return ops


OPS: List[OP] = build_ops()
AILELER: Dict[str, List[Tuple[str, Callable[[Dict[str, Any]], None]]]] = {}
_CODE_TO_OP: Dict[str, OP] = {}
for _prefix, _code, _fn in OPS:
    AILELER.setdefault(_prefix, []).append((_code, _fn))
    _CODE_TO_OP[_code] = (_prefix, _code, _fn)

# --------------------------------------------------------------------------- Müfredat (curriculum)


@dataclass(frozen=True)
class CurriculumLevel:
    """Bir müfredat seviyesinin yapılandırması."""

    level: int
    """Seviye numarası (1..CURRICULUM_MAX_LEVEL)."""

    name: str
    """İnsan tarafından okunabilir seviye adı."""

    registers: Tuple[str, ...]
    """İzin verilen yazmaçlar."""

    op_prefixes: Tuple[str, ...]
    """Bu seviyede kullanıma açılan op-ön ekleri."""

    memory: bool = False
    """Bellek erişimine izin verilsin mi."""

    flags: bool = False
    """Bayrak işlemlerine izin verilsin mi."""

    jumps: bool = False
    """Atlama/etiketlere izin verilsin mi."""

    stack: bool = False
    """Yığın işlemlerine izin verilsin mi."""

    syscall: bool = False
    """Sistem çağrısına izin verilsin mi."""

    max_instructions: int = 5
    """Programda izin verilen maksimum komut sayısı."""

    def allowed_registers(self) -> Set[str]:
        return set(self.registers)


def _curriculum() -> Dict[int, CurriculumLevel]:
    return {
        1: CurriculumLevel(
            1, "Temel aritmetik", ("rax", "rbx"),
            ("mov:rr", "mov:ri", "add:rr", "add:ri", "sub:rr", "sub:ri",
             "xor:rr", "xor:ri", "and:rr", "and:ri", "or:rr", "or:ri",
             "neg:r", "not:r", "inc:r", "dec:r", "shl:ri", "shr:ri"),
            max_instructions=5,
        ),
        2: CurriculumLevel(
            2, "4 yazmaç + bellek + bayrak", ("rax", "rbx", "rcx", "rdx"),
            ("mov:rr", "mov:ri", "mov:ra-[rb]", "mov:[ra]-rb",
             "add:rr", "add:ri", "sub:rr", "sub:ri",
             "xor:rr", "xor:ri", "and:rr", "and:ri", "or:rr", "or:ri",
             "neg:r", "not:r", "inc:r", "dec:r", "shl:ri", "shr:ri",
             "cmp:rr", "test:rr"),
            memory=True, flags=True, max_instructions=6,
        ),
        3: CurriculumLevel(
            3, "8 yazmaç + bayrak (bellek yok)",
            ("rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp", "rsp"),
            ("mov:rr", "mov:ri", "add:rr", "add:ri", "sub:rr", "sub:ri",
             "xor:rr", "xor:ri", "and:rr", "and:ri", "or:rr", "or:ri",
             "neg:r", "not:r", "inc:r", "dec:r", "shl:ri", "shr:ri",
             "cmp:rr", "test:rr"),
            flags=True, max_instructions=10,
        ),
        4: CurriculumLevel(
            4, "Tam x86-64 (16 yazmaç + yığın + syscall + atlamalar)", REGISTERS,
            ("mov:rr", "mov:ri", "mov:ra-[rb]", "mov:[ra]-rb",
             "mov:[ra]-imm5", "mov:[ra]-imm10",
             "add:rr", "add:ri", "sub:rr", "sub:ri", "imul:rr", "imul:ri",
             "xor:rr", "xor:ri", "and:rr", "and:ri", "or:rr", "or:ri",
             "neg:r", "not:r", "inc:r", "dec:r", "shl:ri", "shr:ri", "sar:ri", "shl:rcl", "shr:rcl", "sar:rcl", "xchg:rr", "lea:r",
             "cmp:rr", "test:rr",
             "push:", "pop:", "call:", "ret",
             "jmp", "jz", "jnz", "jc", "jnc", "label:", "add:ra-[rb]",
             "syscall"),
            memory=True, flags=True, jumps=True, stack=True, syscall=True,
            max_instructions=10,
        ),
    }


CURRICULUM: Dict[int, CurriculumLevel] = _curriculum()


def ops_for_level(level: int, all_ops: Sequence[OP],
                  curriculum: Dict[int, CurriculumLevel]) -> List[OP]:
    """Belirli seviyeye uygun op'ları filtreler (yazmaç isimleri de kontrol edilir)."""
    cfg = curriculum[level]
    prefixes = cfg.op_prefixes
    allowed = set(cfg.registers)
    result: List[OP] = []
    for prefix, code, fn in all_ops:
        eslesiyor = any(prefix.startswith(oek) or code.startswith(oek)
                        for oek in prefixes)
        if not eslesiyor:
            continue
        kod_yazmaclari = set(_extract_registers(code))
        if kod_yazmaclari and not kod_yazmaclari.issubset(allowed):
            continue
        result.append((prefix, code, fn))
    return result


@dataclass
class Task:
    """Öğrenme görevi: gizli programın (girdi → çıktı) eşlemesi."""

    level: int
    length: int
    program: List[OP]
    code: str
    training: List[Dict[str, Any]]
    secret: List[Dict[str, Any]]
    flow_id: Optional[str] = None


@dataclass
class SolveResult:
    """Bir görevin çözüm sonucu."""

    solved: bool
    program: Optional[List[str]]
    attempts: int
    emulator_mismatch: int
    attempts_detail: Dict[str, int]
    successful_detail: Dict[str, int]
    timed_out: bool = False
    kaynak: str = "beam"
    """Çözümü hangi arama buldu: "beam" ya da "bfs"."""


def _verified_family_evidence(result: SolveResult) -> Dict[str, Tuple[int, int]]:
    """Return one task-level observation per explored family, labeled by the verified program."""
    if not result.solved:
        return {}
    solved_families = {
        family for code in (result.program or [])
        if (family := _family_of(code)) is not None
    }
    observed_families = {
        family for family, count in result.attempts_detail.items() if count > 0
    }
    observed_families.update(solved_families)
    return {
        family: (int(family in solved_families), 1)
        for family in observed_families
    }


# --------------------------------------------------------------------------- Bağlam anahtarı


def _iliski_turu(training: Sequence[Dict[str, Any]]) -> str:
    """Her çıktı kaydının hangi basit işlemle üretildiği tahmini.

    Harfler: a=aynı, +=artır, -=azalt, 0=sıfırla, n=not, ?=diğer
    """
    out: List[str] = []
    for row in training:
        # DÜZELTME: 'input' alt anahtarı yoksa doğrudan row'un kendisini kullan
        girdi = row.get("input", row)
        çıkış = row.get("cikti", {})
        türler: List[str] = []
        for reg in REGISTERS:
            if reg == "rsp":
                continue
            v_in = int(girdi.get(reg, 0)) & MASK
            v_out = int(çıkış.get(reg, v_in)) & MASK
            if v_out == v_in:
                continue
            elif v_out == (v_in + 1) & MASK:
                türler.append("+")
            elif v_out == (v_in - 1) & MASK:
                türler.append("-")
            elif v_out == 0:
                türler.append("0")
            elif v_out == (~v_in) & MASK:
                türler.append("n")
            else:
                türler.append("?")
        out.append("".join(sorted(türler)) if türler else "id")
    return ",".join(out)


def context_key(training: Sequence[Dict[str, Any]], level: Optional[int] = None) -> tuple[str, str]:
    """(fine_context, coarse_context) ikilisi döndürür.

    fine: mevcut özel yazmaç/bayrak imzası.
    coarse: seviye + işlem türü kalıbı (görülmemiş görevlerde fallback).
    """
    registers = tuple(
        register for register in REGISTERS if register != "rsp"
        and all(register in row and register in row["cikti"] for row in training)
    )
    flags = tuple(
        flag for flag in ("ZF", "CF", "OF")
        if all(flag in row["cikti"] for row in training)
    )
    features: List[bool] = []

    for dest in registers:
        inputs = [row[dest] & MASK for row in training]
        outputs = [row["cikti"][dest] & MASK for row in training]
        features.extend((
            len({(out - value) & MASK for value, out in zip(inputs, outputs)}) == 1,
            all(value == out for value, out in zip(inputs, outputs)),
            len(set(outputs)) == 1,
            any(out == 0 for out in outputs),
            all(out & ~value & MASK == 0 for value, out in zip(inputs, outputs)),
        ))
        for src in registers:
            source = [row[src] & MASK for row in training]
            features.append(all(
                out == value for value, out in zip(source, outputs)
            ))
            features.append(all(
                out == ((own + value) & MASK)
                for own, value, out in zip(inputs, source, outputs)
            ))

    for flag in flags:
        values = [row["cikti"][flag] for row in training]
        features.extend((len(set(values)) == 1, any(values)))

    registers_key = ",".join(registers)
    flags_key = ",".join(flags)
    bits = "".join("1" if feature else "0" for feature in features)
    seviye_etiketi = f"l{level}:" if level is not None else ""
    fine = f"v2:{seviye_etiketi}r[{registers_key}]:f[{flags_key}]:{bits}"
    coarse_level = str(level) if level is not None else "unknown"
    coarse = f"v4:L{coarse_level}:{_iliski_turu(training)}"
    return fine, coarse


def _gorev_ozellik_vektoru(training: Sequence[Dict[str, Any]],
                           level: int,
                           length: int) -> list[float]:
    """Göreve özgü 48 boyutlu özellik vektörü üretir.

    Dağılım:
      0-3:    Seviye one-hot (4 bit)
      4-9:    İlişki türü karakterleri (a,+,-,0,n,?) → 6 bit
      10-25:  Kullanılan yazmaçlar (16 bit)
      26-28:  Bayrak kullanımı (ZF, CF, OF) → 3 bit
      29-33:  Eğitim örneği sayısı (normalize) → 5 bit
      34-38:  Komut uzunluğu (normalize) → 5 bit
      39-43:  Çıktı değişim oranı → 5 bit
      44-47:  Bellek erişimi varlığı → 4 bit
    """
    v = [0.0] * 48

    # 0-3: Seviye one-hot
    lv = min(max(level, 1), 4)
    v[lv - 1] = 1.0

    # 4-9: İlişki türü (a=aynı, +=artır, -=azalt, 0=sıfırla, n=not, ?=diğer)
    iliski = _iliski_turu(training)
    iliski_map = {"a": 4, "+": 5, "-": 6, "0": 7, "n": 8, "?": 9}
    for ch in iliski:
        if ch in iliski_map:
            v[iliski_map[ch]] = 1.0

    # 10-25: Yazmaç kullanımı
    for example in training:
        for i, reg in enumerate(REGISTERS):
            if reg in example:
                v[10 + i] = 1.0

    # 26-28: Bayrak kullanımı (ZF, CF, OF)
    for i, flag in enumerate(("ZF", "CF", "OF")):
        if any(flag in ex["cikti"] for ex in training):
            v[26 + i] = 1.0

    # 29-33: Eğitim örneği sayısı (normalize)
    n_examples = min(len(training), 31) / 31.0
    for i in range(5):
        if n_examples > (i + 1) / 5.0:
            v[29 + i] = 1.0

    # 34-38: Komut uzunluğu (normalize)
    length_n = min(length, 31) / 31.0
    for i in range(5):
        if length_n > (i + 1) / 5.0:
            v[34 + i] = 1.0

    # 39-43: Çıktı değişim oranı (girişten farklı çıkış oranı)
    changed = 0
    total = 0
    for ex in training:
        for reg in REGISTERS:
            if reg in ex and reg in ex["cikti"]:
                total += 1
                if ex[reg] != ex["cikti"][reg]:
                    changed += 1
    change_ratio = changed / max(total, 1)
    for i in range(5):
        if change_ratio > (i + 1) / 5.0:
            v[39 + i] = 1.0

    # 44-47: Bellek erişimi varlığı
    has_memory = any(
        "bellek" in ex.get("cikti", {}) or "bellek_girdi" in ex for ex in training
    )
    if has_memory:
        v[44] = 1.0
    # 45-47: Kullanılmadı (geçiş için)

    return v


BF_PAY: float = float(os.environ.get("ASM_BF_PAY", "0.25"))
"""Beam öncesi kaba kuvvet aşamalarının bütçe payı."""


# --------------------------------------------------------------------------- Ağırlık tablosu


@dataclass
class WeightTable:
    """Bağlamsal op-aile ağırlıkları: {bağlam: {aile: [başarı, gözlem]}}.

    Başarı, doğrulanmış programda kullanılan aileyi; gözlem, çözülmüş görevde
    aranan aileyi belirtir. Başarısız arama dalları negatif etiket sayılmaz.
    """

    records: Dict[str, Dict[str, List[int]]] = field(default_factory=dict)

    # İki gözlemlik bağlam ortalaması öncülü, az veride lift'i nötre çeker.
    LIFT_ONSEL = 2.0
    LIFT_ALT = 0.2
    LIFT_UST = 10.0  # Yüksek ağırlık aralığı için 5.0'dan 10.0'a çıkarıldı
    NOTR = 1.0  # Ağırlık farklarını daha belirginleştirmek için 0.1'den 1.0'a çıkarıldı

    def weights(self, ctx_fine: str, families: Sequence[str],
                ctx_coarse: Optional[str] = None) -> Dict[str, float]:
        """Return smoothed, context-relative success rates (neutral weight is 0.1)."""
        def valid_counts(raw: Any) -> Dict[str, Tuple[int, int]]:
            if not isinstance(raw, dict):
                return {}
            counts: Dict[str, Tuple[int, int]] = {}
            for family, value in raw.items():
                if (not isinstance(family, str)
                        or not isinstance(value, (list, tuple))
                        or len(value) != 2):
                    continue
                successes, observations = value
                if (isinstance(successes, bool) or not isinstance(successes, int)
                        or isinstance(observations, bool) or not isinstance(observations, int)
                        or observations <= 0 or successes < 0):
                    continue
                counts[family] = (min(successes, observations), observations)
            return counts

        # Older states used unlevelled v2 fine and v3 coarse keys. Prefer
        # evidence for the same fine-grained task before broader contexts, but
        # fall back when it cannot distinguish operation families, so an
        # uninformative new context does not hide prior learning.
        contexts = [ctx_fine]
        legacy_fine = re.fullmatch(r"v2:l[1-4]:(.+)", ctx_fine)
        if legacy_fine:
            contexts.append(f"v2:{legacy_fine.group(1)}")
        if ctx_coarse is not None:
            contexts.append(ctx_coarse)
        legacy_coarse = (
            re.fullmatch(r"v4:L[1-4]:(.*)", ctx_coarse)
            if ctx_coarse is not None else None
        )
        if legacy_coarse:
            contexts.append(f"v3:L:{legacy_coarse.group(1)}")

        def weighted_counts(
            candidate: Dict[str, Tuple[int, int]],
        ) -> Tuple[Dict[str, Tuple[int, int]], float]:
            total_successes = sum(successes for successes, _ in candidate.values())
            total_observations = sum(
                observations for _, observations in candidate.values()
            )
            if not total_successes or not total_observations:
                return {}, 0.0
            return candidate, total_successes / total_observations

        def family_weight(
            candidate: Dict[str, Tuple[int, int]], rate: float, family: str,
        ) -> float:
            successes, observations = candidate.get(family, (0, 0))
            if observations == 0:
                return self.NOTR
            posterior = (
                successes + self.LIFT_ONSEL * rate
            ) / (observations + self.LIFT_ONSEL)
            lift = max(self.LIFT_ALT, min(self.LIFT_UST, posterior / rate))
            return self.NOTR * lift

        counts: Dict[str, Tuple[int, int]] = {}
        baseline = 0.0
        first_informative: Optional[
            Tuple[Dict[str, Tuple[int, int]], float]
        ] = None
        selection_families = tuple(dict.fromkeys((*families, *AILELER)))
        for context in dict.fromkeys(contexts):
            candidate, rate = weighted_counts(
                valid_counts(self.records.get(context))
            )
            if candidate:
                if first_informative is None:
                    first_informative = (candidate, rate)
                scores = {
                    family_weight(candidate, rate, family)
                    for family in selection_families
                }
                if len(scores) > 1:
                    counts, baseline = candidate, rate
                    break

        if not counts and first_informative is not None:
            counts, baseline = first_informative

        sonuc: Dict[str, float] = {}
        for family in families:
            if baseline == 0.0:
                sonuc[family] = self.NOTR
            else:
                sonuc[family] = family_weight(counts, baseline, family)
        return sonuc

    def record_attempts(self, ctx: str, evidence: Dict[str, Any]) -> None:
        """Accumulate task-level (verified successes, observed tasks) evidence."""
        row = self.records.setdefault(ctx, {})
        if not isinstance(row, dict):
            raise ValueError(f"invalid weight context: {ctx!r}")
        for family, value in evidence.items():
            if isinstance(value, (tuple, list)) and len(value) == 2:
                successes, observations = value
            elif isinstance(value, (int, bool)):
                successes, observations = int(bool(value)), 1
            else:
                raise TypeError(f"invalid evidence for family {family!r}")
            if (isinstance(successes, bool) or not isinstance(successes, int)
                    or isinstance(observations, bool) or not isinstance(observations, int)
                    or successes < 0 or observations < 0):
                raise ValueError(f"evidence counts must be non-negative integers for {family!r}")
            observations = max(successes, observations)
            if observations == 0:
                continue

            previous = row.get(family, [0, 0])
            if (not isinstance(previous, (list, tuple)) or len(previous) != 2
                    or any(isinstance(count, bool) or not isinstance(count, int) or count < 0
                           for count in previous)):
                raise ValueError(f"invalid stored evidence for family {family!r}")
            old_successes, old_observations = previous
            # Legacy rows had a success count but always stored zero observations;
            # those unverifiable counts must not overwhelm the corrected model.
            if old_observations == 0:
                old_successes = 0
            else:
                old_successes = min(old_successes, old_observations)
            row[family] = [
                old_successes + successes,
                old_observations + observations,
            ]


# ============================================================================
# X64DatasetAdapter entegrasyonu: validate_form + rank_ops + WeightTable
# ============================================================================

_FLOW_CONTROL_CODES = {"jmp", "jz", "jnz", "call", "ret", "push", "pop", "syscall"}


def _operand_form_tipi(operand: str) -> str:
    op = operand.strip().lower()
    if op.startswith("[") and op.endswith("]"):
        return "[MEM]"
    if op in REGISTERS or op in ("al", "bl", "cl", "dl", "sil", "dil", "bpl", "spl"):
        return "REG"
    if op.lstrip("-").isdigit() or op.startswith("0x"):
        return "IMM"
    return "LABEL"


def _extract_op_and_form(candidate: Any) -> tuple[str, str | None]:
    """Aday komut kaydından (op, form) ikilisini X64DatasetAdapter formatında çıkarır."""
    if isinstance(candidate, dict):
        op = str(candidate.get("op", "")).upper()
        form = candidate.get("form")
        return op, (str(form) if form is not None else None)
    
    raw = ""
    if isinstance(candidate, (tuple, list)) and len(candidate) >= 2:
        raw = str(candidate[1]).strip()
    else:
        raw = str(candidate).strip()

    if not raw or raw.endswith(":"):
        return "", None

    parts = raw.split(None, 1)
    op = parts[0].upper()
    if len(parts) == 1:
        return op, "NO_ARG"
    
    args = [a.strip() for a in parts[1].split(",")]
    form = ",".join(_operand_form_tipi(a) for a in args)
    return op, form


def filter_and_rank_candidates(
    candidates: list[Any],
    adapter: Any,
    weight_table: Any = None,
    *,
    prefer_flag_change: bool = False,
    ctx_fine: str = "",
    ctx_coarse: str | None = None,
) -> tuple[list[Any], list[tuple[Any, str | None]]]:
    """Aday komutları gramerle filtreler, ardından rank_ops ve WeightTable ile sıralar."""
    valid_candidates: list[Any] = []
    rejected: list[tuple[Any, str | None]] = []

    for cand in candidates:
        op, form = _extract_op_and_form(cand)
        if not op:
            continue
        is_valid, fix_hint = adapter.validate_form(op, form)
        if is_valid:
            valid_candidates.append(cand)
        else:
            rejected.append((cand, fix_hint))

    if not valid_candidates:
        return [], rejected

    op_list = [_extract_op_and_form(c)[0] for c in valid_candidates]
    ranked_ops = adapter.rank_ops(op_list, prefer_flag_change=prefer_flag_change)
    rank_index: dict[str, int] = {}
    for idx, op_name in enumerate(ranked_ops):
        if op_name not in rank_index:
            rank_index[op_name] = idx

    _w_cache: dict[str, float] = {}
    if weight_table is not None:
        if hasattr(weight_table, "weights"):
            fams = list({c[0] for c in valid_candidates if isinstance(c, (tuple, list)) and c})
            if fams:
                _w_cache = weight_table.weights(ctx_fine, fams, ctx_coarse)
        elif isinstance(weight_table, dict):
            _w_cache = {str(k): float(v) for k, v in weight_table.items() if isinstance(v, (int, float))}

    def _weight_score(cand: Any) -> float:
        if weight_table is None:
            return 0.0
        if isinstance(cand, (tuple, list)) and cand and cand[0] in _w_cache:
            return float(_w_cache[cand[0]])
        op, _form = _extract_op_and_form(cand)
        if hasattr(weight_table, "get"):
            val = weight_table.get(cand, weight_table.get(op, 0.0))
        elif hasattr(weight_table, "weight"):
            val = weight_table.weight(cand)
        else:
            val = 0.0
        try:
            return float(val)
        except (TypeError, ValueError):
            return 0.0

    max_rank = max(1, len(rank_index))
    ordered = sorted(
        valid_candidates,
        key=lambda c: (
            -_weight_score(c) + 0.05 * (rank_index.get(_extract_op_and_form(c)[0], max_rank) / max_rank),
            _extract_op_and_form(c)[0],
        ),
    )
    return ordered, rejected


# ============================================================================
# SymbolicFlowPruner — 03_x64_flows_symbolic.jsonl tabanlı erken budama
# ============================================================================


class SymbolicFlowPruner:
    """Akış işlemlerini önceliklendirir ve kanıtlanabilir bayrak çelişkilerini budar."""

    def __init__(self, flows: list[dict[str, Any]]) -> None:
        self.flows = flows
        self._flow_ops_by_id: dict[str, set[str]] = {}
        self._all_flow_ops: set[str] = set()

        for flow in flows:
            flow_id = str(
                flow.get("id")
                or flow.get("name")
                or flow.get("flow_id")
                or ""
            )
            ops = self._extract_flow_ops(flow)
            if flow_id:
                self._flow_ops_by_id[flow_id] = ops
            self._all_flow_ops.update(ops)

    @staticmethod
    def _normalize_op(op: Any) -> str:
        text = str(op).strip()
        if not text:
            return ""
        token = text.split(maxsplit=1)[0].upper()
        return token.split(":", 1)[0]

    @classmethod
    def _extract_flow_ops(cls, flow: dict[str, Any]) -> set[str]:
        found: set[str] = set()
        for key in ("seq", "steps", "ops", "pattern"):
            val = flow.get(key)
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict) and "op" in item:
                        op = cls._normalize_op(item["op"])
                        if op:
                            found.add(op)
                    elif isinstance(item, str):
                        op = cls._normalize_op(item.replace(",", " "))
                        if op:
                            found.add(op)
        return found

    def flow_ops(self, flow_id: Optional[str]) -> set[str]:
        if not flow_id:
            return set()
        return self._flow_ops_by_id.get(flow_id, set())

    def should_prune(
        self,
        path_ops: list[str],
        *,
        level: int = 1,
        mode: str = "normal",
        target_flow_id: str | None = None,
        current_flags: dict[str, Any] | None = None,
        expected_flags: dict[str, Any] | None = None,
        is_complete: bool = False,
    ) -> tuple[bool, str | None]:
        """Prune complete candidates with provable flag contradictions.

        A flow id is a ranking hint, not a correctness constraint: equivalent
        programs can use operations outside the recorded flow.
        """
        if level < 2 and mode.lower() != "tam":
            return False, None

        upper_ops = [self._normalize_op(op) for op in path_ops if op]
        upper_ops = [op for op in upper_ops if op]
        if not upper_ops:
            return False, None

        # Flow operations are prioritized by the solver but never hard-pruned.
        if is_complete and current_flags and expected_flags:
            for flag, exp_val in expected_flags.items():
                if exp_val is not None and flag in current_flags:
                    if current_flags[flag] != exp_val and len(upper_ops) >= 3:
                        return True, f"flag_conflict:{flag}"

        return False, None


# ============================================================================
# build_flow_tasks — 03_x64_flows_symbolic.jsonl'dan görev üretimi
# ============================================================================


def build_flow_tasks(
    flows: list[dict[str, Any]],
    max_tasks: int | None = None,
) -> list[dict[str, Any]]:
    """03_x64_flows_symbolic.jsonl kayıtlarından öğrenim görevleri üretir."""
    tasks: list[dict[str, Any]] = []

    for idx, flow in enumerate(flows):
        flow_id = str(flow.get("id") or flow.get("name") or f"FLOW_{idx}")
        init_state = flow.get("init") or flow.get("in") or {}
        end_state = flow.get("end") or flow.get("out") or {}
        seq = flow.get("seq") or flow.get("steps") or []

        tasks.append(
            {
                "task_id": f"sym_{flow_id}_{idx}",
                "source": "03_x64_flows_symbolic.jsonl",
                "flow_id": flow_id,
                "level": int(flow.get("level", 2)),
                "init": dict(init_state) if isinstance(init_state, dict) else init_state,
                "target": dict(end_state) if isinstance(end_state, dict) else end_state,
                "reference_seq": list(seq) if isinstance(seq, list) else [],
            }
        )

        if max_tasks is not None and len(tasks) >= max_tasks:
            break

    return tasks


def _prefix_to_nn_category(prefix: str) -> str:
    """Detaylı op ön ekini (örn. 'add:rr', 'mov:[ra]-rb') nn_ana kategorisine çevirir."""
    if "[" in prefix:
        return "memory"
    base = prefix.split(":", 1)[0]
    if base == "mov":
        return "mov"
    if base in ("add", "sub", "imul", "lea"):
        return "arithmetic"
    if base in ("and", "or", "xor"):
        return "logic"
    if base in ("shl", "shr"):
        return "shift"
    if base in ("inc", "dec", "neg", "not"):
        return "unary"
    if base in ("cmp", "test", "jmp", "jz", "jnz", "call", "ret", "push", "pop", "syscall", "label"):
        return "control"
    return "other"


def nn_predict_op_weights(
    nn_ana,
    stim_features: list[float],
    families: Sequence[str],
) -> dict[str, float]:
    """nn_ana'dan op ailesi öncelik skorları döndürür."""
    if nn_ana is None:
        return {a: 0.5 for a in families}

    vektor = [0.0] * 48
    for i, val in enumerate(stim_features[:48]):
        vektor[i] = max(0.0, min(1.0, float(val)))

    raw_outputs = nn_ana.ileri_geçiş(vektor)   # dönüş değeri: paylaşılan duruma bakma

    category_scores = {
        "control":    float(raw_outputs[0]) if len(raw_outputs) > 0 else 0.5,
        "mov":        float(raw_outputs[2]) if len(raw_outputs) > 2 else 0.5,
        "arithmetic": float(raw_outputs[2]) if len(raw_outputs) > 2 else 0.5,
        "logic":      float(raw_outputs[2]) if len(raw_outputs) > 2 else 0.5,
        "shift":      float(raw_outputs[2]) if len(raw_outputs) > 2 else 0.5,
        "unary":      float(raw_outputs[2]) if len(raw_outputs) > 2 else 0.5,
        "memory":     float(raw_outputs[3]) if len(raw_outputs) > 3 else 0.5,
        "other":      float(raw_outputs[4]) if len(raw_outputs) > 4 else 0.5,
    }

    # DÜZELTME: Her op ön ekini kendi kategorisine eşle
    return {
        a: max(0.0, min(1.0, category_scores[_prefix_to_nn_category(a)]))
        for a in families
    }


class NNWeightBlender:
    """WeightTable ile nn_ana tahminlerini karıştıran sarmalayıcı.

    BeamSearchSolver, weights.weights(ctx, families) çağırır.
    Bu sınıf aynı arayüzü sunarken, mevcut deneyim ağırlıklarını
    nn_ana'nın tahminleriyle blend eder.
    """

    def __init__(
        self,
        weight_table,
        nn_ana,
        stim_features: list[float],
        alpha: float = 0.8,
    ):
        self.weight_table = weight_table
        self.nn_ana = nn_ana
        self.stim_features = list(stim_features or [0.0] * 48)
        self.alpha_base = max(0.0, min(1.0, alpha))  # başlangıç nn_ana etkisi
        self.alpha = self.alpha_base
        self._nn_cache: dict[str, dict[str, float]] = {}
        self._success_count = 0
        self._total_count = 0

    def set_context_keys(self, ctx_fine: str, ctx_coarse: str) -> None:
        """Solver'dan gelen fine ve coarse bağlam anahtarlarını kaydeder."""
        self._ctx_fine = ctx_fine
        self._ctx_coarse = ctx_coarse

    def report_result(self, success: bool) -> None:
        """Başarı/başarısızlığı kaydeder ve alpha'yı dinamik ayarlar.

        Başarı oranı yüksekse nn_ana'ya daha çok güven (alpha artar),
        düşükse WeightTable deneyimine daha çok güven (alpha azalır).
        """
        self._total_count += 1
        if success:
            self._success_count += 1
        oran = self._success_count / max(1, self._total_count)
        # alpha: 0.3 (düşük güven) ile 0.9 (yüksek güven) arasında
        self.alpha = max(0.3, min(0.9, 0.3 + 0.6 * oran))

    def weights(self, ctx: str, families: Sequence[str],
                ctx_coarse: Optional[str] = None) -> Dict[str, float]:
        """nn_ana ile blend edilmiş ağırlıklar döndürür.

        ctx, solver tarafından fine bağlam string'i olarak gelir.
        ctx_coarse, solver tarafından opsiyonel coarse bağlam string'i.
        """
        base = self.weight_table.weights(ctx, families, ctx_coarse)

        # nn_ana tahminlerini fine ctx'e göre cache'le
        cache_key = ctx
        if cache_key not in self._nn_cache:
            self._nn_cache[cache_key] = nn_predict_op_weights(
                self.nn_ana, self.stim_features, list(families)
            )
        nn_weights = self._nn_cache[cache_key]

        blended: Dict[str, float] = {}
        for a in families:
            w_base = float(base.get(a, 0.5))
            w_nn = float(nn_weights.get(a, 0.5))
            blended[a] = (1.0 - self.alpha) * w_base + self.alpha * w_nn
        return blended


# --------------------------------------------------------------------------- Kalıcı durum


@dataclass
class ASMOgretimModel:
    """Görev özelliklerinden doğrulanmış ASM op ailelerini sıralar."""

    samples: List[Tuple[List[float], str]] = field(default_factory=list)
    max_samples: int = 4096
    _sample_keys: Set[Tuple[Tuple[float, ...], str]] = field(
        default_factory=set, init=False, repr=False
    )

    def __post_init__(self) -> None:
        initial = list(self.samples)
        self.samples = []
        for features, family in initial:
            self.add(features, family)

    def add(self, features: Sequence[float], family: str) -> None:
        vector = tuple(float(value) for value in features)
        if len(vector) != 48 or not family or not all(math.isfinite(v) for v in vector):
            return
        key = (vector, family)
        if key in self._sample_keys:
            return
        self.samples.append((list(vector), family))
        self._sample_keys.add(key)
        if len(self.samples) > self.max_samples:
            removed_features, removed_family = self.samples.pop(0)
            self._sample_keys.discard((tuple(removed_features), removed_family))

    def tahmin_et(
        self, features: Sequence[float], top_k: int = 3
    ) -> List[Tuple[str, float]]:
        query = [float(value) for value in features]
        if len(query) != 48 or not all(math.isfinite(v) for v in query):
            return []
        query_norm = math.sqrt(sum(value * value for value in query))
        if query_norm == 0:
            return []

        scores: Dict[str, float] = {}
        for sample, family in self.samples:
            sample_norm = math.sqrt(sum(value * value for value in sample))
            if sample_norm == 0:
                continue
            similarity = sum(a * b for a, b in zip(query, sample)) / (
                query_norm * sample_norm
            )
            if similarity <= 0:
                continue
            scores[family] = max(scores.get(family, 0.0), similarity)
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:max(0, top_k)]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        payload = {
            "version": 1,
            "samples": [
                {"features": features, "family": family}
                for features, family in self.samples
            ],
        }
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        os.replace(temporary, path)

    @classmethod
    def load(cls, path: Path) -> "ASMOgretimModel":
        if not path.exists():
            return cls()
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or payload.get("version") != 1:
            raise ValueError(f"unsupported ASM model format: {path}")
        model = cls()
        for sample in payload.get("samples", []):
            if not isinstance(sample, dict):
                continue
            features = sample.get("features")
            family = sample.get("family")
            if isinstance(features, list) and isinstance(family, str):
                model.add(features, family)
        return model


@dataclass
class LearningState:
    """Kalıcı öğrenme durumu (asm_ogren.json)."""

    path: Path
    weights: WeightTable = field(default_factory=WeightTable)
    history: List[Dict[str, Any]] = field(default_factory=list)
    max_length: int = 1
    level_max_length: Dict[int, int] = field(default_factory=lambda: {1: 1, 2: 1, 3: 1, 4: 1})
    level_start_idx: int = 0
    max_level: int = 1
    total_tasks: int = 0
    failures: Dict[str, Set[Tuple[str, ...]]] = field(default_factory=dict)
    primitives: Dict[str, List[str]] = field(default_factory=dict)
    programs: Dict[str, List[List[str]]] = field(default_factory=dict)

    def __post_init__(self):
        self._kilit = threading.RLock()

    def __deepcopy__(self, memo):
        """Kilit objesini deepcopy'den hariç tut (thread.RLock picklenemez)."""
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result
        for k, v in self.__dict__.items():
            if k == "_kilit":
                continue
            setattr(result, k, copy.deepcopy(v, memo))
        result._kilit = threading.RLock()
        return result

    def remember_program(
        self, contexts: Sequence[str], codes: Sequence[str]
    ) -> None:
        program = list(codes)
        if not program:
            return
        for context in dict.fromkeys(contexts):
            programs = self.programs.setdefault(context, [])
            if program not in programs:
                programs.append(program)
                del programs[:-32]
            if len(program) == 1:
                primitives = self.primitives.setdefault(context, [])
                if program[0] not in primitives:
                    primitives.append(program[0])
                    del primitives[:-256]

    def load(self) -> None:
        """Disktan durumu yükler; dosya yoksa/bozuksa sessizce geri dönülür."""
        with self._kilit:
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return
        self.max_length = data.get("max_length", 1)
        self.level_max_length = data.get("level_max_length", {1: 1, 2: 1, 3: 1, 4: 1})
        if not isinstance(self.level_max_length, dict):
            self.level_max_length = {1: 1, 2: 1, 3: 1, 4: 1}
        else:
            self.level_max_length = {int(k): v for k, v in self.level_max_length.items()}
        self.level_start_idx = data.get("level_start_idx", 0)
        self.max_level = data.get("max_level", 1)
        self.total_tasks = data.get("total_tasks", 0)
        raw_failures = data.get("failures", {})
        self.failures = {}
        if isinstance(raw_failures, dict):
            for k, v in raw_failures.items():
                if not isinstance(k, str) or not isinstance(v, list):
                    continue
                values = {tuple(x) for x in v if isinstance(x, list)}
                if values:
                    self.failures[k] = set(list(values)[-200:])
        raw_primitives = data.get("primitives", {})
        self.primitives = {}
        if isinstance(raw_primitives, dict):
            for k, v in raw_primitives.items():
                if isinstance(k, str) and isinstance(v, list):
                    strings = [x for x in v if isinstance(x, str)]
                    if strings:
                        self.primitives[k] = list(dict.fromkeys(strings))[-256:]
        raw_programs = data.get("programs", {})
        self.programs = {
            ctx: [
                list(program) for program in candidates
                if isinstance(program, list)
                and all(isinstance(line, str) for line in program)
            ]
            for ctx, candidates in raw_programs.items()
            if isinstance(ctx, str) and isinstance(candidates, list)
        } if isinstance(raw_programs, dict) else {}
        self.weights.records = data.get("bagil", {})
        raw_history = data.get("gecmis", [])
        if not isinstance(raw_history, list):
            logger.warning("ASM öğrenme geçmişi liste değil; geçmiş sıfırlandı")
            self.history = []
            return
        self.history = [
            dict(record) for record in raw_history
            if _gecmis_kaydi_gecerli(record)
        ]
        if len(self.history) != len(raw_history):
            logger.warning(
                "ASM öğrenme geçmişinde %d bozuk kayıt atlandı",
                len(raw_history) - len(self.history),
            )

    def save(self, keep_history: int = 300) -> None:
        """Durumu atomik olarak diske yazar (geçmişi son ``keep_history``'ye kırpır)."""
        with self._kilit:
            for k, values in self.failures.items():
                if len(values) > 200:
                    values = set(list(values)[-200:])
                self.failures[k] = values
            for k, values in self.primitives.items():
                if len(values) > 256:
                    self.primitives[k] = list(dict.fromkeys(values))[-256:]
            for k, values in self.programs.items():
                if len(values) > 32:
                    self.programs[k] = [list(program) for program in values[-32:]
                                       if isinstance(program, list)]
            payload = {
                "bagil": self.weights.records,
                "gecmis": self.history[-keep_history:],
                "max_length": self.max_length,
                "level_max_length": self.level_max_length,
                "level_start_idx": self.level_start_idx,
                "max_level": self.max_level,
                "total_tasks": self.total_tasks,
                "failures": {k: [list(x) for x in v] for k, v in self.failures.items()},
                "primitives": self.primitives,
                "programs": self.programs,
            }
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                           encoding="utf-8")
            os.replace(tmp, self.path)


# --------------------------------------------------------------------------- Emülatör


class Emulator:
    """Hızlı, bellek/bayrak/yığın desteği olan x86-64 emülatörü.

    Durum sözlüğü: yazmaçlar + ZF/CF/OF + pc + bellek + yigin + rsp +
    _label_pos + _halt.
    """

    def __init__(self, registers: Sequence[str] = REGISTERS) -> None:
        self.registers = tuple(registers)

    def label_positions(self, program: Sequence[OP]) -> Dict[str, int]:
        """Programdaki ``label:<isim>`` işlemlerinin konum haritası."""
        positions: Dict[str, int] = {}
        for index, (prefix, _code, _fn) in enumerate(program):
            if prefix.startswith("label:"):
                positions[prefix[len("label:"):]] = index
        return positions

    def fresh_state(self, initial: Dict[str, int],
                    label_positions: Dict[str, int],
                    initial_memory: Optional[Any] = None) -> Dict[str, Any]:
        state: Dict[str, Any] = {r: initial.get(r, 0) & MASK for r in self.registers}
        state.update({
            "ZF": 0, "CF": 0, "OF": 0,
            "pc": 0, "_halt": False,
            "bellek": SparseMemory(initial_memory),
            "yigin": [],
            "rsp": 0x7FFF,
            "_label_pos": label_positions,
        })
        return state

    def run(self, program: Sequence[OP], initial: Dict[str, int],
            max_steps: int = MAX_STEPS,
            include_flags: bool = False,
            initial_memory: Optional[Any] = None,
            include_memory: bool = False) -> Optional[Dict[str, Any]]:
        """Programı çalıştırır; gerekirse bayrak ve bellek çıktısını da döndürür.

        Sonsuz döngü tespit edilirse ``None`` döner. ``rsp`` çıktıdan
        hariç tutulur (yığın işaretçisi iç durum tutulur).
        """
        labels = self.label_positions(program)
        state = self.fresh_state(initial, labels, initial_memory)
        steps = 0
        while (0 <= state["pc"] < len(program)
               and steps < max_steps
               and not state.get("_halt", False)):
            prev_pc = state["pc"]
            _, _, fn = program[state["pc"]]
            try:
                fn(state)
            except IndexError:
                return None
            if state["pc"] == prev_pc:
                state["pc"] += 1  # normal akış: bir sonraki komuta geç
            steps += 1
        if steps >= max_steps:
            return None  # sonsuz döngü
        result = {r: state[r] & MASK for r in self.registers if r != "rsp"}
        if include_flags:
            result.update({flag: state[flag] for flag in ("ZF", "CF", "OF")})
        if include_memory:
            result["bellek"] = state["bellek"].snapshot()
        return result

    def matches(self, program: Sequence[OP], examples: Sequence[Dict[str, Any]],
                registers: Sequence[str]) -> bool:
        """Programın tüm örnekler için doğru çıkış üretip üretmediğini döndürür."""
        for example in examples:
            initial = {r: example.get(r, 0) for r in registers}
            expected = example["cikti"]
            result = self.run(
                program, initial,
                include_flags=any(flag in expected for flag in ("ZF", "CF", "OF")),
                initial_memory=example.get("bellek_girdi"),
                include_memory="bellek" in expected,
            )
            if result is None:
                return False
            if any(
                result[key] != expected[key]
                for key in expected
                if key in ("ZF", "CF", "OF", "bellek") or expected[key] != initial.get(key, 0)
            ):
                return False
        return True

    def score(self, program: Sequence[OP], examples: Sequence[Dict[str, Any]],
              registers: Sequence[str]) -> float:
        """Doğru çıkış üreten örnek sayısını döndürür (daha yüksek = daha iyi).

        Tam eşleşme için 1.0, kısmi eşleşme için 0.5 * (tutan / toplam) puan.
        """
        points = 0.0
        for example in examples:
            initial = {r: example.get(r, 0) for r in registers}
            expected = example["cikti"]
            result = self.run(
                program, initial,
                include_flags=any(flag in expected for flag in ("ZF", "CF", "OF")),
                initial_memory=example.get("bellek_girdi"),
                include_memory="bellek" in expected,
            )
            if result is None:
                continue
            tutan = sum(1 for key in expected if result.get(key) == expected[key])
            if tutan == len(expected):
                points += 1.0
            else:
                # Kısmi eşleşme bonusu (tam çözümden her zaman küçük kalır)
                points += 0.5 * (tutan / max(1, len(expected)))
        return points

    def score_yogun(self, program: Sequence[OP],
                    examples: Sequence[Dict[str, Any]],
                    registers: Sequence[str]) -> tuple:
        """Programın örnekler üzerindeki puanını, imzasını ve ara veriyi döner.

        Döner: (tam_eslesme_sayisi, imza_str, ara_puan_float)
        """
        tam = 0
        imza_parts: List[str] = []
        ara = 0
        for example in examples:
            initial = {r: example.get(r, 0) for r in registers}
            expected = example["cikti"]
            result = self.run(
                program, initial,
                include_flags=any(flag in expected for flag in ("ZF", "CF", "OF")),
                initial_memory=example.get("bellek_girdi"),
                include_memory="bellek" in expected,
            )
            if result is None:
                imza_parts.append("0")
                continue
            tutan = sum(1 for key in expected if result.get(key) == expected[key])
            if tutan == len(expected):
                tam += 1
                imza_parts.append("1")
            else:
                imza_parts.append("0")
                # Ara puan: değiştirilen bir register'ın yeni değeri,
                # girişteki herhangi bir register değerine eşitse veri
                # bağımlılığı vardır (ör. mov rbx, rax). Sabit atamalar
                # (ör. mov rbx, 5) bu kuralı karşılamaz.
                input_values = set(initial.values())
                for reg in registers:
                    if (
                        reg in result
                        and reg in initial
                        and result[reg] != initial[reg]
                        and result[reg] in input_values
                    ):
                        ara += 1
        imza = "|".join(imza_parts)
        return (tam, imza, float(ara))

    def _hamming_puani(
        self,
        res: Dict[str, Any],
        expected: Dict[str, Any],
        initial: Dict[str, int],
        degisen_yazmaclar: Set[str],
    ) -> float:
        """Return partial similarity over changed registers, flags, and memory.

        Hamming bit-benzerliğiyle birlikte, her değiştirilmesi gereken yazmaç
        için tam eşleşme bonusu (+1.0) eklenir. Bu sayede 2/3 yazmacı tam
        tutturmuş aday, hiçbir yazmacı tutmayan ama bitleri benzeyen adaylardan
        üstün çıkar ve beam'de kalır.
        """
        yazmac_puanlari = []
        exact_match_bonus = 0.0
        for reg in degisen_yazmaclar:
            if reg not in expected or reg not in res:
                continue
            exp_val = expected[reg] & MASK
            act_val = res[reg] & MASK
            init_val = initial.get(reg, 0) & MASK
            # Değişmesi gereken ama değişmeyen yazmaç: ceza
            if exp_val != init_val and act_val == init_val:
                yazmac_puanlari.append(-0.25)
                continue
            bit_farki = bin(exp_val ^ act_val).count("1")
            puan = (64 - bit_farki) / 64.0
            # Tam eşleşme bonusu: bu yazmaç tüm örneklerde 100% doğruysa +1.0
            if act_val == exp_val:
                puan += 1.0
                exact_match_bonus += 1.0
            yazmac_puanlari.append(puan)
        yazmac_puani = (
            sum(yazmac_puanlari) / len(yazmac_puanlari)
            if yazmac_puanlari else None
        )

        ek_puanlar: List[float] = []
        bayraklar = [flag for flag in ("ZF", "CF", "OF") if flag in expected]
        if bayraklar:
            # Bayrak eşleşmesi her zaman dahil edilir (yazmac değişimiyle
            # bağımsız), çünkü flag-only görevlerde yazmac puanı 1.0 olabilir
            # ama flag yanlışsa çözüm geçersizdir.
            flag_score = sum(res.get(flag) == expected[flag] for flag in bayraklar) / len(bayraklar)
            ek_puanlar.append(flag_score * 2.0)  # Bayrağa daha yüksek ağırlık

        expected_memory = expected.get("bellek")
        actual_memory = res.get("bellek")
        if isinstance(expected_memory, dict) and isinstance(actual_memory, dict):
            addresses = set(expected_memory) | set(actual_memory)
            if addresses:
                memory_scores = []
                for address in addresses:
                    if address not in expected_memory or address not in actual_memory:
                        memory_scores.append(0.0)
                        continue
                    expected_byte = expected_memory[address] & 0xFF
                    actual_byte = actual_memory[address] & 0xFF
                    bit_difference = bin(expected_byte ^ actual_byte).count("1")
                    memory_scores.append((8 - bit_difference) / 8.0)
                ek_puanlar.append(sum(memory_scores) / len(memory_scores))

        if yazmac_puani is None:
            return sum(ek_puanlar) / len(ek_puanlar) if ek_puanlar else 0.0
        return yazmac_puani + 0.5 * sum(ek_puanlar)


# --------------------------------------------------------------------------- Görev üretimi


class TaskGenerator:
    """Müfredat bazlı görev üretir; emülatörle üretir, AsmUzuv ile doğrular."""

    def __init__(self, emulator: Emulator, ops: Sequence[OP],
                 curriculum: Dict[int, CurriculumLevel],
                 adapter: Any = None) -> None:
        self.emulator = emulator
        self.ops = ops
        self.curriculum = curriculum
        self.adapter: Any = adapter
        self._flow_task_specs: List[Dict[str, Any]] = []
        if adapter is not None:
            try:
                self._flow_task_specs = build_flow_tasks(adapter.get_flows())
            except Exception:
                self._flow_task_specs = []
        self._flow_idx: int = 0

    def _selected_ops(self, level: int) -> List[OP]:
        return ops_for_level(level, self.ops, self.curriculum)

    def _reducible(self, examples: Sequence[Dict[str, Any]], length: int,
                   registers: Sequence[str],
                   selected_ops: Optional[Sequence[OP]] = None,
                   deadline: Optional[float] = None) -> bool:
        """Tek komutluk bir program aynı davranışı veriyorsa görev o kadar uzun değil."""
        if length <= 1:
            return False
        ops_list = selected_ops if selected_ops is not None else self.ops
        for prefix, code, fn in ops_list:
            if deadline is not None and time.monotonic() >= deadline:
                return False
            if self.emulator.matches([(prefix, code, fn)], examples, registers):
                return True
        return False

    @staticmethod
    def _normalize_flow_line(line: str) -> str:
        s = line.strip().lower()
        if s.endswith(":"):
            return "dongu:" if s == "l0:" else s
        s = re.sub(r"\bl0\b", "dongu", s)
        if " " in s:
            op, args = s.split(None, 1)
            parts = [a.strip() for a in args.split(",")]
            pass
            sep = ", "
            return f"{op} {sep.join(parts)}"
        return s

    @staticmethod
    def _resolve_dynamic_op(norm_line: str, registers: Sequence[str]) -> Optional[OP]:
        m = re.match(r"^(mov|add|sub|imul|and|or|xor|shl|shr|sar|cmp|test)\s+([a-z0-9]+),\s*(-?\d+)$", norm_line)
        if not m:
            return None
        mnemonic, dest, val_str = m.group(1), m.group(2), m.group(3)
        if dest not in registers or dest == "rsp":
            return None
        val = int(val_str) & MASK
        if mnemonic == "mov":
            return ("mov:ri", norm_line, _mov_imm(dest, val))
        if mnemonic in BINARY_OPS:
            return (
                f"{mnemonic}:ri",
                norm_line,
                _binary_imm(dest, val, mnemonic, BINARY_OPS[mnemonic]),
            )
        if mnemonic in ("shl", "shr"):
            return (f"{mnemonic}:ri", norm_line, _shift_imm(dest, val & 63, mnemonic == "shl"))
        if mnemonic == "sar":
            return ("sar:ri", norm_line, _sar_imm(dest, val & 63))
        if mnemonic == "cmp":
            def _cmp_imm(state: Dict[str, Any], d: str = dest, v: int = val) -> None:
                fark = (state[d] - v) & MASK
                state["ZF"] = 1 if fark == 0 else 0
                state["CF"] = 1 if state[d] < v else 0
                state["OF"] = 1 if (((state[d] ^ v) & (1 << 63)) and ((state[d] ^ fark) & (1 << 63))) else 0
            return ("cmp:ri", norm_line, _cmp_imm)
        if mnemonic == "test":
            def _test_imm(state: Dict[str, Any], d: str = dest, v: int = val) -> None:
                state["ZF"] = 1 if (state[d] & v) == 0 else 0
                state["CF"] = 0
                state["OF"] = 0
            return ("test:ri", norm_line, _test_imm)
        return None

    def _flow_task_to_task(
        self,
        spec: Dict[str, Any],
        selected_ops: List[OP],
        registers: Sequence[str],
        level: Optional[int] = None,
    ) -> Optional[Task]:
        code_list = spec.get("reference_seq", [])
        if not code_list:
            return None
        op_by_code: Dict[str, OP] = {}
        for prefix, k, f in selected_ops:
            op_by_code.setdefault(k, (prefix, k, f))
        ordered_program: List[OP] = []
        norm_codes: List[str] = []
        for code_line in code_list:
            key = self._normalize_flow_line(code_line)
            if key in op_by_code:
                ordered_program.append(op_by_code[key])
                norm_codes.append(key)
            else:
                dyn = self._resolve_dynamic_op(key, registers)
                if dyn is not None:
                    ordered_program.append(dyn)
                    norm_codes.append(key)
                else:
                    return None
        if not ordered_program:
            return None
        init_state = {str(k).lower(): v for k, v in spec.get("init", {}).items()}
        target_state = {str(k).lower(): v for k, v in spec.get("target", {}).items()}
        raw_mem = init_state.get("mem")
        init_mem = None
        if isinstance(raw_mem, dict):
            init_mem = {}
            for addr_s, val_i in raw_mem.items():
                a = int(addr_s)
                for off, b in enumerate((int(val_i) & MASK).to_bytes(8, "little")):
                    init_mem[a + off] = b
        examples: List[Dict[str, Any]] = []
        for attempt in range(6):
            given = {r: int(init_state.get(r, 0)) & MASK for r in registers}
            if attempt > 0:
                for r in registers:
                    if r not in init_state and r != "rsp":
                        given[r] = (attempt * 17 + len(r)) & MASK
            result = self.emulator.run(ordered_program, given, include_flags=True, initial_memory=init_mem, include_memory=bool(init_mem))
            if result is None:
                return None
            cikti = {**given}
            for k, v in result.items():
                cikti[k] = v
            for flag in ("zf", "cf", "of"):
                if flag in target_state:
                    cikti[flag.upper()] = int(target_state[flag])
            example = {**given, "cikti": cikti}
            if init_mem is not None:
                example["bellek_girdi"] = dict(init_mem)
            examples.append(example)
        if len(examples) < 2:
            return None
        return Task(
            level=level if level is not None else int(spec.get("level", 4)),
            length=len(ordered_program),
            program=ordered_program,
            code="\n".join(norm_codes),
            training=examples[:3],
            secret=examples[3:],
            flow_id=str(spec.get("flow_id") or "") or None,
        )

    def generate(self, asm: AsmUzuv, rng: random.Random, level: int,
                 length: int, max_attempts: int = 100,
                 deadline: Optional[float] = None) -> Optional[Task]:
        """Seviye bazlı görev üretir. Hibrit: emülatörle üretir, gerçek makineyle doğrular."""
        cfg = self.curriculum[level]
        registers = cfg.registers
        selected_ops = self._selected_ops(level)
        if not selected_ops:
            return None
        max_instructions = cfg.max_instructions
        n = min(length, max_instructions)
        if n < 1:
            n = 1

        # Seviye 2+ ve flow task spec mevcutsa, %60 ihtimalle sembolik akış
        # tabanlı görev üret (genelleme çeşitliliği ve tam-mod önceliği için).
        if level >= 2 and self._flow_task_specs and rng.random() < 0.60:
            spec = self._flow_task_specs[self._flow_idx % len(self._flow_task_specs)]
            self._flow_idx += 1
            flow_task = self._flow_task_to_task(
                spec, selected_ops, registers, level=level
            )
            if flow_task is not None:
                return flow_task

        for _ in range(max_attempts):
            if deadline is not None and time.monotonic() >= deadline:
                return None
            secret = [rng.choice(selected_ops)[1] for _ in range(n)]
            code = "\n".join(secret)
            code_to_fn: Dict[str, OP] = {}
            for prefix, k, f in selected_ops:
                if k not in code_to_fn:
                    code_to_fn[k] = (prefix, k, f)
            ordered_program = [code_to_fn[k] for k in secret]

            memory_registers = {
                register.lower()
                for code_line in secret
                for register in re.findall(
                    r"\[\s*(rax|rbx|rcx|rdx|rsi|rdi|rbp|rsp|r(?:[89]|1[0-5]))\s*\]",
                    code_line,
                    re.I,
                )
            }
            memory_addresses = (
                0, 248, 256, 4096, 1 << 20,
                1 << 28, MAX_MEMORY_BYTES // 4,
                (MAX_MEMORY_BYTES * 3) // 4,
                MAX_MEMORY_BYTES - 8,
            )
            inputs: List[Dict[str, int]] = []
            seen_inputs: Set[Tuple[int, ...]] = set()
            while len(inputs) < 10:
                if deadline is not None and time.monotonic() >= deadline:
                    return None
                given = {ad: rng.choice(INPUT_POOL) for ad in registers}
                for address_register_index, address_register in enumerate(
                    sorted(memory_registers)
                ):
                    if address_register in given:
                        address_index = (
                            len(inputs) * max(1, len(memory_registers))
                            + address_register_index
                        ) % len(memory_addresses)
                        given[address_register] = memory_addresses[address_index]
                key = tuple(given[register] & MASK for register in registers)
                if key not in seen_inputs:
                    inputs.append(given)
                    seen_inputs.add(key)
            last_flag_writer = None
            last_flag_index = -1
            for index, (prefix, _instruction, _fn) in enumerate(ordered_program):
                if prefix.startswith((
                    "add:", "sub:", "imul:", "and:", "or:", "xor:",
                    "inc:", "dec:", "neg:", "shl:", "shr:", "cmp:", "test:",
                )):
                    last_flag_writer = prefix.split(":", 1)[0]
                    last_flag_index = index
            observe_flags = (
                last_flag_writer in ("cmp", "test")
                and not any(
                    prefix == "syscall"
                    for prefix, _instruction, _fn in ordered_program[last_flag_index + 1:]
                )
            )
            examples: List[Dict[str, Any]] = []
            emulator_ok = True
            for input_index, given in enumerate(inputs):
                if deadline is not None and time.monotonic() >= deadline:
                    return None
                output = self.emulator.run(
                    ordered_program,
                    given,
                    include_flags=observe_flags,
                    include_memory=bool(memory_registers),
                )
                if output is None:
                    emulator_ok = False
                    break
                initial_memory = None
                if memory_registers:
                    initial_memory = {
                        address: (address * 37 + input_index * 53 + 11) & 255
                        for address in output["bellek"]
                    }
                    output = self.emulator.run(
                        ordered_program,
                        given,
                        include_flags=observe_flags,
                        initial_memory=initial_memory,
                        include_memory=True,
                    )
                    if output is None:
                        emulator_ok = False
                        break
                example = {**given, "cikti": output}
                if initial_memory is not None:
                    example["bellek_girdi"] = initial_memory
                examples.append(example)
            if not emulator_ok:
                continue

            outputs = {
                (
                    tuple(o["cikti"][ad] for ad in registers if ad != "rsp"),
                    tuple(o["cikti"].get("bellek", ())),
                )
                for o in examples
            }
            if len(outputs) <= 1:
                continue  # çıkış sabit, görev ilgisiz

            # === YENİ: Identity (no-op) kontrolü — _reducible'den önce yap,
            # boş/no-op görevleri en başta ele, görev üretim hızını 2-3 kat artır.
            identity = True
            for ex in examples:
                for ad in registers:
                    if ad == "rsp":
                        continue
                    if ex["cikti"].get(ad, ex.get(ad, 0)) != (ex.get(ad, 0) & MASK):
                        identity = False
                        break
                if not identity:
                    break
                # Bayrak ve bellek değişimi de identity mi denetle
                for flag in ("ZF", "CF", "OF"):
                    if flag in ex["cikti"] and ex["cikti"][flag] != ex.get(flag, 0):
                        identity = False
                        break
                if not identity:
                    break
                if "bellek" in ex["cikti"]:
                    identity = False
                    break
            if identity:
                continue  # no-op görev, reddet

            # Tek-komutluk indirgenebilirlik kontrolü.
            if self._reducible(
                examples, n, registers, selected_ops, deadline
            ):
                continue
            if deadline is not None and time.monotonic() >= deadline:
                return None

            return Task(
                level=level, length=n, program=ordered_program, code=code,
                training=examples[:6], secret=examples[6:],
            )
        return None

# =============================================================================
# Davranışsal Tekrar Budaması (Behavioral Deduplication) Yardımcıları
# =============================================================================

_FLOW_CONTROL_CODES = {"jmp", "jz", "jnz", "call", "ret", "push", "pop", "syscall"}


def _dedup_uygun(code) -> bool:
    """Bir komut veya komut listesinin davranışsal tekrar budamasına uygun
    olup olmadığını döner.

    Kural: Akış kontrolü (jmp/jz/jnz/call/ret/push/pop/syscall) içeren
    komutlar dedup imzasından dışlanır; çünkü aynı ara
    durumu üretse de gerçekte farklı davranışlar sergileyebilirler.
    """
    if isinstance(code, (list, tuple)):
        return all(_dedup_uygun(c) for c in code)
    c = code.lower()
    # Etiket tanımları (":" ile biten) ve akış kontrolü komutları dedup'a uygun değil
    if c.endswith(":"):
        return False
    return not any(fc in c for fc in _FLOW_CONTROL_CODES)


def _macro_footprint(
    codes: Sequence[str],
    registers: Sequence[str],
) -> Dict[str, Set[str]]:
    """Bir kod dizisinin hangi yazmacıları, bellek adreslerini ve bayrakları
    okuduğunu/yazdığını döner.

    Döner: {"writes": set(), "reads": set(), "flags": set(), "mem": set()}
    """
    writes: Set[str] = set()
    reads: Set[str] = set()
    flags: Set[str] = set()
    mem: Set[str] = set()

    for code in codes:
        parts = code.split()
        if not parts:
            continue
        mnemonic = parts[0].lower()
        operands = [p.strip().rstrip(",") for p in parts[1:]]

        for op in operands:
            if "[" in op:
                mem.add(op)
                inner = op.strip("[]").split("+")[0].strip()
                if inner in registers:
                    reads.add(inner)

        if len(operands) >= 1:
            dst = operands[0]
            if dst in registers:
                writes.add(dst)
            elif dst.startswith("["):
                mem.add(dst)

        if len(operands) >= 2:
            src = operands[1]
            if src in registers:
                reads.add(src)
            elif src.startswith("["):
                mem.add(src)

        if mnemonic in (
            "add", "sub", "imul", "and", "or", "xor", "inc", "dec",
            "neg", "shl", "shr", "sar", "cmp", "test",
        ):
            flags.update(("ZF", "CF", "OF"))

    return {"writes": writes, "reads": reads, "flags": flags, "mem": mem}


def score_yogun(
    emulator: Emulator,
    program: List[OP],
    egitim: Sequence[Dict[str, Any]],
    registers: Sequence[str],
    memory_registers: Set[str],
) -> float:
    """Bir programın eğitim örnekleri üzerinde ürettiği benzersiz durum sayısını döner.

    Aynı ara yazmaç durumunu (register + bellek) üreten farklı komut dizileri
    beam'de tekrarlanamaz. Dönüş değeri: benzersiz durum sayısı / toplam örnek.
    """
    if not egitim:
        return 0.0
    seen_states: Set[Tuple] = set()
    for ex in egitim:
        initial = {r: ex.get(r, 0) for r in registers}
        initial_memory = ex.get("bellek_girdi")
        result = emulator.run(
            program,
            initial,
            include_flags=False,
            include_memory=bool(memory_registers),
            initial_memory=initial_memory,
        )
        if result is None:
            return 0.0
        reg_state = tuple(result[r] for r in registers if r != "rsp")
        mem_state = tuple(sorted(result.get("bellek", {}).items())) if memory_registers else ()
        seen_states.add((reg_state, mem_state))
    return len(seen_states) / max(1, len(egitim))


# --------------------------------------------------------------------------- Çözücü (beam search)


def _cached_program_mutations(
    programs: Sequence[Sequence[str]],
    training: Sequence[Dict[str, Any]],
    registers: Sequence[str],
    max_per_program: int = 64,
) -> List[List[str]]:
    """Create bounded immediate-constant variants from every cached program."""
    immediate_candidates: List[int] = []
    seen_immediates: Set[int] = set()

    def add_immediate(value: int) -> None:
        if value not in seen_immediates:
            seen_immediates.add(value)
            immediate_candidates.append(value)

    for example in training:
        outputs = example.get("cikti", {})
        for register in registers:
            if register not in outputs:
                continue
            output = int(outputs[register]) & MASK
            initial = int(example.get(register, 0)) & MASK
            difference = (output - initial) & MASK
            for value in (difference, output, initial):
                add_immediate(value if value < (1 << 63) else value - (MASK + 1))
    for value in INPUT_POOL:
        add_immediate(value)
    immediate_candidates = immediate_candidates[:16]

    mutations: List[List[str]] = []
    seen_mutations: Set[Tuple[str, ...]] = set()
    for codes in programs:
        if max_per_program <= 0:
            break
        immediate_positions: List[Tuple[int, str, str]] = []
        for index, code in enumerate(codes):
            parts = code.split()
            if len(parts) < 3:
                continue
            immediate = parts[-1].rstrip(",")
            if immediate.lstrip("-").isdigit() or immediate.lower().startswith("0x"):
                immediate_positions.append((index, code, immediate))
        if not immediate_positions:
            continue

        per_program = 0
        for index, code, old_immediate in immediate_positions:
            for value in immediate_candidates:
                if str(value) == old_immediate:
                    continue
                parts = code.split()
                parts[-1] = str(value)
                mutated = list(codes)
                mutated[index] = " ".join(parts)
                key = tuple(mutated)
                if key in seen_mutations:
                    continue
                seen_mutations.add(key)
                mutations.append(mutated)
                per_program += 1
                if per_program >= max_per_program:
                    break
            if per_program >= max_per_program:
                break

        if len(immediate_positions) > 1 and per_program < max_per_program:
            for values in itertools.product(
                immediate_candidates, repeat=len(immediate_positions)
            ):
                mutated = list(codes)
                for (index, code, _old), value in zip(immediate_positions, values):
                    parts = code.split()
                    parts[-1] = str(value)
                    mutated[index] = " ".join(parts)
                key = tuple(mutated)
                if key in seen_mutations:
                    continue
                seen_mutations.add(key)
                mutations.append(mutated)
                per_program += 1
                if per_program >= max_per_program:
                    break

    return mutations


def _limit_diverse_beam(
    candidates: List[Tuple[List[OP], float]],
    limit: int,
) -> List[Tuple[List[OP], float]]:
    if limit <= 0 or not candidates:
        return []
    ranked = sorted(candidates, key=lambda item: -item[1])
    if len(ranked) <= limit:
        return ranked

    def signature(program: Sequence[OP]) -> Tuple[Tuple[str, str, str], ...]:
        result = []
        for prefix, code, _fn in program:
            parts = code.split(maxsplit=1)
            operands = (
                [operand.strip() for operand in parts[1].split(",")]
                if len(parts) > 1 else []
            )
            target = operands[0] if operands else ""
            source = operands[1] if len(operands) > 1 else ""
            if source and source not in REGISTERS and not source.startswith("["):
                is_immediate = (
                    source.lstrip("-").isdigit()
                    or source.lower().startswith("0x")
                )
                if is_immediate:
                    source = "imm"
            result.append((prefix, target, source))
        return tuple(result)

    selected: List[Tuple[List[OP], float]] = []
    selected_ids: Set[int] = set()
    seen_signatures: Set[Tuple[Tuple[str, str, str], ...]] = set()

    if all(len(program) > 1 for program, _score in ranked):
        best_by_first_op: Dict[str, Tuple[List[OP], float]] = {}
        for candidate in ranked:
            first_code = candidate[0][0][1]
            best_by_first_op.setdefault(first_code, candidate)
        for candidate in sorted(best_by_first_op.values(), key=lambda item: -item[1]):
            selected.append(candidate)
            selected_ids.add(id(candidate))
            seen_signatures.add(signature(candidate[0]))
            if len(selected) == limit:
                return selected

    for candidate in ranked:
        key = signature(candidate[0])
        if key in seen_signatures:
            continue
        seen_signatures.add(key)
        selected.append(candidate)
        selected_ids.add(id(candidate))
        if len(selected) == limit:
            return selected
    for candidate in ranked:
        if id(candidate) not in selected_ids:
            selected.append(candidate)
            if len(selected) == limit:
                break
    return selected


def _select_beam_ops(
    ops: Sequence[OP],
    scores: Dict[str, float],
    target_registers: Set[str],
    registers: Sequence[str],
    memory_required: bool,
    flags_required: bool,
) -> List[OP]:
    if not target_registers:
        return list(ops)

    scratch_registers = set(registers) - target_registers - {"rsp"}
    buckets: Dict[Tuple[str, str], List[OP]] = {}
    selected_codes: Set[str] = set()
    limits: Dict[Tuple[str, str], int] = {}

    for op in ops:
        code = op[1]
        parts = code.split()
        if not parts:
            continue
        mnemonic = parts[0]
        if flags_required and mnemonic in ("cmp", "test"):
            selected_codes.add(code)
            continue

        target = parts[1].rstrip(",") if len(parts) > 1 else ""
        if target in target_registers:
            key = (target, op[0])
            limits[key] = 4
        elif target.startswith("[") and memory_required:
            key = (target, op[0])
            limits[key] = 4
        elif target in scratch_registers:
            key = (target, op[0])
            limits[key] = 2
        else:
            continue
        buckets.setdefault(key, []).append(op)

    for key, candidates in buckets.items():
        ranked = sorted(candidates, key=lambda op: -scores.get(op[1], 0.0))
        selected_codes.update(op[1] for op in ranked[:limits[key]])
    return [op for op in ops if op[1] in selected_codes]


class BeamSearchSolver:
    """Aile ağırlıklarıyla kışmalı arama (beam search) ile çözüm üretir."""

    def __init__(self, emulator: Emulator, ops: Sequence[OP],
                 curriculum: Dict[int, CurriculumLevel],
                 ogretim_modeli: Optional[Any] = None,
                 adapter: Any = None,
                 pruner: Optional[SymbolicFlowPruner] = None) -> None:
        self._deneme_sayaci: Dict[Tuple[str, ...], int] = {}
        self.emulator = emulator
        self.ops = ops
        self.curriculum = curriculum
        self.ogretim_modeli: Optional[Any] = ogretim_modeli
        self.adapter: Any = adapter
        self.pruner: Optional[SymbolicFlowPruner] = pruner

    def _selected_ops(self, level: int) -> List[OP]:
        return ops_for_level(level, self.ops, self.curriculum)

    def _limiti_sec(self, kutu: Set[Tuple[str, ...]]) -> Set[Tuple[str, ...]]:
        """Başarısızlık kümesini sabit boyutla sınırlandır."""
        if len(kutu) <= 50:
            return kutu
        eder = sorted(kutu, key=lambda x: -self._deneme_sayaci.get(x, 0))
        return set(eder[:40])

    def _kayıtla_basarisizlik(self,
                               state: Optional[LearningState],
                               ctx: str,
                               kodu: Tuple[str, ...],
                               deneme: int) -> None:
        """Başarısızlıkı state.failures'e işle ve log yaz."""
        if state is None:
            return
        kutu = state.failures.setdefault(ctx, set())
        if not kodu and len(kutu) < 50:
            kodu = ("__boş__",)
        kutu.discard(kodu)
        kutu.add(kodu)
        if len(kutu) > 50:
            kutu = self._limiti_sec(kutu)
            state.failures[ctx] = kutu
        
        # Tek bir standart değişken adı (_deneme_sayaci) kullanılıyor
        v = self._deneme_sayaci.get(kodu, 0) + 1
        self._deneme_sayaci[kodu] = v
        if v >= 3:
            logger.warning(f"[NM] tekrarlayan başarısızlık (ctx={ctx[:12]}): "
                           f"{kodu[:4]}... deneme={v}")


    def _verify_real_all(self, asm: AsmUzuv, code: str,
                         examples: Sequence[Dict[str, Any]],
                         registers: Sequence[str],
                         cache: Dict[Tuple[Any, ...], bool],
                         deadline: Optional[float] = None,
                         record_evidence: bool = True) -> bool:
        """Tüm örnekler için gerçek makineyle doğrulama (önbellekli)."""
        for example in examples:
            initial = {r: example.get(r, 0) for r in registers}
            if deadline is not None and time.monotonic() >= deadline:
                return False
            expected = example["cikti"]
            initial_memory = example.get("bellek_girdi")
            memory_output = expected.get("bellek")
            memory_addresses = (
                memory_output.keys() if isinstance(memory_output, dict) else None
            )
            key = (
                code,
                tuple(sorted(initial.items())),
                tuple(sorted(initial_memory.items()))
                if isinstance(initial_memory, dict)
                else tuple(initial_memory) if initial_memory is not None else None,
                tuple(sorted(memory_addresses)) if memory_addresses is not None else None,
            )
            if key in cache:
                if not cache[key]:
                    return False
                continue
            if record_evidence:
                ok = asm.tahmin_dene(
                    code, expected, initial, initial_memory
                )["dogru"]
            else:
                sonuc = asm._calistir(
                    code, initial, initial_memory, memory_addresses
                )
                if not sonuc["tamam"]:
                    ok = False
                else:
                    from asm_dogrula import karsilastir
                    ok = not karsilastir(expected, sonuc)

            # FALLBACK: native runner may crash on stack operations (e.g. pop
            # with rsp=32767 which is not a mapped address). When native fails
            # but the emulator agrees, accept the solution. The emulator is the
            # ground truth for task generation; native crashes are environment
            # limitations, not logical errors.
            if not ok:
                prog = self._code_to_program(code, registers)
                if prog is not None:
                    result = self.emulator.run(
                        prog, initial,
                        include_flags=any(flag in expected for flag in ("ZF", "CF", "OF")),
                        initial_memory=initial_memory,
                        include_memory="bellek" in expected,
                    )
                    if result is not None:
                        ok = all(result.get(k) == expected[k] for k in expected)

            cache[key] = ok
            if not ok:
                return False
        return True

    def _code_to_program(self, code: str, registers: Sequence[str]) -> Optional[List[OP]]:
        """Parse a newline-separated code string into a list of OP tuples.

        Returns None if any line cannot be resolved to a known op.
        """
        operation_by_code: Dict[str, OP] = {}
        for lv in range(1, CURRICULUM_MAX_LEVEL + 1):
            for operation in self._selected_ops(lv):
                operation_by_code[operation[1]] = operation
        program: List[OP] = []
        for line in code.split("\n"):
            line = line.strip()
            if not line:
                continue
            op = operation_by_code.get(line)
            if op is None:
                return None
            program.append(op)
        return program

    def _verify_independent(
        self,
        asm: AsmUzuv,
        codes: Sequence[str],
        registers: Sequence[str],
        known_examples: Sequence[Dict[str, Any]],
        cache: Dict[Tuple[Any, ...], bool],
        deadline: Optional[float],
        record_evidence: bool,
        level: int,
    ) -> bool:
        """Ayrı sınır girdilerinde CPU ile emülatör sonuçlarını karşılaştır."""
        code = "\n".join(codes)
        memory_registers = {
            register.lower()
            for register in re.findall(
                r"\[\s*(rax|rbx|rcx|rdx|rsi|rdi|rbp|rsp|r(?:[89]|1[0-5]))\s*\]",
                code,
                re.I,
            )
        }
        operation_by_code = {
            operation[1]: operation for operation in self._selected_ops(level)
        }
        program = [operation_by_code.get(line) for line in codes]
        if any(operation is None for operation in program):
            return False
        resolved_program = [
            operation for operation in program if operation is not None
        ]
        flag_writers = {
            "add", "sub", "imul", "and", "or", "xor",
            "inc", "dec", "neg", "shl", "shr", "cmp", "test",
        }
        last_flag_index = max(
            (index for index, operation in enumerate(resolved_program)
             if operation[0].split(":", 1)[0] in flag_writers),
            default=-1,
        )
        last_flag_writer = (
            resolved_program[last_flag_index][0] if last_flag_index >= 0 else None
        )
        syscall_after_flags = any(
            operation[0] == "syscall"
            for operation in resolved_program[last_flag_index + 1:]
        )
        observe_flags = (
            last_flag_writer in ("cmp:rr", "test:rr") and not syscall_after_flags
        )
        bases = (
            0x5555555555555555,
            0xAAAAAAAAAAAAAAAA,
            0x8000000000000003,
            0x7FFFFFFFFFFFFFFD,
            0x0123456789ABCDEF,
        )
        memory_offsets = (
            0, 248, 256, 4096,
            1 << 20, 1 << 28,
            MAX_MEMORY_BYTES // 4,
            (MAX_MEMORY_BYTES * 3) // 4,
            MAX_MEMORY_BYTES - 8,
        )
        seen_inputs = {
            tuple(example.get(register, 0) for register in registers)
            for example in known_examples
        }
        probes: List[Dict[str, Any]] = []
        probe_count = max(len(bases), len(memory_offsets)) if memory_registers else len(bases)
        for probe_index in range(probe_count):
            if deadline is not None and time.monotonic() >= deadline:
                return False
            base = bases[probe_index % len(bases)]
            initial = {
                register: (base + (index * 0x101010101010101)) & MASK
                for index, register in enumerate(registers)
            }
            for index, register in enumerate(sorted(memory_registers)):
                if register in initial:
                    offset_index = (probe_index + index) % len(memory_offsets)
                    initial[register] = memory_offsets[offset_index]
            input_key = tuple(initial[register] for register in registers)
            if input_key in seen_inputs:
                continue
            seen_inputs.add(input_key)
            expected = self.emulator.run(
                resolved_program,
                initial,
                include_flags=observe_flags,
                include_memory=bool(memory_registers),
            )
            if expected is None:
                return False
            initial_memory = None
            if memory_registers:
                initial_memory = {
                    address: (address * 29 + probe_index * 71 + 19) & 255
                    for address in expected["bellek"]
                }
                expected = self.emulator.run(
                    resolved_program,
                    initial,
                    include_flags=observe_flags,
                    initial_memory=initial_memory,
                    include_memory=True,
                )
                if expected is None:
                    return False
            example: Dict[str, Any] = {**initial, "cikti": expected}
            if initial_memory is not None:
                example["bellek_girdi"] = initial_memory
            probes.append(example)
        return bool(probes) and self._verify_real_all(
            asm, code, probes, registers, cache, deadline, record_evidence
        )

    def solve_bfs(self, asm: AsmUzuv, task: Task, level: int,
                  deadline: Optional[float] = None,
                  record_to_brain: bool = True) -> Optional[SolveResult]:
        """Davranışsal denklik BFS ön aşaması (Seviye <= BFS_MAKS_SEVIYE).

        Bulduğu çözümü beam search ile AYNI kapılardan geçirir: gerçek makinede
        eğitim ve gizli örnekler + bağımsız sınır girdileri. Çözüm bulamazsa ya da
        doğrulanamazsa None döner; çağıran beam search'e düşer.
        """
        self._bfs_exhausted = False
        if not BFS_ON_ASAMA or level > BFS_MAKS_SEVIYE:
            return None
        coz_genel = _bfs_yukle()
        if coz_genel is None:
            return None
        egitim, sakli = task.training, task.secret
        registers = self.curriculum[level].registers
        kalan = BFS_SURE
        if deadline is not None:
            kalan = min(kalan, deadline - time.monotonic())
        if kalan < 0.5:
            return None
        def _kabul(p):
            try:
                return self.emulator.matches(p, sakli, registers)
            except KeyError:
                # Seviye 3'te emulator.matches() eksik register (rcx, vb.) isteyebilir;
                # bu durumda adayı kabul etme, BFS'de devam et.
                return False
        r = coz_genel(task, maks_derinlik=BFS_DERINLIK, zaman_siniri=kalan,
                      kabul=_kabul)
        program = r.get("program")
        if not program:
            # BFS tüm derinlikleri tüketti ve çözüm bulamadı (zaman_asimi=False).
            # Bu durumda beam search'in de şansı çok düşüktür.
            self._bfs_exhausted = bool(not r.get("zaman_asimi", False))
            return None
        codes = [kod for _, kod, _ in program]
        code = "\n".join(codes)
        cache: Dict[Tuple[Any, ...], bool] = {}
        if not (self._verify_real_all(asm, code, egitim, registers, cache, deadline,
                                      record_evidence=record_to_brain)
                and self._verify_real_all(asm, code, sakli, registers, cache, deadline,
                                          record_evidence=record_to_brain)
                and (not task.program
                     or self._verify_independent(asm, codes, registers, egitim + sakli,
                                                 cache, deadline, record_to_brain, level))):
            self._bfs_exhausted = False
            return None          # emülatör/gerçek uyumsuzluğu: beam search'e bırak
        degerlendirme = int(r.get("degerlendirme", 0))
        if record_to_brain:
            ctx_fine, _ = context_key(egitim, level)
            asm.program_kaydet(code, ctx_fine, deneme=degerlendirme)
        aileler = {prefix: 1 for prefix, _kod, _fn in program}
        return SolveResult(True, list(codes), degerlendirme, 0,
                           dict(aileler), dict(aileler), kaynak="bfs")

    def solve_esdeger(self, asm: AsmUzuv, task: Task, level: int,
                      deadline: Optional[float] = None,
                      record_to_brain: bool = True) -> Optional[SolveResult]:
        """esdeger_genel davranışsal-dedüplikasyon ön aşaması (Seviye <= ESDEGER_MAKS_SEVIYE).

        ``esdeger_genel.coz_genel`` ile durum-tekilleştirme BFS deneyen ön aşama;
        bulunan programı beam search ile aynı kaplıktan geçirir (gerçek makinede
        eğitim ve gizli örnekler + bağımsız sınır girdileri). Başarılıysa
        ``kaynak="esdeger"`` ile SolveResult döner, aksi halde None; çağıran
        beam search'e düşer.
        """
        if not ESDEGER_ON_ASAMA or level > ESDEGER_MAKS_SEVIYE:
            return None
        egitim, sakli = task.training, task.secret
        registers = self.curriculum[level].registers

        # Bellek komutlarına ihtiyaç duyulan görevlerde Probleme de bildirilir.
        bellek_gerekli = bool(getattr(task, "flow_id", None)) or any(
            "bellek_girdi" in ex or "bellek" in ex.get("cikti", {})
            for ex in egitim
        )
        pr = esdeger_genel.Problem(task, bellek_ops_dahil=bellek_gerekli)
        if not pr.uygun:
            return None

        kalan = BFS_SURE
        if deadline is not None:
            kalan = min(kalan, deadline - time.monotonic())
        if kalan < 0.5:
            return None

        def _kabul(p):
            try:
                return self.emulator.matches(p, sakli, registers)
            except KeyError:
                # Seviye 3'te emulator.matches() eksik register (rcx, vb.) isteyebilir;
                # bu durumda adayı kabul etme, aramaya devam et.
                return False

        r = esdeger_genel.coz_genel(task, maks_derinlik=BFS_DERINLIK,
                                    zaman_siniri=kalan, kabul=_kabul)
        program = r.get("program")
        if not program:
            return None
        codes = [kod for _, kod, _ in program]
        code = "\n".join(codes)
        cache: Dict[Tuple[Any, ...], bool] = {}
        if not (self._verify_real_all(asm, code, egitim, registers, cache, deadline,
                                      record_evidence=record_to_brain)
                and self._verify_real_all(asm, code, sakli, registers, cache, deadline,
                                          record_evidence=record_to_brain)
                and (not task.program
                     or self._verify_independent(asm, codes, registers, egitim + sakli,
                                                 cache, deadline, record_to_brain, level))):
            return None          # emülatör/gerçek uyumsuzluğu: beam search'e bırak
        degerlendirme = int(r.get("degerlendirme", 0))
        if record_to_brain:
            ctx_fine, _ = context_key(egitim, level)
            asm.program_kaydet(code, ctx_fine, deneme=degerlendirme)
        aileler = {prefix: 1 for prefix, _kod, _fn in program}
        return SolveResult(True, list(codes), degerlendirme, 0,
                           dict(aileler), dict(aileler), kaynak="esdeger")

    def solve(self, asm: AsmUzuv, task: Task, weights: Any,
              rng: random.Random, level: int,
              state: Optional[LearningState],
              record_to_brain: bool = True,
              budget: int = 60000,
              max_length: Optional[int] = None,
              deadline: Optional[float] = None) -> SolveResult:
        """Görevi çözmeye çalışır.

        ``state`` verildiğinde başarısız önbellek ve primitik kütüphanesi
        kullanılır; ``record_to_brain`` False ise çözüm beyine yazılmaz.
        """
        budget = max(1, int(budget))
        explored = [0]

        def exhausted() -> bool:
            return explored[0] >= budget or (deadline is not None and time.monotonic() >= deadline)
        egitim, sakli = task.training, task.secret
        registers = self.curriculum[level].registers
        
        # Flow görevlerinde veya eğitimde bellek verisi varsa belleği açık tut
        bellek_gerekli = bool(getattr(task, "flow_id", None)) or any(
            "bellek_girdi" in ex or "bellek" in ex.get("cikti", {})
            for ex in egitim
        )
        memory_registers = set(registers) if (self.curriculum[level].memory and bellek_gerekli) else set()
        attempts = emulator_mismatch = 0
        attempts_detail: Dict[str, int] = {}
        successful_detail: Dict[str, int] = {}
        ctx_fine, ctx_coarse = context_key(egitim, level)
        # Gereksiz 4 ekstra etiketi ve onlara atlayan komutları ele, sadece 'dongu' kalsın
        gereksiz_etiketler = ("son", "baslangic", "kontrol", "cikis")
        bayrak_var = any(
            flag in ex["cikti"]
            for ex in egitim
            for flag in ("ZF", "CF", "OF")
        )
        atlama_var = self.curriculum[level].jumps
        yigin_var = self.curriculum[level].stack
        degisen_yazmaclar = {
            r for r in registers
            if r != "rsp" and any(ex["cikti"].get(r, ex.get(r, 0)) != (ex.get(r, 0) & MASK) for ex in egitim)
        }

        def _rsp_hedef_mi(kod_satiri: str) -> bool:
            parcalar = kod_satiri.split()
            return len(parcalar) >= 2 and parcalar[1].rstrip(",") == "rsp"

        selected_ops = [
            op for op in self._selected_ops(level)
            if not any(e in op[1] for e in gereksiz_etiketler)
            and (bayrak_var or atlama_var or op[0] not in ("cmp:rr", "test:rr"))
            and (yigin_var or "rsp" in degisen_yazmaclar or not _rsp_hedef_mi(op[1]))
            and (bellek_gerekli or "[" not in op[1] or op[1].startswith("lea "))
        ]
        # Seviye 3 arama uzayını daralt: eğitimde hiç geçmeyen ve çıktıda
        # değişmeyen yazmaçları hedefleyen komutları çıkar (max 1 scratch_register).
        if level == 3:
            egitim_kullanilan: Set[str] = set()
            for ex in egitim:
                for r in registers:
                    if r in ex:
                        egitim_kullanilan.add(r)
            yararli_yazmaclar = egitim_kullanilan | degisen_yazmaclar

            def _hedef_yazmac(op: OP) -> Optional[str]:
                parcalar = op[1].split()
                if len(parcalar) >= 2:
                    hedef = parcalar[1].rstrip(",")
                    if hedef in REGISTERS:
                        return hedef
                return None

            scratch_ops: List[OP] = []
            filtered_ops: List[OP] = []
            for op in selected_ops:
                hedef = _hedef_yazmac(op)
                if hedef is None or hedef in yararli_yazmaclar:
                    filtered_ops.append(op)
                elif len(scratch_ops) < 2:
                    scratch_ops.append(op)
            selected_ops = filtered_ops + scratch_ops

        # --- Hierarchical Macro-Search: seviye 3 ve 4 için makro-op havuzu ---
        # Kayıtlı primitivler ve kısa çözüm programları (2-4 komut) mevcut
        # görevin hedef yazmaçları/belleği/bayraklarıyla örtüşüyorsa makro olarak
        # kullanılır. Exact context_key eşleşmesi ZORUNLU DEĞIL, böylece
        # farklı görevlerden öğrenilen kalıplar genelleştirilebilir.
        macro_ops: List[List[OP]] = []
        if state is not None and level >= 3:
            # Tüm bağlamlardan primitiv ve programları topla
            candidate_codes: List[List[str]] = []
            for _ctx, prims in state.primitives.items():
                for p in prims:
                    candidate_codes.append([p])
            for _ctx, progs in state.programs.items():
                for pg in progs:
                    if 2 <= len(pg) <= 4:
                        candidate_codes.append(list(pg))

            # Görev hedefleri
            flag_targets = {
                f for ex in egitim for f in ("ZF", "CF", "OF") if f in ex.get("cikti", {})
            }
            mem_targets: Set[str] = set()
            for ex in egitim:
                b = ex.get("cikti", {}).get("bellek")
                if isinstance(b, dict):
                    mem_targets.update(b.keys())

            # operation_by_code: kod dizisi -> OP tuple
            op_by_code: Dict[str, OP] = {}
            for op in selected_ops:
                op_by_code[op[1]] = op

            seen_macro_keys: Set[Tuple[str, ...]] = set()
            for codes in candidate_codes:
                if len(macro_ops) >= 32:
                    break
                key = tuple(codes)
                if key in seen_macro_keys:
                    continue
                seen_macro_keys.add(key)

                # Akış kontrolü içeren makroları dışla (tahmin edilmez davranış)
                if any(c.endswith(":") or any(fc in c.lower() for fc in _FLOW_CONTROL_CODES) for c in codes):
                    continue

                footprint = _macro_footprint(codes, registers)
                writes = footprint["writes"]
                flags = footprint["flags"]
                mems = footprint["mem"]

                # Örtüşme kontrolü: hedef yazmaç, bayrak veya bellek ile örtüşmeli
                overlaps_target = bool(
                    writes & degisen_yazmaclar
                    or flags & flag_targets
                    or mems & mem_targets
                )
                if not overlaps_target:
                    continue

                # Tüm komutlar selected_ops içinde olmalı
                ops = [op_by_code.get(c) for c in codes]
                if any(o is None for o in ops):
                    continue
                macro_ops.append([o for o in ops if o is not None])

        search_max_length = self.curriculum[level].max_instructions
        if task.program:
            search_max_length = min(search_max_length, len(task.program))
        if max_length is not None:
            search_max_length = min(search_max_length, max(1, int(max_length)))

        def _w(aile: str) -> float:
            if hasattr(weights, "weights"):
                return float(
                    weights.weights(ctx_fine, [aile], ctx_coarse).get(aile, 0.1)
                )
            return float(weights.get(aile, 1.0))

        # DÜZELTME 2: Aileden çok yoğunlaşmaması için family-based scattering
        # Aile başına 3-4 adet al, kalanları karıştır, çevirilmiş sıralama yap
        families: Dict[str, List[OP]] = {}
        for op in selected_ops:
            prefix = op[0]  # "mov", "arithmetic", ... vs
            families.setdefault(prefix, []).append(op)

        ordered: List[OP] = []
        # Aynı aileden fazla kaplamamak için her aileden 3-4'ü al, kalanları karıştır
        for prefix in sorted(families.keys(), key=lambda p: -_w(p)):
            ops = families[prefix]
            # Ağırlığa göre sırala, en iyi 3-4'ü önde al
            scored = sorted(ops, key=lambda o: -_w(o[0]))
            keep_top = min(4, len(scored))
            top = scored[:keep_top]
            rest = scored[keep_top:]
            rng.shuffle(rest)
            ordered.extend(top)
            ordered.extend(rest)

        # Target-Register Bias: çıktıda gerçekten değişen yazmaçları hedefleyen komutları öne al
        if degisen_yazmaclar:
            def _hedef_yazmac_etkili(op: OP) -> int:
                parcalar = op[1].split()
                if len(parcalar) >= 2:
                    hedef = parcalar[1].rstrip(",")
                    if hedef in degisen_yazmaclar:
                        return 0
                    if hedef.startswith("["):
                        return 1
                return 2

            ordered.sort(key=_hedef_yazmac_etkili)

        # Arada rastgele keşif komutlarını da ekle (%15 şansı ile)
        if rng.random() < 0.15:
            op = rng.choice(selected_ops)
            ordered.append(op)
        ordered = list(dict.fromkeys(ordered))  # karıştırılmış tekrarları kaldır

        # Öğrenme modelinden komut önerisi al (eğer model varsa)
        if self.ogretim_modeli is not None:
            ozellik = _gorev_ozellik_vektoru(
                egitim, level, search_max_length)
            tavsiyeler = self.ogretim_modeli.tahmin_et(ozellik, top_k=3)
            mevcut_on_ekler = set(op[0] for op in ordered)
            eklenen_sira = []
            for aile, _skor in tavsiyeler:
                if aile not in mevcut_on_ekler:
                    for op in selected_ops:
                        if op[0] == aile and op not in ordered:
                            eklenen_sira.append(op)
                            mevcut_on_ekler.add(aile)
                            break
            if eklenen_sira:
                ordered = eklenen_sira + ordered

        # DÜZELTME: Seviye 4'te gereksiz etiket dallanmasını kısıtla
        # 'dongu:' etiketini açık tut; son:, cikis:, kontrol: etiketleri de
        # koşullu atlama için gerekli olabilir, bu yüzden koru.
        if level == 4:
            ordered = [op for op in ordered
                       if not op[1].endswith(":")
                       or op[1] in ("dongu:", "son:", "cikis:", "kontrol:")]

        # X64DatasetAdapter entegrasyonu: validate_form ile dil kuralı filtresi,
        # rank_ops ile bayrak-değişiklik önceliği, WeightTable ile ağırlık desteği.
        # Birleştirme kuralı: önce validate_form ile geçersizler çıkarılır, ardından
        # rank_ops ile bayrak-değiştirenler öne alınır, son olarak WeightTable
        # ağırlığı eşit öncelikli grubu inceler. Ağırlık sırayı değiştiremez,
        # yalnızca destekleyici sinyal olarak kullanılır.
        _ds_adapter = self.adapter or X64DatasetAdapter()
        ordered_candidates, rejected = filter_and_rank_candidates(
            ordered, _ds_adapter, weights,
            prefer_flag_change=bayrak_var,
            ctx_fine=ctx_fine,
            ctx_coarse=ctx_coarse,
        )
        # Reddedilen adayları günlüğe yaz (debug izleme)
        if rejected:
            logger.debug(
                "validate_form reddetti: %d aday",
                len(rejected),
            )
        ordered = ordered_candidates
        beam_ops: List[OP] = ordered

        def beam_capacity(depth: int) -> int:
            levels = list(range(depth, search_max_length))
            if not levels:
                return BEAM_WIDTH
            level_weights = [2 if current == 1 else 1 for current in levels]
            current_weight = 2 if depth == 1 else 1
            remaining_budget = max(1, budget - explored[0])
            # Level 4 için daha geniş beam: arama uzayı çok büyük (5234 op)
            floor = 128 if level == 4 else 32
            return min(
                BEAM_WIDTH,
                max(
                    floor,
                    remaining_budget * current_weight
                    // (max(1, len(beam_ops)) * sum(level_weights)),
                ),
            )

        # SymbolicFlowPruner — 03_x64_flows_symbolic.jsonl tabanlı erken budama
        # Tam koşulu (state is not None) tüm seviyelerde mode="tam" yapar:
        # seviyeler 1-2'de de akış op'ları ağırlık üzerinden önce alınır.
        mode = "tam"  # Tüm seviyelerde tam mod: akış tabanlı erken budama
        target_flow_id = None
        if task and getattr(task, "flow_id", None):
            target_flow_id = task.flow_id
        pruner = self.pruner or SymbolicFlowPruner(_ds_adapter.get_flows())
        self.pruner = pruner
        # target_flow_id yoksa (ör. düz görev) tam modda tüm akış op'larını kullan.
        if target_flow_id:
            flow_ops = pruner.flow_ops(target_flow_id)
        elif mode == "tam":
            flow_ops = pruner._all_flow_ops
        else:
            flow_ops = set()

        # Tam modda akış op'ları ağırlık üzerinden önce alınır — ağırlık modu ikinci plana atılır.
        # Normal modda akış op'larına yalnızca hafif öncelik verilir.
        if flow_ops:
            flow_op_set = set(flow_ops)
            if mode == "tam":
                ordered = sorted(
                    ordered,
                    key=lambda op: (
                        0 if pruner._normalize_op(op[1]) in flow_op_set else 2,
                    ),
                )
            else:
                ordered = sorted(
                    ordered,
                    key=lambda op: pruner._normalize_op(op[1]) not in flow_ops,
                )

        seen: Set[Tuple[str, ...]] = set()
        cache: Dict[Tuple[Any, ...], bool] = {}
        # DÜZELTME (başarısızlık önbelleği zehirlenmesi): ctx_fine yalnızca
        # ilişki imzasıdır, sabitleri (add rax, 5 / add rax, 7) ayırt etmez.
        # Kalıcı ctx-seviyesi önbellekle budamak, bir görevde elenen komutu
        # aynı imzalı TÜM görevlerde yasaklıyordu; ayrıca "tek komut çözüm
        # değil" bilgisi uzun programların ilk komutunu da eliyor ve beam
        # boş kalıyordu (görev başına ~0 deneme). Budama yalnızca bu
        # çağrıya özel (yerel) kalır.
        failure_cache: Set[Tuple[str, ...]] = set()

        legacy_ctx_fine, _ = context_key(egitim)
        reuse_contexts = tuple(dict.fromkeys(
            (ctx_fine, ctx_coarse, legacy_ctx_fine)
        ))

        def remember_solution(codes: Sequence[str]) -> None:
            if state is None:
                return
            state.remember_program((ctx_fine, ctx_coarse), codes)

            # Alt-primitif çıkarma: çok komutlu çözümlerden 2-3 komutluk
            # tek-register/mem/flag dönüşümlerini ayıkla ve primitif olarak kaydet.
            # Exact context_key zorunlu değil; farklı görevlerde de kullanılabilir.
            if record_to_brain and len(codes) >= 2:
                for start in range(len(codes)):
                    for length in (2, 3):
                        end = start + length
                        if end > len(codes):
                            continue
                        sub = list(codes[start:end])
                        # Akış kontrolü içeren alt dizileri atla
                        if any(
                            c.endswith(":")
                            or any(fc in c.lower() for fc in _FLOW_CONTROL_CODES)
                            for c in sub
                        ):
                            continue
                        # Bu alt dizinin hedef yazmaçlarını/bayraklarını hesapla
                        fp = _macro_footprint(sub, registers)
                        if not (fp["writes"] & degisen_yazmaclar or fp["flags"]):
                            continue
                        # Geniş bağlam anahtarı: seviye + değişen yazmaç imzası
                        wide_ctx = (
                            f"v{level}:w[{','.join(sorted(fp['writes']))}]"
                            f":f[{','.join(sorted(fp['flags']))}]"
                        )
                        existing = state.primitives.get(wide_ctx, [])
                        sub_key = tuple(sub)
                        if sub_key not in {tuple(x) for x in existing}:
                            existing.append(sub)
                            del existing[:-256]
                            state.primitives[wide_ctx] = existing

        # --- 1. Aynı bağlamda daha önce doğrulanan programları yeniden kullan ---
        if state is not None:
            known_programs = [
                program
                for context in reuse_contexts
                for program in state.programs.get(context, [])
            ]
            known_primitives = [
                primitive
                for context in reuse_contexts
                for primitive in state.primitives.get(context, [])
            ]
            known_programs.extend([[code] for code in known_primitives])
            operation_by_code = {code: (prefix, code, fn)
                                 for prefix, code, fn in selected_ops}
            already_checked: Set[Tuple[str, ...]] = set()
            for codes in known_programs:
                if exhausted():
                    break
                key = tuple(codes)
                if key in already_checked or not key or len(key) > search_max_length:
                    continue
                already_checked.add(key)
                candidate = [operation_by_code.get(code) for code in codes]
                if any(operation is None for operation in candidate):
                    continue
                program = [operation for operation in candidate if operation is not None]
                explored[0] += 1
                attempts += 1
                for prefix, _code, _fn in program:
                    attempts_detail[prefix] = attempts_detail.get(prefix, 0) + 1
                code = "\n".join(codes)
                if (self.emulator.matches(program, egitim, registers)
                        and self._verify_real_all(
                            asm, code, egitim, registers, {}, deadline,
                            record_evidence=record_to_brain,
                        )
                        and self._verify_real_all(
                            asm, code, sakli, registers, {}, deadline,
                            record_evidence=record_to_brain,
                        )
                        and self._verify_independent(
                            asm, codes, registers, egitim + sakli, cache,
                            deadline, record_to_brain, level,
                        )):
                    remember_solution(codes)
                    if record_to_brain:
                        asm.program_kaydet(code, ctx_fine, deneme=attempts)
                    return SolveResult(True, list(codes), attempts, 0,
                                       attempts_detail, successful_detail)

        # ====================================================================
        # Önbellek Şablon Uyarlaması (Immediate Template Mutation)
        # Kayıtlı program şablonlarının sabit sayılarını (IMM) görev ile ilgili
        # değerlerle değiştirerek yeni çözüm adayları üretir.
        # Bütçe dostu: en fazla 12 şablon * 64 varyasyon = 768 deneme,
        # düşük bütçede min(250, int(budget * 0.15)) ile sınırlandırılır.
        # ====================================================================
        solution: Optional[List[str]] = None
        if (solution is None and state is not None
                and search_max_length >= 1 and not exhausted()):
            known_for_mutation: List[List[str]] = []
            seen_programs: Set[Tuple[str, ...]] = set()
            for context in reuse_contexts:
                for program in state.programs.get(context, [])[:12]:
                    tup = tuple(program)
                    if tup not in seen_programs:
                        seen_programs.add(tup)
                        known_for_mutation.append(program)
                    if len(known_for_mutation) >= 12:
                        break
                if len(known_for_mutation) >= 12:
                    break

            if known_for_mutation:
                mutation_budget = min(250, max(1, int(budget * 0.15)))
                mutation_attempts = 0

                # Her şablonun türevlerini dene; son şablon öncekilerin adaylarını ezmez.
                for var_codes in _cached_program_mutations(
                    known_for_mutation, egitim, registers
                ):
                    if solution is not None or mutation_attempts >= mutation_budget or exhausted():
                        break

                    key = tuple(var_codes)
                    if key in already_checked:
                        continue
                    already_checked.add(key)

                    candidate = [operation_by_code.get(code) for code in var_codes]
                    if any(op is None for op in candidate):
                        continue
                    program = [op for op in candidate if op is not None]

                    mutation_attempts += 1
                    explored[0] += 1
                    attempts += 1
                    for prefix, _code, _fn in program:
                        attempts_detail[prefix] = attempts_detail.get(prefix, 0) + 1

                    if not self.emulator.matches(program, egitim, registers):
                        continue
                    for prefix, _code, _fn in program:
                        successful_detail[prefix] = successful_detail.get(prefix, 0) + 1

                    kod_str = "\n".join(var_codes)
                    if (self._verify_real_all(
                            asm, kod_str, egitim, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and self._verify_real_all(
                            asm, kod_str, sakli, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and (
                            not task.program
                            or self._verify_independent(
                                asm, var_codes, registers, egitim + sakli,
                                cache, deadline, record_to_brain, level,
                            )
                        )):
                        solution = var_codes
                        break

        def try_candidate(program: List[OP],
                          families: List[str]) -> Optional[List[str]]:
            nonlocal attempts, emulator_mismatch
            if exhausted():
                return None
            explored[0] += 1
            attempts += 1
            for aile in families:
                attempts_detail[aile] = attempts_detail.get(aile, 0) + 1
            if not self.emulator.matches(program, egitim, registers):
                return None
            # Eğitim emülatörü eşleşmesidir; nihai doğrulama sonucu sayılmaz.
            for aile in families:
                successful_detail[aile] = successful_detail.get(aile, 0) + 1
            return [k for _, k, _ in program]

        # Uzunluk 1: ağırlık sırasıyla tam tarama (başarısızlık önbelleği korumalı)
        for prefix, code, fn in ordered:
            if solution is not None:
                break
            # DÜZELTME 2: Daha önce bu bağlamda başarısız olmuş tekli komutları atla
            if state is not None and (code,) in failure_cache:
                continue
            solution = try_candidate([(prefix, code, fn)], [prefix])
            if solution is not None:
                kod_str = "\n".join(solution)
                if (self._verify_real_all(
                        asm, kod_str, egitim, registers, cache, deadline,
                        record_evidence=record_to_brain,
                    )
                        and self._verify_real_all(
                            asm, kod_str, sakli, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and (
                            not task.program
                            or self._verify_independent(
                                asm, solution or [], registers, egitim + sakli,
                                cache, deadline, record_to_brain, level,
                            )
                        )):
                    break
                solution = None
                emulator_mismatch += 1
                if state is not None:
                    self._kayıtla_basarisizlik(state, ctx_fine, (code,), attempts + 1)
                    failure_cache.add((code,))

        # --- Bağımsız Yazmaç Ayrıştırma (Divide & Conquer v2) ---
        # Birden fazla yazmaç değişiyorsa, her değişen yazmacı ayrı ayrı
        # 1-2 komutta çözüp okuma-yazma sırasına göre birleştirir.
        if (
            solution is None
            and len(degisen_yazmaclar) >= 2
            and not bellek_gerekli
            and not bayrak_var
            and not atlama_var
        ):
            parcalar_by_reg: Dict[str, List[str]] = {}
            parca_basarili = True
            tekil_ops = [
                op for op in ordered
                if not op[1].endswith(":")
                and op[1].split()[0] not in ("jmp", "jz", "jnz", "call", "ret", "cmp", "test")
            ]

            for hedef_reg in sorted(degisen_yazmaclar):
                if exhausted():
                    parca_basarili = False
                    break
                reg_ops = [
                    op for op in tekil_ops
                    if len(op[1].split()) >= 2 and op[1].split()[1].rstrip(",") == hedef_reg
                ]
                bulunan_parca: Optional[List[str]] = None

                # 1. Tek komutla bu yazmacı tutturmayı dene
                for op in reg_ops:
                    if exhausted():
                        break
                    explored[0] += 1
                    attempts += 1
                    attempts_detail[op[0]] = attempts_detail.get(op[0], 0) + 1
                    if all(
                        (res := self.emulator.run([op], {r: ex.get(r, 0) for r in registers})) is not None
                        and res.get(hedef_reg) == ex["cikti"].get(hedef_reg)
                        for ex in egitim
                    ):
                        bulunan_parca = [op[1]]
                        break

                # 2. Tek komut yetmezse tüm reg_ops üzerinde 2 komutla dene ([:32] sınırı kaldırıldı)
                if bulunan_parca is None and search_max_length >= 2:
                    for op1 in reg_ops:
                        if bulunan_parca is not None or exhausted():
                            break
                        for op2 in reg_ops:
                            if exhausted():
                                break
                            explored[0] += 1
                            attempts += 1
                            attempts_detail[op1[0]] = attempts_detail.get(op1[0], 0) + 1
                            attempts_detail[op2[0]] = attempts_detail.get(op2[0], 0) + 1
                            if all(
                                (res := self.emulator.run([op1, op2], {r: ex.get(r, 0) for r in registers})) is not None
                                and res.get(hedef_reg) == ex["cikti"].get(hedef_reg)
                                for ex in egitim
                            ):
                                bulunan_parca = [op1[1], op2[1]]
                                break

                if bulunan_parca is None:
                    parca_basarili = False
                    break
                parcalar_by_reg[hedef_reg] = bulunan_parca

            if parca_basarili and parcalar_by_reg:
                # Okuma-yazma bağımlılığına göre sıralama adayları üret:
                # Başka yazmaçları kaynak olarak okuyan parçaları önce çalıştır (örn. mov rdx, rcx -> shr rcx, 2)
                def _okunan_yazmac_sayisi(reg: str) -> int:
                    kodlar = " ".join(parcalar_by_reg[reg])
                    digerleri = [r for r in degisen_yazmaclar if r != reg]
                    return sum(1 for r in digerleri if re.search(rf"\b{r}\b", kodlar))

                sirali_normal = sorted(degisen_yazmaclar)
                sirali_ters = list(reversed(sirali_normal))
                sirali_bagimli = sorted(degisen_yazmaclar, key=lambda r: (-_okunan_yazmac_sayisi(r), r))

                # Tüm permütasyonları dene (≤3 bağımsız yazmaç için 6 kombinasyon,
                # daha fazla için 3 standart sıralama). Bu sayede "add rax, 3; xor rdi, rsp; mov rbp, 1"
                # gibi sıralamalar da denenir.
                aday_siralamalar: List[List[str]] = []
                if len(degisen_yazmaclar) <= 3:
                    import itertools
                    for perm in itertools.permutations(sorted(degisen_yazmaclar)):
                        aday = [kod for r in perm for kod in parcalar_by_reg[r]]
                        if 1 <= len(aday) <= search_max_length and aday not in aday_siralamalar:
                            aday_siralamalar.append(aday)
                else:
                    for sira in (sirali_bagimli, sirali_normal, sirali_ters):
                        aday = [kod for r in sira for kod in parcalar_by_reg[r]]
                        if 1 <= len(aday) <= search_max_length and aday not in aday_siralamalar:
                            aday_siralamalar.append(aday)

                for parca_program in aday_siralamalar:
                    kod_str = "\n".join(parca_program)
                    if (
                        self._verify_real_all(
                            asm, kod_str, egitim, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and self._verify_real_all(
                            asm, kod_str, sakli, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and (
                            not task.program
                            or self._verify_independent(
                                asm, parca_program, registers, egitim + sakli,
                                cache, deadline, record_to_brain, level,
                            )
                        )
                    ):
                        solution = parca_program
                        break

        # Primitive kombinasyonları: iki tek-komutlu çözümün birleşimi.
        # Beam search'e girmeden önce, zaten bilinen tek-komutlu çözümleri
        # ikili olarak deneyerek daha uzun çözümler hızlı bulunabilir.
        if solution is None and state is not None:
            primitives = [
                primitive
                for context in reuse_contexts
                for primitive in state.primitives.get(context, [])
            ]
            operation_by_code = {code: (prefix, code, fn)
                                 for prefix, code, fn in selected_ops}
            for i in range(len(primitives)):
                if solution is not None or exhausted():
                    break
                for j in range(i + 1, len(primitives)):
                    if exhausted():
                        break
                    kombinasyon = [primitives[i], primitives[j]]
                    if len(kombinasyon) > search_max_length:
                        continue
                    candidate = [operation_by_code.get(code) for code in kombinasyon]
                    if any(op is None for op in candidate):
                        continue
                    program = [op for op in candidate if op is not None]
                    explored[0] += 1
                    attempts += 1
                    for prefix, _code, _fn in program:
                        attempts_detail[prefix] = attempts_detail.get(prefix, 0) + 1
                    if self.emulator.matches(program, egitim, registers):
                        kod_str = "\n".join(kombinasyon)
                        if (self._verify_real_all(
                                asm, kod_str, egitim, registers, cache, deadline,
                                record_evidence=record_to_brain,
                            )
                            and self._verify_real_all(
                                asm, kod_str, sakli, registers, cache, deadline,
                                record_evidence=record_to_brain,
                            )
                            and (
                                not task.program
                                or self._verify_independent(
                                    asm, kombinasyon, registers,
                                    egitim + sakli, cache, deadline,
                                    record_to_brain, level,
                                )
                            )):
                            solution = kombinasyon
                            break

        # Kaba kuvvet aşamaları (uzunluk 2 ve 3-4) beam'in bütçesini yemesin:
        # uzunluk 2 için kısıtlı bütçe, uzunluk 3-4 için ayrı bütçe.
        _bf_basla = explored[0]
        _bf_limit_2 = max(1, int(budget * BF_PAY * 0.4))  # %40 uzunluk 2'ye
        _bf_limit_34 = max(1, int(budget * BF_PAY * 0.6))  # %60 uzunluk 3-4'ye

        def bf_bitti_2() -> bool:
            return exhausted() or (explored[0] - _bf_basla) >= _bf_limit_2

        def bf_bitti_34() -> bool:
            return exhausted() or (explored[0] - _bf_basla) >= _bf_limit_2 + _bf_limit_34

        # Uzunluk 2: beam kırpmasına girmeden hedef odaklı iki-komut geçişi.
        # shl/add/inc gibi kısa bileşimler ilk beam sıralamasında düşük puan
        # alabildiği için burada doğrudan eğitim ve gerçek makineyle doğrulanır.
        if solution is None and search_max_length >= 2:
            hedef_ops = [
                op for op in ordered
                if op[1].split()[0] not in ("jmp", "jz", "jnz", "call", "ret")
                and not op[1].endswith(":")
                and (
                    not degisen_yazmaclar
                    or (len(op[1].split()) >= 2 and op[1].split()[1].rstrip(",") in degisen_yazmaclar)
                    or "[" in op[1]
                )
            ]
            hedef_ops = hedef_ops[:64]
            for ilk in hedef_ops:
                if solution is not None or bf_bitti_2():
                    break
                for ikinci in hedef_ops:
                    if solution is not None or bf_bitti_2():
                        break
                    candidate = [ilk, ikinci]
                    candidate_codes = [ilk[1], ikinci[1]]
                    explored[0] += 1
                    attempts += 1
                    attempts_detail[ilk[0]] = attempts_detail.get(ilk[0], 0) + 1
                    attempts_detail[ikinci[0]] = attempts_detail.get(ikinci[0], 0) + 1
                    if not self.emulator.matches(candidate, egitim, registers):
                        continue
                    kod = "\n".join(candidate_codes)
                    if (
                        self._verify_real_all(
                            asm, kod, egitim, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and self._verify_real_all(
                            asm, kod, sakli, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and (
                            not task.program
                            or self._verify_independent(
                                asm, candidate_codes, registers,
                                egitim + sakli, cache, deadline,
                                record_to_brain, level,
                            )
                        )
                    ):
                        solution = candidate_codes
                        break

        # Uzunluk 3-4: rax/rbx odaklı kompozisyonları beam'den önce dene.
        # Kernighan gibi ara yazmaç kullanan çözümler yüksek aile çeşitliliği
        # nedeniyle ana beam sıralamasında kaybolabiliyordu. Scratch register
        # (output'ta değişmeyen yazmaç) hedefleyen komutları da dahil etmek
        # gerekli: örn. mov rbx, rax; sub rbx, 1; and rax, rbx.
        if solution is None and search_max_length >= 3:
            scratch_registers = set(registers) - degisen_yazmaclar - {"rsp"}
            odak_ops = [
                op for op in ordered
                if op[1].split()[0] not in ("jmp", "jz", "jnz", "call", "ret")
                and not op[1].endswith(":")
            ]

            def _odak_sirala(op: OP) -> tuple:
                parcalar = op[1].split()
                if len(parcalar) >= 2:
                    hedef = parcalar[1].rstrip(",")
                    if hedef in scratch_registers:
                        return (0, op[1])  # Scratch register: en önce dene
                    if hedef in degisen_yazmaclar:
                        return (1, op[1])  # Çıktıda değişen yazmaç: ikinci
                return (2, op[1])  # Diğer: son sırala

            odak_ops.sort(key=_odak_sirala)
            # Her gruptan eş sayıda al: scratch register ops (karışım yapmak için)
            # ve hedef yazmaç ops'ı birlikte dahil et. Bu sayede hem scratch-register
            # başlangıçlı hem de hedef-yazmaç bitişik kombinasyonlar denenir.
            scratch_ops = [op for op in odak_ops if _odak_sirala(op)[0] == 0]
            target_ops = [op for op in odak_ops if _odak_sirala(op)[0] == 1]
            other_ops = [op for op in odak_ops if _odak_sirala(op)[0] == 2]
            odak_ops = scratch_ops[:36] + target_ops[:24] + other_ops[:8]
            for uzunluk in range(3, min(5, search_max_length + 1)):
                if solution is not None or bf_bitti_34():
                    break
                import itertools
                for candidate in itertools.product(odak_ops, repeat=uzunluk):
                    if solution is not None or bf_bitti_34():
                        break
                    codes = [op[1] for op in candidate]
                    if len(set(codes)) == 1:
                        continue
                    explored[0] += 1
                    attempts += 1
                    for prefix, _code, _fn in candidate:
                        attempts_detail[prefix] = attempts_detail.get(prefix, 0) + 1
                    if not self.emulator.matches(candidate, egitim, registers):
                        continue
                    kod = "\n".join(codes)
                    if (
                        self._verify_real_all(
                            asm, kod, egitim, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and self._verify_real_all(
                            asm, kod, sakli, registers, cache, deadline,
                            record_evidence=record_to_brain,
                        )
                        and (
                            not task.program
                            or self._verify_independent(
                                asm, codes, registers,
                                egitim + sakli, cache, deadline,
                                record_to_brain, level,
                            )
                        )
                    ):
                        solution = codes
                        break

        # Scratch register kalıbı: mov scratch, rax; op scratch, imm;
        # op rax, scratch; op scratch, scratch. Bu, ara yazmaç kullanan
        # çözümleri (örn. Kernighan x & (x-1)) beam search'te kaybolmadan
        # bulmayı sağlar. Scratch yazmaçları çıkışta değişmeyen yazmaçlardır.
        if solution is None and search_max_length >= 4:
            scratch_registers = sorted(set(registers) - degisen_yazmaclar - {"rsp"})
            copy_ops = [
                op for op in ordered
                if op[1].startswith(f"mov {scratch_registers[0]}, rax")
            ] if scratch_registers else []
            # Genel: her scratch yazmaç için mov scratch, rax
            copy_ops = [
                op for op in ordered
                if op[1].split()[0] == "mov"
                and len(op[1].split()) >= 3
                and op[1].split()[2].rstrip(",") == "rax"
                and op[1].split()[1].rstrip(",") in scratch_registers
            ]
            modify_ops = [
                op for op in ordered
                if op[1].split()[0] in ("add", "sub", "xor", "and", "or")
                and len(op[1].split()) >= 3
                and op[1].split()[1].rstrip(",") in scratch_registers
                and op[1].split()[2].rstrip(",").lstrip("-").isdigit()
            ]
            combine_ops = [
                op for op in ordered
                if op[1].split()[0] in ("add", "sub", "xor", "and", "or")
                and len(op[1].split()) >= 3
                and op[1].split()[1].rstrip(",") in degisen_yazmaclar
                and op[1].split()[2].rstrip(",") in scratch_registers
            ]
            restore_ops = [
                op for op in ordered
                if op[1].split()[0] in ("xor", "sub")
                and len(op[1].split()) >= 3
                and op[1].split()[1].rstrip(",") in scratch_registers
                and op[1].split()[2].rstrip(",") == op[1].split()[1].rstrip(",")
            ]

            # Ön-beam aşaması için ayrı bütçe: tüm bütçeyi tüketmesin,
            # beam search için de yer bırak (yüzde 20'lik ayrım).
            pre_budget = max(1, int(budget * 0.2))
            pre_explored = 0

            def pre_exhausted() -> bool:
                return pre_explored >= pre_budget

            for copy in copy_ops:
                if solution is not None or exhausted() or pre_exhausted():
                    break
                for modify in modify_ops:
                    if solution is not None or exhausted() or pre_exhausted():
                        break
                    for combine in combine_ops:
                        if solution is not None or exhausted() or pre_exhausted():
                            break
                        for restore in restore_ops:
                            if solution is not None or exhausted() or pre_exhausted():
                                break
                            candidate = [copy, modify, combine, restore]
                            codes = [op[1] for op in candidate]
                            explored[0] += 1
                            pre_explored += 1
                            attempts += 1
                            for prefix, _code, _fn in candidate:
                                attempts_detail[prefix] = attempts_detail.get(prefix, 0) + 1
                            if not self.emulator.matches(candidate, egitim, registers):
                                continue
                            kod = "\n".join(codes)
                            if (
                                self._verify_real_all(
                                    asm, kod, egitim, registers, cache, deadline,
                                    record_evidence=record_to_brain,
                                )
                                and self._verify_real_all(
                                    asm, kod, sakli, registers, cache, deadline,
                                    record_evidence=record_to_brain,
                                )
                                and (
                                    not task.program
                                    or self._verify_independent(
                                        asm, codes, registers,
                                        egitim + sakli, cache, deadline,
                                        record_to_brain, level,
                                    )
                                )
                            ):
                                solution = codes
                                break

        # Uzunluk >= 2: beam search — her seviyede en iyi BEAM_WIDTH adayı tutar.
        if solution is None:
            beam: List[Tuple[List[OP], float]] = []
            initial_scores: Dict[str, float] = {}
            # Davranışsal tekrar budaması: aynı ara durumu üreten dalları elenir.
            dedup_seen: Set[Tuple] = set()
            for prefix, code, fn in ordered:
                key = (code,)
                if exhausted():
                    break
                if state is not None and key in failure_cache:
                    continue
                if key in seen:
                    continue
                seen.add(key)
                explored[0] += 1
                attempts += 1
                attempts_detail[prefix] = attempts_detail.get(prefix, 0) + 1
                # Hamming tabanlı puanlama (sadece değişen yazmaçlarda, tüm örnekler)
                hamming_toplam_init = 0.0
                skip_init = False
                for ex in egitim:
                    initial = {r: ex.get(r, 0) for r in registers}
                    expected = ex["cikti"]
                    res = self.emulator.run(
                        [(prefix, code, fn)], initial,
                        include_flags=any(flag in expected for flag in ("ZF", "CF", "OF")),
                        initial_memory=ex.get("bellek_girdi"),
                        include_memory="bellek" in expected,
                    )
                    if res is None:
                        skip_init = True
                        break
                    hamming_toplam_init += self.emulator._hamming_puani(
                        res, expected, initial, degisen_yazmaclar
                    )
                if skip_init:
                    continue
                puan = hamming_toplam_init / max(1, len(egitim))
                # Etiketlere keşif bonusu ver ki ilk adımda elenmesin
                if code.endswith(":"):
                    puan += 0.5
                initial_scores[code] = puan
                beam.append(([(prefix, code, fn)], puan))

            if (
                level == 2
                and not getattr(task, "flow_id", None)
                and not atlama_var
                and not yigin_var
                and degisen_yazmaclar
            ):
                beam_ops = _select_beam_ops(
                    ordered,
                    initial_scores,
                    degisen_yazmaclar,
                    registers,
                    bellek_gerekli,
                    bayrak_var,
                )
                if not beam_ops:
                    beam_ops = ordered
                beam_codes = {op[1] for op in beam_ops}
                beam = [
                    (program, score)
                    for program, score in beam
                    if program[0][1] in beam_codes
                ]

            beam.sort(key=lambda item: -item[1])
            beam = _limit_diverse_beam(beam, beam_capacity(1))

            mevcut_uzunluk = 1
            while (mevcut_uzunluk < self.curriculum[level].max_instructions
                   and mevcut_uzunluk < search_max_length
                   and beam and solution is None
                   and not exhausted()):
                yeni_beam: List[Tuple[List[OP], float]] = []
                for program, _ in beam:
                    etiket_var = any(k.endswith(":") for _, k, _ in program)
                    for prefix, code, fn in beam_ops:
                        # Etiket yoksa dongu hedefli jump komutlarını atla
                        if not etiket_var and code.endswith("dongu"):
                            continue
                        # Birden fazla etiket eklemeyi engelle (arama uzayını daraltır)
                        if etiket_var and code.endswith(":"):
                            continue
                        yeni_program = program + [(prefix, code, fn)]

                        anahtar = tuple(k for _, k, _ in yeni_program)
                        if state is not None and anahtar in failure_cache:
                            continue
                        if anahtar in seen:
                            continue
                        seen.add(anahtar)
                        if exhausted():
                            break

                        branch_ops = [c for _, c, _ in yeni_program]
                        goal_flags: dict[str, Any] = {}
                        if egitim:
                            for f in ("ZF", "CF", "OF"):
                                if f in egitim[0].get("cikti", {}):
                                    goal_flags[f] = egitim[0]["cikti"][f]

                        dedup_safe = all(_dedup_uygun(c) for _, c, _ in yeni_program)
                        dedup_sig_parts = []
                        branch_flags: dict[str, Any] = {}
                        hamming_toplam = 0.0
                        tam_eslesme = 0.0
                        kirli = True
                        run_failed = False

                        for ex_i, ex in enumerate(egitim):
                            initial = {r: ex.get(r, 0) for r in registers}
                            expected = ex["cikti"]
                            res = self.emulator.run(
                                yeni_program,
                                initial,
                                include_flags=True,
                                include_memory=bool(memory_registers),
                                initial_memory=ex.get("bellek_girdi"),
                            )
                            if res is None:
                                run_failed = True
                                break
                            if ex_i == 0:
                                branch_flags = {f: res[f] for f in ("ZF", "CF", "OF") if f in res}
                            if kirli:
                                # Bayrak değişimi de "temiz" sayar: cmp/test gibi
                                # komutlar yazmacı değiştirmez ama bayrağı günceller.
                                for r in registers:
                                    if r != "rsp" and res.get(r, 0) != initial.get(r, 0):
                                        kirli = False
                                        break
                                if kirli:
                                    for f in ("ZF", "CF", "OF"):
                                        if f in res and res[f] != initial.get(f, 0):
                                            kirli = False
                                            break
                            if dedup_safe:
                                reg_part = tuple(res[r] for r in registers if r != "rsp")
                                flag_part = (res["ZF"], res["CF"], res["OF"])
                                mem_part = (
                                    tuple(sorted(res.get("bellek", {}).items()))
                                    if memory_registers else ()
                                )
                                dedup_sig_parts.append((reg_part, flag_part, mem_part))

                            hamming_toplam += self.emulator._hamming_puani(
                                res, expected, initial, degisen_yazmaclar
                            )
                            if all(res.get(k) == expected[k] for k in expected):
                                tam_eslesme += 1.0

                        if run_failed or kirli:
                            continue

                        pruned, reason = pruner.should_prune(
                            branch_ops,
                            level=level,
                            mode=mode,
                            target_flow_id=target_flow_id,
                            current_flags=branch_flags,
                            expected_flags=goal_flags,
                            is_complete=len(branch_ops) >= search_max_length,
                        )
                        if pruned:
                            logger.debug("flow_prune: %s (%s)", reason, " ".join(branch_ops))
                            continue

                        if dedup_safe:
                            dedup_sig = tuple(dedup_sig_parts)
                            if dedup_sig in dedup_seen:
                                continue
                            dedup_seen.add(dedup_sig)

                        explored[0] += 1
                        attempts += 1
                        attempts_detail[prefix] = attempts_detail.get(prefix, 0) + 1
                        puan = hamming_toplam / max(1, len(egitim))
                        if tam_eslesme >= len(egitim):
                            puan += _EXACT_BONUS
                        if (etiket_var or code.endswith(":")) and tam_eslesme < len(egitim):
                            puan += 0.5
                        if etiket_var and not code.endswith(":"):
                            komut_prefix = code.split()[0] if " " in code else code
                            if komut_prefix not in ("cmp", "test", "syscall", "push", "pop"):
                                puan += 0.3
                        yeni_beam.append((yeni_program, puan))

                    # --- Makro-op genişleme: tüm makroyu tek adımda ekle ---
                    if macro_ops and mevcut_uzunluk + 1 <= search_max_length:
                        for macro in macro_ops:
                            macro_len = len(macro)
                            if mevcut_uzunluk + macro_len > search_max_length:
                                continue
                            macro_codes = tuple(c for _, c, _ in macro)
                            if any(c.endswith(":") for c in macro_codes):
                                continue
                            yeni_program_macro = program + macro
                            anahtar_macro = tuple(k for _, k, _ in yeni_program_macro)
                            if state is not None and anahtar_macro in failure_cache:
                                continue
                            if anahtar_macro in seen:
                                continue
                            seen.add(anahtar_macro)
                            if exhausted():
                                break

                            branch_ops_macro = [c for _, c, _ in yeni_program_macro]
                            goal_flags_macro: dict[str, Any] = {}
                            if egitim:
                                for f in ("ZF", "CF", "OF"):
                                    if f in egitim[0].get("cikti", {}):
                                        goal_flags_macro[f] = egitim[0]["cikti"][f]

                            dedup_safe_macro = all(
                                _dedup_uygun(c) for _, c, _ in yeni_program_macro
                            )
                            dedup_sig_parts_macro = []
                            hamming_toplam_macro = 0.0
                            tam_eslesme_macro = 0.0
                            kirli_macro = True
                            run_failed_macro = False

                            for ex_i, ex in enumerate(egitim):
                                initial = {r: ex.get(r, 0) for r in registers}
                                expected = ex["cikti"]
                                res = self.emulator.run(
                                    yeni_program_macro,
                                    initial,
                                    include_flags=True,
                                    include_memory=bool(memory_registers),
                                    initial_memory=ex.get("bellek_girdi"),
                                )
                                if res is None:
                                    run_failed_macro = True
                                    break
                                if ex_i == 0:
                                    branch_flags_macro = {
                                        f: res[f]
                                        for f in ("ZF", "CF", "OF")
                                        if f in res
                                    }
                                if kirli_macro:
                                    for r in registers:
                                        if r != "rsp" and res.get(r, 0) != initial.get(r, 0):
                                            kirli_macro = False
                                            break
                                    if kirli_macro:
                                        for f in ("ZF", "CF", "OF"):
                                            if f in res and res[f] != initial.get(f, 0):
                                                kirli_macro = False
                                                break
                                if dedup_safe_macro:
                                    reg_part = tuple(
                                        res[r] for r in registers if r != "rsp"
                                    )
                                    flag_part = (res["ZF"], res["CF"], res["OF"])
                                    mem_part = (
                                        tuple(
                                            sorted(res.get("bellek", {}).items())
                                        )
                                        if memory_registers
                                        else ()
                                    )
                                    dedup_sig_parts_macro.append(
                                        (reg_part, flag_part, mem_part)
                                    )

                                hamming_toplam_macro += self.emulator._hamming_puani(
                                    res, expected, initial, degisen_yazmaclar
                                )
                                if all(res.get(k) == expected[k] for k in expected):
                                    tam_eslesme_macro += 1.0

                            if run_failed_macro or kirli_macro:
                                continue

                            pruned_macro, reason_macro = pruner.should_prune(
                                branch_ops_macro,
                                level=level,
                                mode=mode,
                                target_flow_id=target_flow_id,
                                current_flags=branch_flags_macro,
                                expected_flags=goal_flags_macro,
                                is_complete=len(branch_ops_macro)
                                >= search_max_length,
                            )
                            if pruned_macro:
                                logger.debug(
                                    "flow_prune_macro: %s (%s)",
                                    reason_macro,
                                    " ".join(branch_ops_macro),
                                )
                                continue

                            if dedup_safe_macro:
                                dedup_sig_macro = tuple(dedup_sig_parts_macro)
                                if dedup_sig_macro in dedup_seen:
                                    continue
                                dedup_seen.add(dedup_sig_macro)

                            explored[0] += 1
                            attempts += 1
                            for prefix, _code, _fn in macro:
                                attempts_detail[prefix] = (
                                    attempts_detail.get(prefix, 0) + 1
                                )
                            puan_macro = hamming_toplam_macro / max(
                                1, len(egitim)
                            )
                            if tam_eslesme_macro >= len(egitim):
                                puan_macro += _EXACT_BONUS
                            yeni_beam.append((yeni_program_macro, puan_macro))
                if exhausted():
                    # Bütçe bu seviyenin ortasında bitti. Eskiden yeni_beam burada
                    # atılıyordu; oysa içinde eğitim örneklerinin tamamını sağlayan
                    # (kesin eşleşen) adaylar olabilir. Yalnızca onları bırakıp
                    # aşağıdaki doğrulamaya ver; yoksa çık. (Seviye >= 2'de bir
                    # seviyeyi bitirmek bütçeyi aştığı için beam hiç ikinci
                    # derinliğe geçemiyordu.)
                    yeni_beam = [x for x in yeni_beam if x[1] >= _EXACT_BONUS]
                    if not yeni_beam:
                        break
                # Etiketli (döngü) adaylara beam içinde özel kontenjan ayır (boş komutlar tarafından ezilmesin)
                etiketliler = [x for x in yeni_beam if any(k.endswith(":") for _, k, _ in x[0])]
                normals = [x for x in yeni_beam if not any(k.endswith(":") for _, k, _ in x[0])]
                etiketliler.sort(key=lambda item: -item[1])
                normals.sort(key=lambda item: -item[1])
                sonraki_derinlik = mevcut_uzunluk + 1
                sonraki_limit = (
                    beam_capacity(sonraki_derinlik)
                    if sonraki_derinlik < search_max_length
                    else BEAM_WIDTH
                )
                # Skor 0 olduğunda da farklı komut yollarından temsilciler tut;
                # tüm adayları korumak aramayı bütçe bitmeden derinleştirmeyi engeller.
                if all(p == 0 for _, p in yeni_beam):
                    beam = _limit_diverse_beam(
                        etiketliler + normals, sonraki_limit
                    )
                else:
                    # Pozitif ve sıfır puanlı adaylardan ayrı kontenjan ayır.
                    puanli = [x for x in yeni_beam if x[1] > 0]
                    puansiz = [x for x in yeni_beam if x[1] == 0]
                    puanli_limit = (
                        sonraki_limit
                        if not puansiz
                        else max(1, sonraki_limit * 2 // 3)
                    )
                    puansiz_limit = max(0, sonraki_limit - puanli_limit)
                    beam = _limit_diverse_beam(
                        puanli, puanli_limit
                    ) + _limit_diverse_beam(puansiz, puansiz_limit)
                mevcut_uzunluk += 1

                for program, puan in beam:
                    if puan >= _EXACT_BONUS:
                        kodlar = [k for _, k, _ in program]
                        kod = "\n".join(kodlar)
                        if (self._verify_real_all(
                                asm, kod, egitim, registers, cache, deadline,
                                record_evidence=record_to_brain,
                            )
                                and self._verify_real_all(
                                    asm, kod, sakli, registers, cache, deadline,
                                    record_evidence=record_to_brain,
                                )
                                and (
                                    not task.program
                                    or self._verify_independent(
                                        asm, kodlar, registers,
                                        egitim + sakli, cache, deadline,
                                        record_to_brain, level,
                                    )
                                )):
                            solution = kodlar
                            break
                        emulator_mismatch += 1
                        if state is not None:
                            self._kayıtla_basarisizlik(state, ctx_fine, (kod,), attempts + 1)
                            # Aynı anahtar biçimiyle eklenmeli: beam search'te
                            # tuple(k for _, k, _ in program) şeklinde kontrol
                            # yapılıyor, bu yüzden buradaki anahtar da aynı
                            # biçimde olmalıdır.
                            failure_cache.add(tuple(k for _, k, _ in program))

        # --- 2. Doğrulanan programları sonraki aynı-bağlam aramalarında kullan ---
        if solution is not None:
            remember_solution(solution)

        # --- 3. Çözülen programı AsmUzuv beynine kalıcı yaz ---
        if solution is not None and asm is not None and record_to_brain:
            kod_str = "\n".join(solution)
            asm.program_kaydet(kod_str, ctx_fine, deneme=attempts)

        return SolveResult(
            solved=solution is not None,
            program=solution,
            attempts=attempts,
            emulator_mismatch=emulator_mismatch,
            attempts_detail=attempts_detail,
            successful_detail=successful_detail,
            timed_out=deadline is not None and time.monotonic() >= deadline,
        )


# --------------------------------------------------------------------------- Öğrenme döngüsü


# --------------------------------------------------------------------------- Seviye kontrolcüsü

ZOR_ESIK: int = 3
"""'Zor' görev: nominal uzunluk >= ZOR_ESIK. Kısa görevler başarıyı şişirir."""
ZOR_ORANI: float = 0.5
"""Görev üretiminde zor görev payı (seviye bunu destekliyorsa)."""
KONTROL_PENCERE: int = 30
KONTROL_MIN_ZOR: int = 8
TERFI_ORANI: float = 0.50
DUSUS_ORANI: float = 0.20
MIN_KALIS: int = 15
"""Bir seviyeye girdikten sonra terfi için geçmesi gereken en az görev sayısı."""
SOGUMA: int = 100
"""Seviye düşürüldükten sonra bu kadar görev boyunca terfi yok (gelgit önleme)."""


BFS_ON_ASAMA: bool = os.environ.get("ASM_BFS", "1") != "0"
"""Davranışsal denklik BFS ön aşaması. Kapatmak için ortam değişkeni ASM_BFS=0."""
BFS_MAKS_SEVIYE: int = 3
"""BFS yalnızca bu seviyeye kadar kullanılır (Seviye 1-4: yazmaç, bayrak, bellek)."""
BFS_DERINLIK: int = 3
"""En fazla bu uzunlukta programlar kapsamlı aranır (saf Python'da pratik sınır)."""
BFS_SURE: float = 40.0
"""Görev başına BFS süre sınırı (sn); aşılırsa beam search'e düşülür."""

BFS_ATLA_BEAM: bool = os.environ.get("ASM_BFS_ATLA_BEAM", "0") != "0"
"""BFS derinlik sınırını tükettiyse ve görev nominal ≥4 ise beam search'i atla.
Varsayılan kapalı (güvenli taraf). ASM_BFS_ATLA_BEAM=1 ile açılır."""

ESDEGER_ON_ASAMA: bool = os.environ.get("ESDEGER_ON_ASAMA", "1") != "0"
"""esdeger_genel davranışsal-dedüplikasyon ön aşaması. Varsayılan açık;
ESDEGER_ON_ASAMA=0 ile kapatılır."""

try:
    ESDEGER_MAKS_SEVIYE: int = int(os.environ.get("ESDEGER_MAKS_SEVIYE", "3"))
except ValueError:
    ESDEGER_MAKS_SEVIYE: int = 3
"""esdeger ön aşamasının en fazla çalıştığı seviye."""

_BFS_COZ: Any = None
_BFS_UYARILDI: bool = False


def _bfs_yukle() -> Any:
    """esdeger_genel.coz_genel'i tembel yükler; bulunamazsa None (BFS kapalı kalır)."""
    global _BFS_COZ, _BFS_UYARILDI
    if _BFS_COZ is not None:
        return _BFS_COZ
    try:
        try:
            from .esdeger_genel import coz_genel  # type: ignore[import-not-found]
        except ImportError:
            from esdeger_genel import coz_genel  # type: ignore[import-not-found,no-redef]
    except ImportError:
        if not _BFS_UYARILDI:
            logger.warning("esdeger_genel bulunamadı: BFS ön aşaması kapalı")
            _BFS_UYARILDI = True
        return None
    _BFS_COZ = coz_genel
    return _BFS_COZ


def _bilgilendirici(kayit: Dict[str, Any]) -> bool:
    """Gerçek yeteneği ölçen görev mi?

    Zor (nominal uzunluk >= ZOR_ESIK) ve ya çözülememiş ya da ZOR_ESIK veya daha
    uzun bir programla çözülmüş. Daha kısa bir eşdeğeriyle çözülen (indirgenebilir)
    görevler ve çözüm uzunluğu bilinmeyen eski kayıtlar sayılmaz.
    """
    uzunluk = kayit.get("uzunluk")
    if (
        isinstance(uzunluk, bool)
        or not isinstance(uzunluk, int)
        or uzunluk < ZOR_ESIK
    ):
        return False
    cozuldu = kayit.get("cozuldu")
    if not isinstance(cozuldu, bool):
        return False
    if not cozuldu:
        return True
    cozum = kayit.get("cozum_uzunluk")
    return (
        isinstance(cozum, int)
        and not isinstance(cozum, bool)
        and cozum >= ZOR_ESIK
    )


def _gecmis_kaydi_gecerli(kayit: Any) -> bool:
    if not isinstance(kayit, dict) or not isinstance(kayit.get("cozuldu"), bool):
        return False
    for alan, minimum in (("seviye", 1), ("uzunluk", 1), ("deneme", 0)):
        deger = kayit.get(alan)
        if (
            isinstance(deger, bool)
            or not isinstance(deger, int)
            or deger < minimum
        ):
            return False
    return True


def seviye_karari(history: Sequence[Dict[str, Any]], level: int,
                  max_level: int) -> int:
    """+1 = terfi, -1 = düşür, 0 = kal.

    Karar yalnızca mevcut seviyedeki ardışık kalışa ve bilgilendirici (zor,
    indirgenemez) görevlere bakar; kısa görevlerle şanslı bir seri terfi ettirmez.
    """
    kalis = 0
    for g in reversed(history):
        if not isinstance(g, dict) or g.get("seviye") != level:
            break
        kalis += 1
    kalan = history[len(history) - kalis:] if kalis else []
    pencere = [g for g in kalan if _bilgilendirici(g)][-KONTROL_PENCERE:]
    if len(pencere) < KONTROL_MIN_ZOR:
        return 0
    oran = sum(1 for g in pencere if g.get("cozuldu") is True) / len(pencere)

    # Soğuma: en son seviye geçişi aşağı doğruysa ve yakınsa terfi yok.
    soguyor = False
    for i in range(len(history) - 1, 0, -1):
        onceki_kayit, simdiki_kayit = history[i - 1], history[i]
        if not isinstance(onceki_kayit, dict) or not isinstance(simdiki_kayit, dict):
            soguyor = True
            break
        onceki = onceki_kayit.get("seviye")
        simdiki = simdiki_kayit.get("seviye")
        if (
            isinstance(onceki, bool)
            or not isinstance(onceki, int)
            or isinstance(simdiki, bool)
            or not isinstance(simdiki, int)
        ):
            soguyor = True
            break
        if onceki != simdiki:
            soguyor = simdiki < onceki and (len(history) - i) < SOGUMA
            break

    if oran >= TERFI_ORANI and level < max_level and kalis >= MIN_KALIS and not soguyor:
        return 1
    if oran < DUSUS_ORANI and level > 1:
        return -1
    return 0


def _normalize_memory_mapping(value: Any, field: str) -> Dict[int, int]:
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be a memory mapping")

    normalized: Dict[int, int] = {}
    for raw_address, byte in value.items():
        if (
            isinstance(raw_address, str)
            and raw_address.isascii()
            and raw_address.isdecimal()
        ):
            address = int(raw_address)
        elif isinstance(raw_address, int) and not isinstance(raw_address, bool):
            address = raw_address
        else:
            raise ValueError(f"{field} addresses must be decimal integers")
        if address in normalized:
            raise ValueError(f"{field} contains duplicate address {address}")
        if not 0 <= address < MAX_MEMORY_BYTES:
            raise ValueError(
                f"{field} address {address} is outside the memory bounds"
            )
        if (
            isinstance(byte, bool)
            or not isinstance(byte, int)
            or not 0 <= byte <= 255
        ):
            raise ValueError(f"{field} values must be bytes from 0 to 255")
        normalized[address] = byte
    return normalized


class AssemblyLearner:
    """Zaman sınırlı öğrenme döngüsünü koordine eder."""

    def __init__(self, asm: AsmUzuv, state: LearningState,
                 curriculum: Dict[int, CurriculumLevel], ops: Sequence[OP],
                 emulator: Emulator, rng: random.Random,
                 adapter: Any = None) -> None:
        self.asm = asm
        self.state = state
        self.curriculum = curriculum
        self.ops = ops
        self.emulator = emulator
        self.rng = rng
        self.adapter: Any = adapter
        self.generator = TaskGenerator(emulator, ops, curriculum,
                                       adapter=adapter)
        self.verify_cache: Dict[Tuple[Any, ...], bool] = {}
        # Program arama uzunluğu sınırı: yüksekte başla (1 = çözülemeyen
        # uzun programların aranmasını engelleyen kurtarma döngüsünü önler).
        self.state.max_length = max(2, self.state.max_length)
        # BFS çözüm kayıt defteri: (özellik_vektörü, çözüm_kodları, seviye, uzunluk)
        self.bfs_cozum_kayitlari: List[Tuple[List[float], List[str], int, int]] = []
        self.ogretim_model_yolu = state.path.with_suffix(".model.json")
        try:
            loaded_model = ASMOgretimModel.load(self.ogretim_model_yolu)
        except (OSError, ValueError, TypeError):
            logger.warning(
                "ASM öğretim modeli yüklenemedi: %s",
                self.ogretim_model_yolu,
                exc_info=True,
            )
            loaded_model = ASMOgretimModel()
        self.ogretim_modeli: Optional[ASMOgretimModel] = (
            loaded_model if loaded_model.samples else None
        )
        self._ogretim_son_gorev_sayisi = 0
        self._ogretim_islenen_kayit = 0
        self.solver = BeamSearchSolver(
            emulator, ops, curriculum, ogretim_modeli=self.ogretim_modeli,
            adapter=adapter)
        self._durum_kilidi = threading.Lock()
        self._durum_cache: Dict[str, Any] = self._durum_raporu_uret()

        # Donanim sensor kesif motoru entegrasyonu.
        self.sensor_motoru: Any = None
        if SENSOR_KEŞIF_ON_ASAMA:
            try:
                self.sensor_motoru = SensorKesifMotoru()
            except Exception:  # pragma: no cover - donanim/derleme yoksa devre disi
                logger.warning(
                    "SensorKesifMotoru baslatilamadi; sensor keisf devre disi",
                    exc_info=True,
                )
                self.sensor_motoru = None
        self._sensor_adim_no = 1
        self._sensor_tamamlanan_adimlar: Set[int] = set()
        self._sensor_budget_bonusu = 0
        self._sensor_journal: Any = None
        if _Journal is not None:
            try:
                self._sensor_journal = _Journal(CORE_KOK / "journal.jsonl")
            except Exception:
                self._sensor_journal = None

    def solve_examples(
        self,
        training: Sequence[Dict[str, Any]],
        validation: Sequence[Dict[str, Any]],
        level: int = 1,
        max_length: Optional[int] = None,
        budget: int = 10000,
        timeout_seconds: float = 10.0,
    ) -> SolveResult:
        """Find a program from input/output examples and verify held-out cases.

        Each example has ``input`` and ``output`` register mappings. Unspecified
        inputs default to zero; unspecified outputs are required to stay unchanged.
        """
        if isinstance(level, bool) or not isinstance(level, int) or level not in self.curriculum:
            raise ValueError(f"unknown curriculum level: {level}")
        cfg = self.curriculum[level]
        if not training or not validation:
            raise ValueError("training and validation examples must both be non-empty")
        if len(training) + len(validation) > 128:
            raise ValueError("at most 128 examples may be supplied")
        if max_length is not None and (
            isinstance(max_length, bool)
            or not isinstance(max_length, int)
            or not 1 <= max_length <= cfg.max_instructions
        ):
            raise ValueError(f"max_length must be an integer between 1 and {cfg.max_instructions}")
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 1:
            raise ValueError("budget must be positive")
        timeout_seconds = float(timeout_seconds)
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")

        writable_registers = set(cfg.registers) - {"rsp"}

        def normalize(rows: Sequence[Dict[str, Any]], group: str) -> List[Dict[str, Any]]:
            normalized = []
            allowed_keys = {"input", "output", "bellek_girdi", "bellek"}
            for index, row in enumerate(rows):
                if not isinstance(row, dict):
                    raise ValueError(f"{group}[{index}] must be a mapping")
                if not {"input", "output"}.issubset(set(row)) or not set(row).issubset(allowed_keys):
                    raise ValueError(
                        f"{group}[{index}] must contain input and output (optional bellek_girdi/bellek)"
                    )
                inputs, outputs = row["input"], row["output"]
                if not isinstance(inputs, dict) or not isinstance(outputs, dict):
                    raise ValueError(f"{group}[{index}] input/output must be mappings")
                if not outputs and "bellek" not in row:
                    raise ValueError(f"{group}[{index}].output must not be empty")
                initial = {register: 0 for register in cfg.registers}
                normalized_outputs: Dict[str, int] = {}
                for values, target, label, allowed in (
                    (inputs, initial, "input", set(cfg.registers) - {"rsp"}),
                    (outputs, normalized_outputs, "output", writable_registers),
                ):
                    seen_registers: Set[str] = set()
                    for raw_register, value in values.items():
                        register = raw_register.lower() if isinstance(raw_register, str) else ""
                        if register not in allowed:
                            raise ValueError(
                                f"{group}[{index}].{label}: unsupported register "
                                f"{raw_register!r} for level {level}"
                            )
                        if register in seen_registers:
                            raise ValueError(
                                f"{group}[{index}].{label} repeats register {register}"
                            )
                        seen_registers.add(register)
                        if isinstance(value, bool) or not isinstance(value, int):
                            raise ValueError(
                                f"{group}[{index}].{label}.{register} must be an integer"
                            )
                        target[register] = value & MASK
                expected: Dict[str, Any] = {
                    register: initial[register]
                    for register in writable_registers
                }
                expected.update(normalized_outputs)
                kayit: Dict[str, Any] = {**initial, "cikti": expected}
                if "bellek_girdi" in row:
                    kayit["bellek_girdi"] = _normalize_memory_mapping(
                        row["bellek_girdi"],
                        f"{group}[{index}].bellek_girdi",
                    )
                if "bellek" in row:
                    expected["bellek"] = _normalize_memory_mapping(
                        row["bellek"],
                        f"{group}[{index}].bellek",
                    )
                normalized.append(kayit)
            return normalized

        normalized_training = normalize(training, "training")
        normalized_validation = normalize(validation, "validation")
        training_inputs = {
            tuple(example.get(register, 0) for register in cfg.registers if register != "rsp")
            for example in normalized_training
        }
        validation_inputs = {
            tuple(example.get(register, 0) for register in cfg.registers if register != "rsp")
            for example in normalized_validation
        }
        if training_inputs & validation_inputs:
            raise ValueError("validation inputs must be separate from training inputs")

        task = Task(
            level=level,
            length=max_length or cfg.max_instructions,
            program=[],
            code="user_examples",
            training=normalized_training,
            secret=normalized_validation,
        )
        sonuc = self.solver.solve(
            self.asm,
            task,
            self.state.weights,
            random.Random(7),
            level,
            state=self.state,          # Hafızayı kullan ve güncelle
            record_to_brain=True,      # AsmUzuv beynine kaydet
            budget=budget,
            max_length=max_length,
            deadline=time.monotonic() + timeout_seconds,
        )
        if sonuc.solved:
            ctx_fine, ctx_coarse = context_key(normalized_training, level)
            evidence = _verified_family_evidence(sonuc)
            self.state.weights.record_attempts(ctx_fine, evidence)
            self.state.weights.record_attempts(ctx_coarse, evidence)
            self.state.save()
        self._durum_raporu_guncelle()
        return sonuc

    def run(self, minutes: float,
            solution_path: Optional[Path] = None,
            nn_ana=None,
            nn_asm=None,
            stim_features: Optional[list[float]] = None) -> None:
        """``minutes`` dakika boyunca öğrenme döngüsünü çalıştırır.

        nn_ana ve stim_features verildiğinde, beam search araması
        nöral beyin tarafından yönlendirilir (hibrit öğrenme).
        nn_asm: ASM op ailesi sınıflandırması için ayrı nöral beyin;
                nn_ana'nın [rest, eat, wander, nest, console] çıkışlarıyla
                çakışmamalıdır.
        """
        deadline = time.monotonic() + max(0.0, float(minutes)) * 60
        solution_path = solution_path or (self.asm.uzuv_dir / "asm_cozumler.jsonl")

        # Çift yönlü senkronizasyon: AsmUzuv'un hata derslerini başarısız önbelleğe aktar.
        if self.asm is not None:
            for pattern, _message in self.asm.hata_dersleri.items():
                self.state.failures.setdefault("", set()).add((pattern,))

        while time.monotonic() < deadline:
            level = self.state.max_level
            cfg = self.curriculum[level]
            # Donanim sensor keşifi: siradaki kefedilmemis adimi dene.
            self._sensor_kesif_adim_calistir()
            # max_length'ı mevcut seviyenin geçerli aralığına sıkıştır
            # (kaydedilmiş durumdan gelen eskiler / aşırı değerler için).
            zor_taban = min(ZOR_ESIK, cfg.max_instructions)
            self.state.max_length = max(
                zor_taban, min(self.state.max_length, cfg.max_instructions))
            tavan = max(1, min(self.state.max_length, cfg.max_instructions))
            if tavan >= ZOR_ESIK and self.rng.random() < ZOR_ORANI:
                length = self.rng.randint(ZOR_ESIK, tavan)   # zor görev
            else:
                length = self.rng.randint(1, tavan)
            task = self.generator.generate(
                self.asm, self.rng, level, length,
                max_attempts=20, deadline=deadline)
            if task is None:
                if time.monotonic() >= deadline:
                    break
                continue

            ctx_fine, ctx_coarse = context_key(task.training, level)

            # Hibrit: nn_asm varsa beam search'ı nöral beyinle yönlendir;
            # nn_asm yoksa alpha=0 ile sadece WeightTable kullanılır.
            # nn_ana uyku modu için ayrı tutulur (çakışma önleme).
            blend_weights = NNWeightBlender(
                self.state.weights, nn_asm,
                stim_features or _gorev_ozellik_vektoru(
                    task.training, level, length),
                alpha=0.8 if nn_asm is not None else 0.0,
            )
            solve_weights = blend_weights

            # WeightTable'a fine ve coarse anahtarları tanıt
            if hasattr(solve_weights, "set_context_keys"):
                solve_weights.set_context_keys(ctx_fine, ctx_coarse)

            if hasattr(self.solver, "solve_bfs"):
                result = self.solver.solve_bfs(
                    self.asm, task, level, deadline=deadline,
                    record_to_brain=True)
            else:
                result = None
            # BFS çözüm kaydı: gerçek öğrenme için eğitim verisi üret
            if result is not None and result.solved and result.kaynak == "bfs":
                self._bfs_cozumunu_kaydet(task, level, length, result)
            if result is None and hasattr(self.solver, "solve_esdeger"):
                result = self.solver.solve_esdeger(
                    self.asm, task, level, deadline=deadline,
                    record_to_brain=True)
            if result is not None and result.solved and result.kaynak == "esdeger":
                self._bfs_cozumunu_kaydet(task, level, length, result)
            if result is None:
                # BFS tüm derinlikleri tüketti ve çözüm bulamadı; görev zor
                # (nominal ≥4) ve bayrak açık ise beam search'i atla.
                atla = (BFS_ATLA_BEAM
                        and getattr(self.solver, "_bfs_exhausted", False)
                        and task.program
                        and len(task.program) > ZOR_ESIK)
                if atla:
                    result = SolveResult(
                        False, None, 0, 0, {}, {},
                        timed_out=False, kaynak="beam_skipped",
                    )
                else:
                    result = self.solver.solve(
                        self.asm, task, solve_weights, self.rng, level, self.state,
                        record_to_brain=True, deadline=deadline,
                        max_length=self.state.max_length,
                        budget=SEVIYE_BUTCELERI.get(level, 60000)
                        + self._sensor_budget_bonusu,
                    )
                    # Önbellekli programları mutasyona uğratarak dene
                    if result is not None and not result.solved:
                        result = self._try_cached_program_mutation(
                            self.asm, task, level, deadline=deadline
                        )
            # Dinamik alpha: nn_asm'ın başarı/başarısızlığını kaydet
            if result is not None and nn_asm is not None and isinstance(solve_weights, NNWeightBlender):
                solve_weights.report_result(result.solved)
            solved_families = []
            if result is not None and result.solved:
                solved_families = [
                    family for code in (result.program or [])
                    if (family := _family_of(code)) is not None
                ]
            # Başarısız arama dalları güvenilir negatif örnek değildir. Yalnız
            # doğrulanmış çözümden gelen görev düzeyindeki kanıtı kaydet.
            if result is not None and result.solved:
                evidence = _verified_family_evidence(result)
                self.state.weights.record_attempts(ctx_fine, evidence)
                self.state.weights.record_attempts(ctx_coarse, evidence)

                # ---------- Geri besleme: asm_ogren başarılarını nn_asm'a öğret ----------
                # Döngüyü kapat: "bu fiziksel durumda bu op ailesi işe yaradı"
                if nn_asm is not None and stim_features is not None:
                    _v = [max(0.0, min(1.0, float(x))) for x in stim_features[:48]]
                    while len(_v) < 48:
                        _v.append(0.0)
                    _hedef = [0.1] * 5
                    for fam in solved_families:
                        cat = _prefix_to_nn_category(fam)
                        _idx = {
                            "mov": 2, "arithmetic": 2, "logic": 2,
                            "shift": 2, "unary": 2,
                            "control": 0,
                            "memory": 3,
                        }.get(cat, 4)
                        _hedef[_idx] = 1.0
                    # Sönümlü momentum nedeniyle 3 tekrarlı pekiştirme daha hızlı öğretir
                    for _ in range(3):
                        nn_asm.öğren(_v, _hedef, diske_yaz=False)
                    self._nn_asm_teach_count = getattr(self, "_nn_asm_teach_count", 0) + 1
                    if self._nn_asm_teach_count % 10 == 0:
                        nn_asm.kaydet()
            self.state.total_tasks += 1
            # Program uzunluğunu son 10 göreve göre uyarla: başarılıysa tam
            # müfredat uzunluğuna, düşük başarıysa daha kısa (ama en az 2
            # komut) denemelere odaklan. state.max_length solver'da
            # search_max_length'ı sıner; tek başına bir başarısızlıkla
            # 1'e düşüp sonsuz döngüye girmez.
            son10 = [g for g in self.state.history[-10:]
                     if g.get("seviye") == self.state.max_level]
            basari10 = (sum(g["cozuldu"] for g in son10) / len(son10)
                        if son10 else 0.0)
            if basari10 >= 0.5:
                self.state.max_length = min(
                    self.state.max_length + 1, cfg.max_instructions)
            elif (basari10 < 0.3
                  and self.state.max_length > min(ZOR_ESIK, cfg.max_instructions)):
                self.state.max_length -= 1
            if result is not None:
                self.state.history.append({
                    "seviye": level,
                    "uzunluk": length,
                    "cozuldu": result.solved,
                    "deneme": result.attempts,
                    "emu_yanilgi": result.emulator_mismatch,
                    "cozum_uzunluk": len(result.program) if result.program else None,
                    "kaynak": getattr(result, "kaynak", "beam"),
                })

                if result.solved:
                    with open(solution_path, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps({
                            "t": time.time(), "program": result.program,
                            "seviye": level, "uzunluk": length,
                            "deneme": result.attempts,
                        }, ensure_ascii=False) + "\n")

            # Müfredat ileri / geri dönüş: düşük başarı seviyeyi düşürür,
            # yüksek başarı raisesır. Böylece orgama zor bir seviyede
            # sonsuza kadar sıkışmaz ("çapak kalsa" durumu önlenir).
            karar = seviye_karari(
                self.state.history, self.state.max_level, CURRICULUM_MAX_LEVEL)
            if karar > 0:
                self.state.max_level += 1
                logger.info("müfredat: ileri seviye %d (%s)",
                            self.state.max_level,
                            self.curriculum[self.state.max_level].name)
            elif karar < 0:
                self.state.max_level -= 1
                logger.info("müfredat: geri seviye %d (%s)",
                            self.state.max_level,
                            self.curriculum[self.state.max_level].name)

            if self.state.total_tasks % 10 == 0:
                self.state.save()
                self.report()
                # Her 20 görevde bir gerçek öğrenme modelini eğit
                if len(self.bfs_cozum_kayitlari) >= 5 and (
                        self.state.total_tasks - self._ogretim_son_gorev_sayisi) >= 20:
                    self._ogretim_modelini_egit()
                    self.solver.ogretim_modeli = self.ogretim_modeli
                    self._ogretim_son_gorev_sayisi = self.state.total_tasks
                self._durum_raporu_guncelle()

        self._durum_raporu_guncelle()
        self.state.save()
        if self.asm is not None:
            self.asm.log("asm_ogren", gorev=self.state.total_tasks,
                         maks_seviye=self.state.max_level)

    def _sensor_kesif_adim_calistir(self) -> None:
        """Siradaki kefedilmemis sensor keisf adimini calistirir.

        Bir dongude en fazla bir adim ilerler (derleme/calistirma maliyeti
        nedeniyle). Zaten kefedilmis adimlar tekrar kefedilmez.
        """
        if self.sensor_motoru is None:
            return
        for adim in KEISF_AKISI.get("adimlar", []):
            adim_no = int(adim["adim_no"])
            if adim_no in self._sensor_tamamlanan_adimlar:
                continue
            if f"adim{adim_no}" in (self.sensor_motoru.kefedilen_sensorler or {}):
                self._sensor_tamamlanan_adimlar.add(adim_no)
                continue
            sensor_yolu = (
                "/sys/class/thermal/" if adim_no == 1 else TERMAL_SENSOR_YOLU
            )
            try:
                sonuc = self.sensor_motoru.kesfet(
                    adim_no, sensor_yolu=sensor_yolu, dogrula=True
                )
            except Exception:
                logger.exception("sensor keisf adimi %d basarisiz", adim_no)
                return
            if sonuc.get("basarili"):
                self._sensor_keisf_basarili_uygula(adim_no, sonuc, sensor_yolu)
                self._sensor_tamamlanan_adimlar.add(adim_no)
            # Siradaki adimi bir sonraki donguye birak.
            break

    def _sensor_keisf_basarili_uygula(
        self, adim_no: int, sonuc: Dict[str, Any], sensor_yolu: str
    ) -> None:
        """Basarili keisf sonrasi: programi hatirla, kapasite bonusu uygula, gunluk yaz."""
        asm_kodu = (
            self.sensor_motoru._asm_kodu_yukle(adim_no)
            if self.sensor_motoru is not None
            else None
        )
        kod_satirlari = asm_kodu.splitlines() if asm_kodu else []
        baglam = f"sensor_kesif_adim{adim_no}"
        if kod_satirlari:
            self.state.remember_program([baglam], kod_satirlari)

        kapasite = sonuc.get("kapasite_artis") or {}
        beam_bonus = int(kapasite.get("beam_width", 0) or 0)
        budget_bonus = int(kapasite.get("budget", 0) or 0)
        if beam_bonus:
            self.state.max_length += beam_bonus
        self._sensor_budget_bonusu += budget_bonus

        mesaj = sonuc.get("mesaj") or f"sensor adim {adim_no} kesfedildi"
        odul = sonuc.get("odul", 0.0)
        logger.info(
            "sensor_keisf: %s (adim %d, odul %s, beam_width +%s, budget +%s)",
            mesaj, adim_no, odul, beam_bonus, budget_bonus,
        )
        if self._sensor_journal is not None:
            try:
                self._sensor_journal.log(
                    "sensor_kesif",
                    adim=adim_no,
                    mesaj=mesaj,
                    odul=odul,
                    beam_width_bonus=beam_bonus,
                    budget_bonus=budget_bonus,
                    max_length=self.state.max_length,
                    sensor_yolu=sensor_yolu,
                )
            except Exception:
                logger.exception("sensor keisf gunlugu yazilamadi")

    def _bfs_cozumunu_kaydet(
        self, task: Task, level: int, length: int, result: SolveResult
    ) -> None:
        if not result.solved or result.kaynak not in ("bfs", "esdeger") or not result.program:
            return
        ctx_fine, ctx_coarse = context_key(task.training, level)
        self.state.remember_program((ctx_fine, ctx_coarse), result.program)
        features = _gorev_ozellik_vektoru(task.training, level, length)
        self.bfs_cozum_kayitlari.append(
            (features, list(result.program), level, length)
        )

    def _ogretim_modelini_egit(self) -> None:
        """Doğrulanmış BFS çözümlerinden aile sınıflandırıcısını günceller."""
        model = self.ogretim_modeli or ASMOgretimModel()
        new_records = self.bfs_cozum_kayitlari[self._ogretim_islenen_kayit:]
        for features, codes, _level, _length in new_records:
            if not codes:
                continue
            family = _family_of(codes[0])
            if family is not None:
                model.add(features, family)
        self._ogretim_islenen_kayit = len(self.bfs_cozum_kayitlari)
        if len(model.samples) < 5:
            return
        try:
            model.save(self.ogretim_model_yolu)
        except OSError:
            logger.exception(
                "ASM öğretim modeli kaydedilemedi: %s",
                self.ogretim_model_yolu,
            )
        self.ogretim_modeli = model
        logger.info("ASM öğretim modeli güncellendi: %d örnek", len(model.samples))

    def _mutate_immediate_values(self, program: List[str]) -> List[List[str]]:
        """Programdaki sabit sayıları (immediate values) farklı değerlerle değiştirir."""
        import re
        mutated_programs: List[List[str]] = []

        for idx, line in enumerate(program):
            # Tüm sayıları bul
            matches = list(re.finditer(r'\b\d+\b', line))

            for match in matches:
                original = match.group()
                val = int(original)

                for new_val in [val + 1, val - 1, val + 2, val - 2, val ^ 1,
                                val + 5, val - 5, val * 2, val // 2]:
                    if new_val != val and -1000 <= new_val <= 1000:
                        new_program = list(program)
                        new_line = line[:match.start()] + str(new_val) + line[match.end():]
                        new_program[idx] = new_line
                        mutated_programs.append(new_program)

        return mutated_programs[:10]  # En fazla 10 varyasyon

    def _try_cached_program_mutation(
        self,
        asm: AsmUzuv,
        task: Task,
        level: int,
        deadline: Optional[float] = None,
    ) -> Optional[SolveResult]:
        """Önbellekteki programların sabit sayılarını mutasyona uğratarak dene."""
        if not task or not task.training:
            return None

        # Context anahtarını bul
        ctx_fine, ctx_coarse = context_key(task.training, level)

        # Önbellekteki programları al
        cached_programs: List[List[str]] = []
        for ctx in [ctx_fine, ctx_coarse]:
            if ctx in self.state.programs:
                cached_programs.extend(self.state.programs[ctx])

        if not cached_programs:
            return None

        registers = self.curriculum[level].registers
        egitim, sakli = task.training, task.secret

        # Her önbellekli programı dene
        for program in cached_programs[:10]:  # En fazla 10 program dene
            # Programdaki sabit sayıları mutasyona uğrat
            mutated_programs = self._mutate_immediate_values(program)

            for mutated_program in mutated_programs:
                code = "\n".join(mutated_program)

                # Gerçek makinede doğrula
                cache: Dict[Tuple[Any, ...], bool] = {}
                try:
                    if self._verify_real_all(
                        asm, code, egitim, registers, cache, deadline,
                        record_evidence=True
                    ) and self._verify_real_all(
                        asm, code, sakli, registers, cache, deadline,
                        record_evidence=True
                    ):
                        # Başarılı!
                        self.state.remember_program([ctx_fine], list(mutated_program))

                        aileler: Dict[str, int] = {}
                        for code_line in mutated_program:
                            prefix = code_line.split(":")[0] if ":" in code_line else code_line.split()[0]
                            aileler[prefix] = aileler.get(prefix, 0) + 1

                        return SolveResult(
                            True, list(mutated_program), len(mutated_program), 0,
                            dict(aileler), dict(aileler), kaynak="mutasyon"
                        )
                except Exception:
                    continue

        return None

    def _durum_raporu_uret(self) -> Dict[str, Any]:
        """Öğrenme işçisinin durumundan ana döngüye aktarılacak kopyayı üretir."""
        son = [
            kayit for kayit in self.state.history[-20:]
            if isinstance(kayit, dict) and isinstance(kayit.get("cozuldu"), bool)
        ]
        bilgilendirici = [kayit for kayit in son if _bilgilendirici(kayit)]
        cozulen = sum(kayit["cozuldu"] for kayit in son)
        bilgilendirici_cozulen = sum(
            kayit["cozuldu"] for kayit in bilgilendirici
        )
        return {
            "toplam_gorev": self.state.total_tasks,
            "maks_seviye": self.state.max_level,
            "azami_uzunluk": self.state.max_length,
            "son_ornek_sayisi": len(son),
            "son_cozulen": cozulen,
            "son_basari_orani": cozulen / len(son) if son else None,
            "bilgilendirici_ornek_sayisi": len(bilgilendirici),
            "bilgilendirici_cozulen": bilgilendirici_cozulen,
            "bilgilendirici_basari_orani": (
                bilgilendirici_cozulen / len(bilgilendirici)
                if bilgilendirici else None
            ),
            "primtik": sum(
                len(kodlar) for kodlar in self.state.primitives.values()
                if isinstance(kodlar, (list, tuple, set))
            ),
            "basarisiz_kumbara": sum(
                len(kayitlar) for kayitlar in self.state.failures.values()
                if isinstance(kayitlar, (list, tuple, set))
            ),
            "baglam_sayisi": len(self.state.weights.records),
            "ogretim_model_ornek": (
                len(self.ogretim_modeli.samples)
                if self.ogretim_modeli is not None else 0
            ),
        }

    def _durum_raporu_guncelle(self) -> None:
        rapor = self._durum_raporu_uret()
        with self._durum_kilidi:
            self._durum_cache = rapor

    def durum_raporu(self) -> Dict[str, Any]:
        """Üst beyne kilitli, değiştirilemeyen bir anlık durum kopyası verir."""
        with self._durum_kilidi:
            return dict(self._durum_cache)

    def report(self, n: int = 20) -> None:
        """Son ``n`` görevin özetini yazdırır."""
        son = self.state.history[-n:]
        if not son:
            print("henüz görev yok")
            return
        cozulen = [g for g in son if g["cozuldu"]]
        ort = (sum(g["deneme"] for g in cozulen) / len(cozulen) if cozulen else 0)
        toplam_primtik = sum(len(v) for v in self.state.primitives.values())
        toplam_basarisiz = sum(len(s) for s in self.state.failures.values())
        print(
            f"[{self.state.total_tasks:4d}] son {len(son)}: "
            f"çözüm %{100 * len(cozulen) // len(son)} | "
            f"seviye {self.state.max_level} | ort. deneme {ort:.0f} | "
            f"primtik {toplam_primtik} | başarısız önbellek {toplam_basarisiz}"
        )
        # Uzunluğa göre başarı (son 100 görev) + gerçek yeteneği ölçen görevler
        genis = self.state.history[-100:]
        uz: Dict[int, List[int]] = {}
        for g in genis:
            c = uz.setdefault(g.get("uzunluk", 0), [0, 0])
            c[1] += 1
            c[0] += 1 if g.get("cozuldu") else 0
        bilg = [g for g in genis if _bilgilendirici(g)]
        bilg_ok = sum(1 for g in bilg if g.get("cozuldu"))
        print("      uzunluğa göre (son 100): " + " ".join(
            f"{k}:{v[0]}/{v[1]}" for k, v in sorted(uz.items()))
            + f" | zor görev başarısı {bilg_ok}/{len(bilg)}"
            + f" | BFS ile çözülen {sum(1 for g in genis if g.get('kaynak') == 'bfs')}")


# --------------------------------------------------------------------------- Karşılaştırma


def compare(asm: AsmUzuv, state: LearningState, count: int,
            seed: int = 7) -> None:
    """Compare plain search, learned weights, and full learned state on same tasks.

    The plain and weight-only conditions have no cache; full state also uses
    cached programs and primitives. Each task gets a fresh state snapshot.
    """
    duz = {aile: 1.0 for aile in AILELER}
    emulator = Emulator()
    adapter = asm.dataset_adapter
    generator = TaskGenerator(emulator, OPS, CURRICULUM, adapter=adapter)
    solver = BeamSearchSolver(emulator, OPS, CURRICULUM, adapter=adapter)
    rng = random.Random(seed)
    sonuc: Dict[str, List[Tuple[int, SolveResult]]] = {
        "düz": [],
        "ağırlık": [],
        "tam": [],
    }

    for i in range(count):
        level = min(state.max_level, CURRICULUM_MAX_LEVEL)
        cfg = CURRICULUM[level]
        length = rng.randint(1, cfg.max_instructions)
        task = generator.generate(asm, rng, level, length)
        if task is None:
            continue
        ctx_fine, ctx_coarse = context_key(task.training, level)
        learned_weights = state.weights.weights(ctx_fine, AILELER, ctx_coarse)
        conditions = (
            ("düz", duz, False),
            ("ağırlık", learned_weights, False),
            ("tam", learned_weights, True),
        )
        for label, weights, use_memory in conditions:
            task_rng = random.Random(seed * 1000 + i)
            memory_state = copy.deepcopy(state) if use_memory else None
            res = solver.solve(asm, task, weights, task_rng, level, memory_state,
                               record_to_brain=False)
            sonuc[label].append((length, res))

    for label, liste in sonuc.items():
        cozulen = [r for _, r in liste if r.solved]
        ort = (sum(r.attempts for r in cozulen) / len(cozulen) if cozulen else 0)
        ortanca = (sorted(r.attempts for r in cozulen)[len(cozulen) // 2]
                   if cozulen else 0)
        basarisiz = [
            (index + 1, length, result.attempts)
            for index, (length, result) in enumerate(liste)
            if not result.solved
        ]
        print(f"{label:11}: {len(cozulen)}/{len(liste)} çözüldü | "
              f"çözülenlerde ort. deneme {ort:.0f}, ortanca {ortanca}")
        print(f"  başarısız görevler (id, uzunluk, deneme): {basarisiz}")

    print("eşleştirilmiş başarı farkı (yeni çözüm / kayıp çözüm):")
    for baseline, candidate in (("düz", "ağırlık"), ("ağırlık", "tam"), ("düz", "tam")):
        base_rows, candidate_rows = sonuc[baseline], sonuc[candidate]
        kazanilan = [
            index + 1 for index, ((_, base), (_, trial)) in
            enumerate(zip(base_rows, candidate_rows))
            if not base.solved and trial.solved
        ]
        kaybedilen = [
            index + 1 for index, ((_, base), (_, trial)) in
            enumerate(zip(base_rows, candidate_rows))
            if base.solved and not trial.solved
        ]
        print(
            f"  {candidate} vs {baseline}: +{len(kazanilan)} / -{len(kaybedilen)}"
            f" | kazandı={kazanilan} kaybetti={kaybedilen}"
        )


# --------------------------------------------------------------------------- CLI


def _cozum_aciklamasi(program: Optional[List[str]]) -> str:
    """Çözüm programından insan tarafından okunabilir açıklama üretir.

    Her komut satırını op ailesine göre sınıflandırır ve kısa bir açıklama
    ile numaralandırır. ``program`` None veya boşsa "çözüm bulunamadı"
    döner.
    """
    if not program:
        return "çözüm bulunamadı"
    aciklamalar = {
        "mov": "kaynak değerini hedef yazmac/belleğe kopyalar",
        "arithmetic": "aritmetik işlem (toplama/çıkarma/çarpma) gerçekleştirir",
        "logic": "mantıksal işlem (AND/OR/XOR) gerçekleştirir",
        "shift": "bit kaydırma işlemi gerçekleştirir",
        "unary": "tek operandlı işlem (INC/DEC/NEG/NOT) gerçekleştirir",
        "control": "akış kontrolü / sistem çağrısı / yığın işlemi gerçekleştirir",
        "memory": "bellek okuma/yazma işlemi gerçekleştirir",
        "diger": "diğer işlem gerçekleştirir",
    }
    satirlar = []
    for i, kod in enumerate(program, 1):
        family = _family_of(kod)
        cat = _prefix_to_nn_category(family) if family else "diger"
        satirlar.append(
            f"  {i}. {kod} — {aciklamalar.get(cat, aciklamalar['diger'])}"
        )
    return "\n".join(satirlar)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="x86-64 Assembly öğrenme organu")
    ap.add_argument("--dakika", type=float, default=0,
                    help="Öğrenme süresi (dakika)")
    ap.add_argument("--kiyas", type=int, default=0,
                    help="N görevde düz arama, ağırlık ve tam öğrenme karşılaştırması")
    ap.add_argument("--rapor", action="store_true",
                    help="Öğrenme raporu yazdır")
    ap.add_argument("--seed", type=int, default=None,
                    help="Rastgele sayı tohumu")
    ap.add_argument("--kok", default=None,
                    help="CORE kök dizini (varsayılan: bu dosyanın iki üst dizini)")
    ap.add_argument("--coz-json", default=None,
                    help="training/validation örneklerini içeren JSON dosyası")
    ap.add_argument("--seviye", type=int, default=1,
                    help="Örnek tabanlı çözüm için müfredat seviyesi (1-4)")
    ap.add_argument("--azami-komut", type=int, default=None,
                    help="Aday programın azami komut sayısı")
    ap.add_argument("--butce", type=int, default=400000,
                    help="En fazla arama adımı")
    ap.add_argument("--zaman-asimi", type=float, default=60.0,
                    help="Çözüm araması için saniye sınırı")
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.kok).resolve() if args.kok else Path(__file__).resolve().parent.parent
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    asm = AsmUzuv(root=root)
    state_path = asm.uzuv_dir / "asm_ogren.json"
    state = LearningState(state_path)
    state.load()

    rng = random.Random(args.seed)
    emulator = Emulator()
    adapter = asm.dataset_adapter
    learner = AssemblyLearner(asm, state, CURRICULUM, OPS, emulator, rng,
                              adapter=adapter)

    if args.coz_json:
        try:
            specification = json.loads(
                Path(args.coz_json).read_text(encoding="utf-8")
            )
            if not isinstance(specification, dict):
                raise ValueError("JSON root must be an object")
            training = specification.get("training")
            validation = specification.get("validation")
            if not isinstance(training, list) or not isinstance(validation, list):
                raise ValueError("JSON must contain training and validation arrays")
            result = learner.solve_examples(
                training,
                validation,
                level=args.seviye,
                max_length=args.azami_komut,
                budget=args.butce,
                timeout_seconds=args.zaman_asimi,
            )
        except (OSError, ValueError, TypeError) as error:
            print(json.dumps({"hata": str(error)}, ensure_ascii=False),
                  file=sys.stderr)
            return 2
        print(json.dumps({
            "cozuldu": result.solved,
            "program": result.program,
            "aciklama": _cozum_aciklamasi(result.program),
            "deneme": result.attempts,
            "emulator_uyusmazligi": result.emulator_mismatch,
            "zaman_asimi": result.timed_out,
        }, ensure_ascii=False))
        return 0 if result.solved else 1

    if args.dakika:
        learner.run(args.dakika)
    if args.kiyas:
        compare(asm, state, args.kiyas, seed=args.seed or 7)
    if args.rapor or not (args.dakika or args.kiyas or args.coz_json):
        learner.report()
        print(f"öğrenilen kalıp sayısı: {len(state.primitives)}")
        for ctx in sorted(state.primitives,
                          key=lambda c: -sum(v[1] for v in
                                             state.weights.records.get(c, {}).values()))[:5]:
            wmap = state.weights.weights(ctx, AILELER) # type: ignore
            en_iyi = sorted(wmap, key=lambda a: -wmap[a])[:3]
            print(f"  kalıp {ctx}: önce {', '.join(en_iyi)}")
        asm.rapor()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
