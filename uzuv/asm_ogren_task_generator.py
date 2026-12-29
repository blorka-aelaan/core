"""asm_ogren — görev üretici (TaskGenerator)."""

from __future__ import annotations

import logging
import re
import time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

try:
    from .asm_ogren_constants import INPUT_POOL, MAX_MEMORY_BYTES, MASK, OP, REGISTERS
except ImportError:
    from asm_ogren_constants import INPUT_POOL, MAX_MEMORY_BYTES, MASK, OP, REGISTERS

try:
    from .asm_ogren_beam_search import SymbolicFlowPruner, build_flow_tasks
except ImportError:
    from asm_ogren_beam_search import SymbolicFlowPruner, build_flow_tasks

try:
    from .asm_ogren_core import Task, _family_of
except ImportError:
    from asm_ogren_core import Task, _family_of

try:
    from .asm_ogren_curriculum import CurriculumLevel, ops_for_level
except ImportError:
    from asm_ogren_curriculum import CurriculumLevel, ops_for_level

try:
    from .asm_ogren_emulator import (
        BINARY_OPS, Emulator, _binary_imm, _mov_imm, _shift_imm, _sar_imm,
    )
except ImportError:
    from asm_ogren_emulator import (
        BINARY_OPS, Emulator, _binary_imm, _mov_imm, _shift_imm, _sar_imm,
    )

logger = logging.getLogger("asm_ogren")


class TaskGenerator:
    def __init__(self, emulator, ops, curriculum, adapter=None):
        self.emulator = emulator
        self.ops = ops
        self.curriculum = curriculum
        self.adapter = adapter
        self._flow_task_specs = []
        if adapter is not None:
            try:
                self._flow_task_specs = build_flow_tasks(adapter.get_flows())
            except Exception:
                self._flow_task_specs = []
        self._flow_idx = None

    def _selected_ops(self, level):
        return ops_for_level(level, self.ops, self.curriculum)

    def _reducible(self, examples, length, registers, selected_ops=None, deadline=None):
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
    def _normalize_flow_line(line):
        s = line.strip().lower()
        if s.endswith(":"):
            return "dongu:" if s == "l0:" else s
        s = re.sub(r"l0", "dongu", s)
        if " " in s:
            op, args = s.split(None, 1)
            parts = [a.strip() for a in args.split(",")]
            return f"{op} {', '.join(parts)}"
        return s

    @staticmethod
    def _resolve_dynamic_op(norm_line, registers):
        m = re.match(
            r"^(mov|add|sub|imul|and|or|xor|shl|shr|sar|cmp|test)\s+([a-z0-9]+),\s*(-?\d+)$",
            norm_line,
        )
        if not m:
            return None
        mnemonic, dest, val_str = m.group(1), m.group(2), m.group(3)
        if dest not in registers or dest == "rsp":
            return None
        val = int(val_str) & MASK
        if mnemonic == "mov":
            return ("mov:ri", norm_line, _mov_imm(dest, val))
        if mnemonic in BINARY_OPS:
            return (f"{mnemonic}:ri", norm_line, _binary_imm(dest, val, mnemonic, BINARY_OPS[mnemonic]))
        if mnemonic in ("shl", "shr"):
            return (f"{mnemonic}:ri", norm_line, _shift_imm(dest, val & 63, mnemonic == "shl"))
        if mnemonic == "sar":
            return ("sar:ri", norm_line, _sar_imm(dest, val & 63))

        def _cmp_imm(state, d=dest, v=val):
            fark = (state[d] - v) & MASK
            state["ZF"] = 1 if fark == 0 else 0
            state["CF"] = 1 if state[d] < v else 0
            state["OF"] = 1 if (((state[d] ^ v) & (1 << 63)) and ((state[d] ^ fark) & (1 << 63))) else 0
        if mnemonic == "cmp":
            return ("cmp:ri", norm_line, _cmp_imm)

        def _test_imm(state, d=dest, v=val):
            state["ZF"] = 1 if (state[d] & v) == 0 else 0
            state["CF"] = 0
            state["OF"] = 0
        if mnemonic == "test":
            return ("test:ri", norm_line, _test_imm)
        return None

    def _flow_task_to_task(self, spec, selected_ops, registers, level=None):
        code_list = spec.get("reference_seq", [])
        if not code_list:
            return None
        op_by_code = {}
        for prefix, k, f in selected_ops:
            op_by_code.setdefault(k, (prefix, k, f))
        ordered_program = []
        norm_codes = []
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
        examples = []
        for attempt in range(6):
            given = {r: int(init_state.get(r, 0)) & MASK for r in registers}
            if attempt > 0:
                for r in registers:
                    if r not in init_state and r != "rsp":
                        given[r] = (attempt * 17 + len(r)) & MASK
            result = self.emulator.run(
                ordered_program, given,
                include_flags=True, initial_memory=init_mem, include_memory=bool(init_mem),
            )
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
            length=len(ordered_program), program=ordered_program,
            code="\n".join(norm_codes),
            training=examples[:3], secret=examples[3:],
            flow_id=str(spec.get("flow_id") or "") or None,
        )

    def generate(self, asm, rng, level, length, max_attempts=100, deadline=None):
        import random
        cfg = self.curriculum[level]
        registers = cfg.registers
        selected_ops = self._selected_ops(level)
        if not selected_ops:
            return None
        max_instructions = cfg.max_instructions
        n = min(length, max_instructions)
        if n < 1:
            n = 1

        if level >= 2 and self._flow_task_specs and rng.random() < 0.60:
            if self._flow_idx is None:  # her süreç aynı akıştan başlamasın
                self._flow_idx = rng.randrange(len(self._flow_task_specs))
            spec = self._flow_task_specs[self._flow_idx % len(self._flow_task_specs)]
            self._flow_idx += 1
            flow_task = self._flow_task_to_task(spec, selected_ops, registers, level=level)
            if flow_task is not None:
                return flow_task

        for _ in range(max_attempts):
            if deadline is not None and time.monotonic() >= deadline:
                return None
            secret = [rng.choice(selected_ops)[1] for _ in range(n)]
            code = "\n".join(secret)
            code_to_fn = {}
            for prefix, k, f in selected_ops:
                if k not in code_to_fn:
                    code_to_fn[k] = (prefix, k, f)
            ordered_program = [code_to_fn[k] for k in secret]

            memory_registers = set()
            for code_line in secret:
                for reg in re.findall(
                    r"\[\s*(rax|rbx|rcx|rdx|rsi|rdi|rbp|rsp|r(?:[89]|1[0-5]))\s*\]",
                    code_line, re.I,
                ):
                    memory_registers.add(reg.lower())
            memory_addresses = (
                0, 248, 256, 4096, 1 << 20,
                1 << 28, MAX_MEMORY_BYTES // 4,
                (MAX_MEMORY_BYTES * 3) // 4, MAX_MEMORY_BYTES - 8,
            )
            inputs = []
            seen_inputs = set()
            while len(inputs) < 10:
                if deadline is not None and time.monotonic() >= deadline:
                    return None
                given = {ad: rng.choice(INPUT_POOL) for ad in registers}
                for addr_idx, addr_reg in enumerate(sorted(memory_registers)):
                    if addr_reg in given:
                        addr_idx_calc = (len(inputs) * max(1, len(memory_registers)) + addr_idx) % len(memory_addresses)
                        given[addr_reg] = memory_addresses[addr_idx_calc]
                key = tuple(given[r] & MASK for r in registers)
                if key not in seen_inputs:
                    inputs.append(given)
                    seen_inputs.add(key)
            last_flag_writer = None
            last_flag_index = -1
            for index, (prefix, _instruction, _fn) in enumerate(ordered_program):
                if prefix.startswith(("add:", "sub:", "imul:", "and:", "or:", "xor:",
                                       "inc:", "dec:", "neg:", "shl:", "shr:", "cmp:", "test:")):
                    last_flag_writer = prefix.split(":", 1)[0]
                    last_flag_index = index
            observe_flags = (
                last_flag_writer in ("cmp", "test")
                and not any(prefix == "syscall" for prefix, _, _ in ordered_program[last_flag_index + 1:])
            )
            examples = []
            emulator_ok = True
            for input_index, given in enumerate(inputs):
                if deadline is not None and time.monotonic() >= deadline:
                    return None
                output = self.emulator.run(
                    ordered_program, given,
                    include_flags=observe_flags, include_memory=bool(memory_registers),
                )
                if output is None:
                    emulator_ok = False
                    break
                initial_memory = None
                if memory_registers:
                    initial_memory = {
                        addr: (addr * 37 + input_index * 53 + 11) & 255
                        for addr in output["bellek"]
                    }
                    output = self.emulator.run(
                        ordered_program, given,
                        include_flags=observe_flags,
                        initial_memory=initial_memory, include_memory=True,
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
                ) for o in examples
            }
            if len(outputs) <= 1:
                continue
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
                continue
            if self._reducible(examples, n, registers, selected_ops, deadline):
                continue
            if deadline is not None and time.monotonic() >= deadline:
                return None
            return Task(
                level=level, length=n, program=ordered_program, code=code,
                training=examples[:6], secret=examples[6:],
            )
        return None


__all__ = ["TaskGenerator"]
