"""asm_ogren — müfredat (curriculum) tanımı."""

from __future__ import annotations

try:
    from .asm_ogren_constants import CURRICULUM_MAX_LEVEL, REGISTERS, _extract_registers
except ImportError:
    from asm_ogren_constants import CURRICULUM_MAX_LEVEL, REGISTERS, _extract_registers

from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Set, Tuple

try:
    from .asm_ogren_emulator import OPS, OP
except ImportError:
    from asm_ogren_emulator import OPS, OP


@dataclass(frozen=True)
class CurriculumLevel:
    level: int
    name: str
    registers: Tuple[str, ...]
    op_prefixes: Tuple[str, ...]
    memory: bool = False
    flags: bool = False
    jumps: bool = False
    stack: bool = False
    syscall: bool = False
    max_instructions: int = 5

    def allowed_registers(self):
        return set(self.registers)


def _curriculum():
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
            # rsp (yığın işaretçisi) programcıya açık bir veri yazmaçlığı
            # değildir; emülatör sabit 0x7FFF döndürürken gerçek makine
            # yığın işaretçisini kullanır, bu da eşleşmezliklere neden olur.
            ("rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp"),
            ("mov:rr", "mov:ri", "add:rr", "add:ri", "sub:rr", "sub:ri",
             "xor:rr", "xor:ri", "and:rr", "and:ri", "or:rr", "or:ri",
             "neg:r", "not:r", "inc:r", "dec:r", "shl:ri", "shr:ri",
             "cmp:rr", "test:rr"),
            flags=True, max_instructions=10,
        ),
        4: CurriculumLevel(
            4, "Tam x86-64 (15 veri yazmaçlı + yığın + syscall + atlamalar)",
            # rsp yığın işaretçisi olduğu için veri yazmaçları dışı bırakılır
            # (emülatör/gerçek-makine eşleşmezliği önlenir).
            tuple(r for r in REGISTERS if r != "rsp"),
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


CURRICULUM = _curriculum()


def ops_for_level(level, all_ops, curriculum):
    cfg = curriculum[level]
    prefixes = cfg.op_prefixes
    allowed = set(cfg.registers)
    result = []
    for prefix, code, fn in all_ops:
        eslesiyor = any(prefix.startswith(oek) or code.startswith(oek) for oek in prefixes)
        if not eslesiyor:
            continue
        kod_yazmaclari = set(_extract_registers(code))
        if kod_yazmaclari and not kod_yazmaclari.issubset(allowed):
            continue
        result.append((prefix, code, fn))
    return result


__all__ = ["CurriculumLevel", "CURRICULUM", "ops_for_level"]
