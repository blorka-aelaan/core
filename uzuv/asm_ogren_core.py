"""asm_ogren — temel veri yapıları ve bağlam/özellik yardımçıları."""

from __future__ import annotations

try:
    from .asm_ogren_constants import MASK, REGISTERS, _extract_registers, MAX_MEMORY_BYTES
except ImportError:
    from asm_ogren_constants import MASK, REGISTERS, _extract_registers, MAX_MEMORY_BYTES

try:
    from .asm_ogren_emulator import _family_of
except ImportError:
    from asm_ogren_emulator import _family_of

import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple


@dataclass
class Task:
    level: int
    length: int
    program: List[Any]
    code: str
    training: List[Dict[str, Any]]
    secret: List[Dict[str, Any]]
    flow_id: Optional[str] = None


@dataclass
class SolveResult:
    solved: bool
    program: Optional[List[str]]
    attempts: int
    emulator_mismatch: int
    attempts_detail: Dict[str, int]
    successful_detail: Dict[str, int]
    timed_out: bool = False
    kaynak: str = "beam"


def _verified_family_evidence(result):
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
    return {family: (int(family in solved_families), 1) for family in observed_families}


def _iliski_turu(training):
    out = []
    for row in training:
        girdi = row.get("input", row)
        çıkış = row.get("cikti", {})
        türler = []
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


def context_key(training, level=None):
    registers = tuple(
        r for r in REGISTERS if r != "rsp"
        and all(r in row and r in row["cikti"] for row in training)
    )
    flags = tuple(
        f for f in ("ZF", "CF", "OF")
        if all(f in row["cikti"] for row in training)
    )
    features = []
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
            features.append(all(out == value for value, out in zip(source, outputs)))
            features.append(all(out == ((own + value) & MASK) for own, value, out in zip(inputs, source, outputs)))
    for flag in flags:
        values = [row["cikti"][flag] for row in training]
        features.extend((len(set(values)) == 1, any(values)))
    registers_key = ",".join(registers)
    flags_key = ",".join(flags)
    bits = "".join("1" if f else "0" for f in features)
    seviye_etiketi = f"l{level}:" if level is not None else ""
    fine = f"v2:{seviye_etiketi}r[{registers_key}]:f[{flags_key}]:{bits}"
    coarse_level = str(level) if level is not None else "unknown"
    coarse = f"v4:L{coarse_level}:{_iliski_turu(training)}"
    return fine, coarse


def _gorev_ozellik_vektoru(training, level, length):
    v = [0.0] * 48
    lv = min(max(level, 1), 4)
    v[lv - 1] = 1.0
    iliski = _iliski_turu(training)
    iliski_map = {"a": 4, "+": 5, "-": 6, "0": 7, "n": 8, "?": 9}
    for ch in iliski:
        if ch in iliski_map:
            v[iliski_map[ch]] = 1.0
    for example in training:
        for i, reg in enumerate(REGISTERS):
            if reg in example:
                v[10 + i] = 1.0
    for i, flag in enumerate(("ZF", "CF", "OF")):
        if any(flag in ex["cikti"] for ex in training):
            v[26 + i] = 1.0
    n_examples = min(len(training), 31) / 31.0
    for i in range(5):
        if n_examples > (i + 1) / 5.0:
            v[29 + i] = 1.0
    length_n = min(length, 31) / 31.0
    for i in range(5):
        if length_n > (i + 1) / 5.0:
            v[34 + i] = 1.0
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
    has_memory = any(
        "bellek" in ex.get("cikti", {}) or "bellek_girdi" in ex for ex in training
    )
    if has_memory:
        v[44] = 1.0
    return v


def _operand_form_tipi(operand):
    op = operand.strip().lower()
    if op.startswith("[") and op.endswith("]"):
        return "[MEM]"
    if op in REGISTERS or op in ("al", "bl", "cl", "dl", "sil", "dil", "bpl", "spl"):
        return "REG"
    if op.lstrip("-").isdigit() or op.startswith("0x"):
        return "IMM"
    return "LABEL"


def _extract_op_and_form(candidate):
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


def filter_and_rank_candidates(candidates, adapter, weight_table=None,
                               prefer_flag_change=False, ctx_fine="", ctx_coarse=None):
    valid_candidates = []
    rejected = []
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
    rank_index = {}
    for idx, op_name in enumerate(ranked_ops):
        if op_name not in rank_index:
            rank_index[op_name] = idx
    _w_cache = {}
    if weight_table is not None:
        if hasattr(weight_table, "weights"):
            fams = list({c[0] for c in valid_candidates if isinstance(c, (tuple, list)) and c})
            if fams:
                _w_cache = weight_table.weights(ctx_fine, fams, ctx_coarse)
        elif isinstance(weight_table, dict):
            _w_cache = {str(k): float(v) for k, v in weight_table.items() if isinstance(v, (int, float))}

    def _weight_score(cand):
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


def _prefix_to_nn_category(prefix):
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


def _gecmis_kaydi_gecerli(kayit):
    if not isinstance(kayit, dict) or not isinstance(kayit.get("cozuldu"), bool):
        return False
    for alan, minimum in (("seviye", 1), ("uzunluk", 1), ("deneme", 0)):
        deger = kayit.get(alan)
        if isinstance(deger, bool) or not isinstance(deger, int) or deger < minimum:
            return False
    return True


def _normalize_memory_mapping(value, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be a memory mapping")
    normalized = {}
    for raw_address, byte in value.items():
        if isinstance(raw_address, str) and raw_address.isascii() and raw_address.isdecimal():
            address = int(raw_address)
        elif isinstance(raw_address, int) and not isinstance(raw_address, bool):
            address = raw_address
        else:
            raise ValueError(f"{field} addresses must be decimal integers")
        if address in normalized:
            raise ValueError(f"{field} contains duplicate address {address}")
        if not 0 <= address < MAX_MEMORY_BYTES:
            raise ValueError(f"{field} address {address} is outside the memory bounds")
        if isinstance(byte, bool) or not isinstance(byte, int) or not 0 <= byte <= 255:
            raise ValueError(f"{field} values must be bytes from 0 to 255")
        normalized[address] = byte
    return normalized


__all__ = [
    "Task", "SolveResult", "_verified_family_evidence",
    "_iliski_turu", "context_key", "_gorev_ozellik_vektoru",
    "_operand_form_tipi", "_extract_op_and_form", "filter_and_rank_candidates",
    "_prefix_to_nn_category", "_gecmis_kaydi_gecerli",
    "_normalize_memory_mapping",
]
