"""asm_ogren — sabitler ve temel türler.

Bu modül, asm_ogren.py'nin diğer alt modülleri arasında paylaşılan
sabitleri ve temel işlevi barındırır. Hiçbir diğer uzuv alt modülünü
içe aktarmamalıdır (dairesel import önleme).
"""

from __future__ import annotations

import os
import re
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

# --------------------------------------------------------------------------- Sabitler

MASK: int = (1 << 64) - 1
"""64 bitlik maske: x86-64 register sıfırlama sınırı."""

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
SEVIYE_BUTCELERI: Dict[int, int] = {1: 15000, 2: 45000, 3: 120000, 4: 300000}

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

_REGISTER_RE = re.compile(
    r"\b(rax|rbx|rcx|rdx|rsi|rdi|rbp|rsp|r8|r9|r10|r11|r12|r13|r14|r15)\b"
)

# --------------------------------------------------------------------------- Özel sabitler

BF_PAY: float = float(os.environ.get("ASM_BF_PAY", "0.25"))
"""Beam öncesi kaba kuvvet aşamalarının bütçe payısı."""

_EXACT_BONUS: float = 1000.0
"""Tam eşleşen adaya verilen işaret puanı."""

SENSOR_KESIF_ON_ASAMA: bool = (
    os.environ.get("SENSOR_KESIF_ON_ASAMA", "1").strip().lower()
    not in ("0", "false", "no", "off", "")
)
"""Sensör keşif entegrasyonunun etkinleştirip etkinleştirmediğini denetler."""

import json
from pathlib import Path
_CORE_KOK = Path(__file__).resolve().parent.parent

def _termal_sensor_yolu() -> str:
    varsayilan = "/sys/class/thermal/thermal_zone1/temp"
    try:
        veri = json.loads(
            (_CORE_KOK / "uzuv" / "duyu_haritasi" / "termal.json").read_text(encoding="utf-8")
        )
        return str(veri.get("yol", varsayilan))
    except Exception:
        return varsayilan

TERMAL_SENSOR_YOLU = _termal_sensor_yolu()
"""Adim 2 ve 3 icin kullanilacak termal sensör yolu."""

_FLOW_CONTROL_CODES = {"jmp", "jz", "jnz", "call", "ret", "push", "pop", "syscall"}

# --------------------------------------------------------------------------- Seviye 4 şablon kalıpları (template patterns)

# Seviye 4 (tam x86-64) için çoklu komutlu şablon kalıpları.
# Her kalıp: (ad, kod_satırları_listesi, op_kurucu_fonksiyon)
# Bu kalıplar beam search'e düşmeden önce denenir ve sık karşılaşılan
# x86-64 idiomlarını hızlıca deneme imkanı sağlar.
LEVEL4_TEMPLATES: List[Tuple[str, List[str], Callable]] = []

def _l4_mov_imm_add_imm(reg: str, imm1: int, imm2: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("mov:ri", f"mov {reg}, {imm1}", _mov_imm(reg, imm1)),
        ("add:ri", f"add {reg}, {imm2}", _binary_imm(reg, imm2, "add", BINARY_OPS["add"])),
    ]

def _l4_xor_reg_add_imm(reg: str, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("xor:rr", f"xor {reg}, {reg}", _binary_op(reg, reg, "xor", BINARY_OPS["xor"])),
        ("add:ri", f"add {reg}, {imm}", _binary_imm(reg, imm, "add", BINARY_OPS["add"])),
    ]

def _l4_mov_reg_add_imm(r1: str, r2: str, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("mov:rr", f"mov {r1}, {r2}", _mov_reg(r1, r2)),
        ("add:ri", f"add {r1}, {imm}", _binary_imm(r1, imm, "add", BINARY_OPS["add"])),
    ]

def _l4_shl_reg_add_imm(reg: str, shift: int, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("shl:ri", f"shl {reg}, {shift}", _shift_imm(reg, shift, True)),
        ("add:ri", f"add {reg}, {imm}", _binary_imm(reg, imm, "add", BINARY_OPS["add"])),
    ]

def _l4_mov_mem_add_imm(reg: str, mem_reg: str, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("mov:ra-[rb]", f"mov {reg}, [{mem_reg}]", _binary_mem_read(reg, mem_reg, "add", BINARY_OPS["add"])),
    ]

def _l4_push_pop(r1: str, r2: str) -> List[Tuple[str, str, Callable]]:
    return [
        (f"push:{r1}", f"push {r1}", lambda state, ra=r1: (
            state["yigin"].append(state[ra]),
            state.__setitem__("rsp", (state["rsp"] - 8) & MASK))),
        (f"pop:{r2}", f"pop {r2}", lambda state, ra=r2: (
            state.__setitem__(ra, state["yigin"].pop()),
            state.__setitem__("rsp", (state["rsp"] + 8) & MASK))
        if state["yigin"] else None),
    ]

def _l4_cmp_reg_jz(reg: str, imm: int, label: str = "son") -> List[Tuple[str, str, Callable]]:
    return [
        ("cmp:ri", f"cmp {reg}, {imm}", lambda state, r=reg, v=imm: _cmp_imm(state, r, v)),
        (f"jz:{label}", f"jz {label}", lambda state, l=label: state.__setitem__(
            "pc", state["_label_pos"].get(l, state["pc"] + 1))),
    ]

def _l4_add_reg_sub_imm(r1: str, r2: str, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("add:rr", f"add {r1}, {r2}", _binary_op(r1, r2, "add", BINARY_OPS["add"])),
        ("sub:ri", f"sub {r1}, {imm}", _binary_imm(r1, imm, "sub", BINARY_OPS["sub"])),
    ]

def _l4_lea_reg_add_imm(reg: str, src: str, scale: int, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("lea:r", f"lea {reg}, [{src} + {src}*{scale}]", _lea(reg, src, scale)),
        ("add:ri", f"add {reg}, {imm}", _binary_imm(reg, imm, "add", BINARY_OPS["add"])),
    ]

def _l4_mov_reg_xor_imm(r1: str, r2: str, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("mov:rr", f"mov {r1}, {r2}", _mov_reg(r1, r2)),
        ("xor:ri", f"xor {r1}, {imm}", _binary_imm(r1, imm, "xor", BINARY_OPS["xor"])),
    ]

def _l4_imul_reg_add_imm(r1: str, r2: str, imm: int) -> List[Tuple[str, str, Callable]]:
    return [
        ("imul:rr", f"imul {r1}, {r2}", _binary_op(r1, r2, "imul", BINARY_OPS["imul"])),
        ("add:ri", f"add {r1}, {imm}", _binary_imm(r1, imm, "add", BINARY_OPS["add"])),
    ]

def _l4_xor_reg_add_reg(r1: str, r2: str, r3: str) -> List[Tuple[str, str, Callable]]:
    return [
        ("xor:rr", f"xor {r1}, {r1}", _binary_op(r1, r1, "xor", BINARY_OPS["xor"])),
        ("add:rr", f"add {r1}, {r2}", _binary_op(r1, r2, "add", BINARY_OPS["add"])),
        ("add:rr", f"add {r1}, {r3}", _binary_op(r1, r3, "add", BINARY_OPS["add"])),
    ]

def _cmp_imm(state, reg: str, imm: int) -> None:
    fark = (state[reg] - imm) & MASK
    state["ZF"] = 1 if fark == 0 else 0
    state["CF"] = 1 if state[reg] < imm else 0
    state["OF"] = 1 if (((state[reg] ^ imm) & (1 << 63))
                        and ((state[reg] ^ fark) & (1 << 63))) else 0


def _build_level4_templates() -> List[Tuple[str, List[str], Callable]]:
    """Seviye 4 şablon kalıplarını oluşturur.

    Sadece en yaygın x86-64 idiomları dahil edilir; kalıp sayısı
    sınırlı tutulur ki gerçek makine doğrulaması (as/ld subprocess)
    yavaş olmasın. Önce emülatörle filtreleme, sonra gerçek makine
    doğrulaması yapılır.
    """
    templates: List[Tuple[str, List[str], Callable]] = []
    regs_no_rsp = [r for r in REGISTERS if r != "rsp"]

    # 1. mov reg, imm1; add reg, imm2 (sabit yükle + değiştir)
    for reg in regs_no_rsp:
        for imm1 in (1, 2, 3, 5, 10):
            for imm2 in (1, 2, 3, 5, 10):
                templates.append((f"mov_imm_add_imm:{reg}:{imm1}:{imm2}",
                                  [f"mov {reg}, {imm1}", f"add {reg}, {imm2}"],
                                  lambda r=reg, i1=imm1, i2=imm2: _l4_mov_imm_add_imm(r, i1, i2)))

    # 2. xor reg, reg; add reg, imm (sıfırla + ekle)
    for reg in regs_no_rsp:
        for imm in (1, 2, 3, 5, 10):
            templates.append((f"xor_reg_add_imm:{reg}:{imm}",
                              [f"xor {reg}, {reg}", f"add {reg}, {imm}"],
                              lambda r=reg, i=imm: _l4_xor_reg_add_imm(r, i)))

    # 3. mov r1, r2; add r1, imm (kopyala + değiştir)
    for r1 in regs_no_rsp:
        for r2 in regs_no_rsp:
            if r1 == r2:
                continue
            for imm in (1, 2, 3, 5, 10):
                templates.append((f"mov_reg_add_imm:{r1}:{r2}:{imm}",
                                  [f"mov {r1}, {r2}", f"add {r1}, {imm}"],
                              lambda a=r1, b=r2, i=imm: _l4_mov_reg_add_imm(a, b, i)))

    # 4. shl reg, shift; add reg, imm (kaydır + ekle)
    for reg in regs_no_rsp:
        for shift in (1, 2, 3):
            for imm in (1, 2, 3, 5, 10):
                templates.append((f"shl_reg_add_imm:{reg}:{shift}:{imm}",
                                  [f"shl {reg}, {shift}", f"add {reg}, {imm}"],
                              lambda r=reg, s=shift, i=imm: _l4_shl_reg_add_imm(r, s, i)))

    # 5. push r1; pop r2 (yığın aktarım)
    for r1 in regs_no_rsp:
        for r2 in regs_no_rsp:
            if r1 == r2:
                continue
            templates.append((f"push_pop:{r1}:{r2}",
                              [f"push {r1}", f"pop {r2}"],
                              lambda a=r1, b=r2: _l4_push_pop(a, b)))

    # 6. cmp reg, imm; jz son (karşılaştır + atla)
    for reg in regs_no_rsp:
        for imm in (1, 2, 3, 5, 10):
            templates.append((f"cmp_reg_jz:{reg}:{imm}",
                              [f"cmp {reg}, {imm}", "jz son"],
                              lambda r=reg, i=imm: _l4_cmp_reg_jz(r, i)))

    # 7. add r1, r2; sub r1, imm (iki yazmac aritmetiği + değiştir)
    for r1 in regs_no_rsp:
        for r2 in regs_no_rsp:
            if r1 == r2:
                continue
            for imm in (1, 2, 3, 5, 10):
                templates.append((f"add_reg_sub_imm:{r1}:{r2}:{imm}",
                                  [f"add {r1}, {r2}", f"sub {r1}, {imm}"],
                              lambda a=r1, b=r2, i=imm: _l4_add_reg_sub_imm(a, b, i)))

    # 8. lea reg, [src + src*scale]; add reg, imm (LEA + değiştir)
    for reg in regs_no_rsp:
        for src in regs_no_rsp:
            if reg == src:
                continue
            for scale in (1, 2, 4, 8):
                for imm in (1, 2, 3, 5, 10):
                    templates.append((f"lea_reg_add_imm:{reg}:{src}:{scale}:{imm}",
                                      [f"lea {reg}, [{src} + {src}*{scale}]", f"add {reg}, {imm}"],
                              lambda r=reg, s=src, sc=scale, i=imm: _l4_lea_reg_add_imm(r, s, sc, i)))

    # 9. mov r1, r2; xor r1, imm (kopyala + XOR)
    for r1 in regs_no_rsp:
        for r2 in regs_no_rsp:
            if r1 == r2:
                continue
            for imm in (1, 2, 3, 5, 10):
                templates.append((f"mov_reg_xor_imm:{r1}:{r2}:{imm}",
                                  [f"mov {r1}, {r2}", f"xor {r1}, {imm}"],
                              lambda a=r1, b=r2, i=imm: _l4_mov_reg_xor_imm(a, b, i)))

    # 10. imul r1, r2; add r1, imül (çarp + ekle)
    for r1 in regs_no_rsp:
        for r2 in regs_no_rsp:
            if r1 == r2:
                continue
            for imm in (1, 2, 3, 5, 10):
                templates.append((f"imul_reg_add_imm:{r1}:{r2}:{imm}",
                                  [f"imul {r1}, {r2}", f"add {r1}, {imm}"],
                              lambda a=r1, b=r2, i=imm: _l4_imul_reg_add_imm(a, b, i)))

    # 11. xor r1, r1; add r1, r2; add r1, r3 (3-yazmac toplamı)
    for r1 in regs_no_rsp:
        for r2 in regs_no_rsp:
            for r3 in regs_no_rsp:
                if r1 == r2 or r1 == r3 or r2 == r3:
                    continue
                templates.append((f"xor_reg_add_reg_add_reg:{r1}:{r2}:{r3}",
                                  [f"xor {r1}, {r1}", f"add {r1}, {r2}", f"add {r1}, {r3}"],
                              lambda a=r1, b=r2, c=r3: _l4_xor_reg_add_reg(a, b, c)))

    return templates


# Modül yüklendiğinde şablonları oluştur
LEVEL4_TEMPLATES = _build_level4_templates()

# --------------------------------------------------------------------------- Yardımcılar


def _extract_registers(code: str) -> List[str]:
    """Assembly kod satırından kullanılan yazmaç isimlerini çıkarır."""
    return _REGISTER_RE.findall(code)


__all__ = [
    "MASK", "REGISTERS", "INPUT_POOL", "BEAM_WIDTH", "CURRICULUM_MAX_LEVEL",
    "SEVIYE_BUTCELERI", "OP", "ARG_REGISTER", "MEMORY_ADDRESS_PATTERNS",
    "BINARY_OPS", "UNARY_OPS", "IMMEDIATES", "STACK_SIZE", "MAX_MEMORY_BYTES",
    "MAX_STEPS", "BF_PAY", "_EXACT_BONUS", "_FLOW_CONTROL_CODES",
    "_extract_registers", "SENSOR_KESIF_ON_ASAMA",
    "LEVEL4_TEMPLATES",
]
