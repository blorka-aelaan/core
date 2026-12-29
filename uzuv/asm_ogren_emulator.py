"""asm_ogren — x86-64 emülatörü, işlem tablosu ve SparseMemory.

Bu modül ``Emulator``, ``SparseMemory``, ``build_ops``, ``OPS``,
``AILELER``, ``_CODE_TO_OP`` ve ``_family_of``'yi içerir.
"""

from __future__ import annotations

try:
    from .asm_ogren_constants import (
        BINARY_OPS, IMMEDIATES, MASK, MAX_MEMORY_BYTES, MAX_STEPS,
        OP, REGISTERS, UNARY_OPS, _extract_registers,
    )
except ImportError:
    from asm_ogren_constants import (
        BINARY_OPS, IMMEDIATES, MASK, MAX_MEMORY_BYTES, MAX_STEPS,
        OP, REGISTERS, UNARY_OPS, _extract_registers,
    )

from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple


# --------------------------------------------------------------------------- Durum mutasyonu yardımcıları


def _mov_reg(dest: str, src: str) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        if dest != "rsp":
            state[dest] = state.get(src, 0)
    return fn


def _mov_imm(dest: str, value: int) -> Callable[[Dict[str, Any]], None]:
    def fn(state: Dict[str, Any]) -> None:
        if dest != "rsp":
            state[dest] = value & MASK
    return fn


def _update_alu_flags(state, mnemonic, left, right, result):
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


def _binary_op(dest, src, mnemonic, op):
    def fn(state):
        if dest != "rsp":
            left = state.get(dest, 0) & MASK
            right = state.get(src, 0) & MASK
            result = op(left, right) & MASK
            state[dest] = result
            _update_alu_flags(state, mnemonic, left, right, result)
    return fn


def _binary_imm(dest, value, mnemonic, op):
    def fn(state):
        if dest != "rsp":
            left = state.get(dest, 0) & MASK
            right = value & MASK
            result = op(left, right) & MASK
            state[dest] = result
            _update_alu_flags(state, mnemonic, left, right, result)
    return fn


def _binary_mem_read(dest, address_reg, mnemonic, op):
    def fn(state):
        if dest != "rsp":
            left = state.get(dest, 0) & MASK
            right = state["bellek"].read_u64(state.get(address_reg, 0))
            result = op(left, right) & MASK
            state[dest] = result
            _update_alu_flags(state, mnemonic, left, right, result)
    return fn


def _lea(dest, src, scale):
    def fn(state):
        if dest != "rsp":
            state[dest] = (state.get(src, 0) * (1 + scale)) & MASK
    return fn


def _shift_imm(dest, value, left):
    def fn(state):
        if dest != "rsp":
            if left:
                state[dest] = (state.get(dest, 0) << value) & MASK
            else:
                state[dest] = state.get(dest, 0) >> value
    return fn


def _sar_imm(dest, value):
    def fn(state):
        if dest != "rsp":
            v = state.get(dest, 0) & MASK
            if v & (1 << 63):
                v -= (1 << 64)
            state[dest] = (v >> value) & MASK
    return fn


def _xchg_reg(ra, rb):
    def fn(state):
        if ra != "rsp" and rb != "rsp":
            state[ra], state[rb] = state.get(rb, 0), state.get(ra, 0)
    return fn


def _unary(dest, op):
    def fn(state):
        if dest != "rsp":
            state[dest] = op(state.get(dest, 0)) & MASK
    return fn


class SparseMemory:
    """2 GiB sanal adres sınırına sahip, yalnızca erişilen baytları saklayan bellek."""

    def __init__(self, initial=None, limit=MAX_MEMORY_BYTES):
        if not 0 < limit <= MAX_MEMORY_BYTES:
            raise ValueError(f"memory limit must be between 1 and {MAX_MEMORY_BYTES}")
        self.limit = limit
        self.data = {}
        self.touched = set()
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

    def _check(self, address, size):
        if address < 0 or address + size > self.limit:
            raise IndexError("memory access out of bounds")
        self.touched.update(range(address, address + size))

    def read_u64(self, address):
        self._check(address, 8)
        return sum(
            self.data.get(address + offset, 0) << (offset * 8)
            for offset in range(8)
        )

    def write_u64(self, address, value):
        self._check(address, 8)
        for offset, byte in enumerate((value & MASK).to_bytes(8, "little")):
            if byte:
                self.data[address + offset] = byte
            else:
                self.data.pop(address + offset, None)

    def snapshot(self):
        return {address: self.data.get(address, 0) for address in sorted(self.touched)}


def _mem_write_imm(ra, value):
    def fn(state):
        state["bellek"].write_u64(state[ra], value)
    return fn


def _mem_read_reg(ra, rb):
    def fn(state):
        if ra != "rsp":
            state[ra] = state["bellek"].read_u64(state[rb])
    return fn


def _mem_write_reg(ra, rb):
    def fn(state):
        state["bellek"].write_u64(state[ra], state[rb])
    return fn


# --------------------------------------------------------------------------- Op tablosu


def build_ops():
    """Tüm desteklenen (aile, kod, fonksiyon) op üçlüsünü döndürür."""
    ops = []

    def add(prefix, code, fn):
        ops.append((prefix, code, fn))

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

    for ra in REGISTERS:
        add("mov:[ra]-imm5", f"mov [{ra}], 5", _mem_write_imm(ra, 5))
        add("mov:[ra]-imm10", f"mov [{ra}], 10", _mem_write_imm(ra, 10))
        for rb in REGISTERS:
            add("mov:ra-[rb]", f"mov {ra}, [{rb}]", _mem_read_reg(ra, rb))
            add("mov:[ra]-rb", f"mov [{ra}], {rb}", _mem_write_reg(ra, rb))
            add("add:ra-[rb]", f"add {ra}, [{rb}]",
                _binary_mem_read(ra, rb, "add", BINARY_OPS["add"]))

    def _cmp(state, ra, rb):
        fark = (state[ra] - state[rb]) & MASK
        state["ZF"] = 1 if fark == 0 else 0
        state["CF"] = 1 if state[ra] < state[rb] else 0
        state["OF"] = 1 if (((state[ra] ^ state[rb]) & (1 << 63))
                            and ((state[ra] ^ fark) & (1 << 63))) else 0

    def _test(state, ra, rb):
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
        add("jc", f"jc {etiket}",
            lambda state, etiket=etiket: state.__setitem__(
                "pc", state["_label_pos"].get(etiket, state["pc"] + 1))
            if state["CF"] == 1 else None)
        add("jnc", f"jnc {etiket}",
            lambda state, etiket=etiket: state.__setitem__(
                "pc", state["_label_pos"].get(etiket, state["pc"] + 1))
            if state["CF"] == 0 else None)

    for ra in REGISTERS:
        add(f"push:{ra}", f"push {ra}",
            lambda state, ra=ra: (
                state["yigin"].append(state[ra]),
                state.__setitem__("rsp", (state["rsp"] - 8) & MASK)))
        add(f"pop:{ra}", f"pop {ra}",
            lambda state, ra=ra: (
                state.__setitem__(ra, state["yigin"].pop()),
                state.__setitem__("rsp", (state["rsp"] + 8) & MASK))
            if state["yigin"] else None)

    for etiket in LABELS:
        add(f"call:{etiket}", f"call {etiket}",
            lambda state, etiket=etiket: (
                state["yigin"].append(state["pc"] + 1),
                state.__setitem__("pc", state["_label_pos"].get(etiket, state["pc"] + 1))))
    add("ret", "ret",
        lambda state: state.__setitem__("pc", state["yigin"].pop())
        if state["yigin"] else None)

    def _syscall(state):
        no = state["rax"]
        if no == 60:
            state["_exit_code"] = state.get("rdi", 0)
            state["_halt"] = True
        elif no == 1:
            fd = state.get("rdi", 0)
            cnt = state.get("rdx", 0)
            if fd == 1 and cnt > 0:
                state["_wrote"] = state.get("_wrote", 0) + cnt
        elif no == 2:
            state["_unsupported_syscall"] = no
            state["rax"] = -1
        elif no == 0:
            state["rax"] = 0
        else:
            state["_unsupported_syscall"] = no

    add("syscall", "syscall", _syscall)

    return ops


OPS = build_ops()
AILELER = {}
_CODE_TO_OP = {}
for _prefix, _code, _fn in OPS:
    AILELER.setdefault(_prefix, []).append((_code, _fn))
    _CODE_TO_OP[_code] = (_prefix, _code, _fn)


def _family_of(code):
    op = _CODE_TO_OP.get(code)
    return op[0] if op else None


# --------------------------------------------------------------------------- Emülatör


class Emulator:
    """Hızlı, bellek/bayrak/yığın desteği olan x86-64 emülatörü."""

    def __init__(self, registers=REGISTERS):
        self.registers = tuple(registers)

    def label_positions(self, program):
        positions = {}
        for index, (prefix, _code, _fn) in enumerate(program):
            if prefix.startswith("label:"):
                positions[prefix[len("label:"):]] = index
        return positions

    def fresh_state(self, initial, label_positions, initial_memory=None):
        state = {r: initial.get(r, 0) & MASK for r in self.registers}
        state.update({
            "ZF": 0, "CF": 0, "OF": 0,
            "pc": 0, "_halt": False,
            "bellek": SparseMemory(initial_memory),
            "yigin": [],
            "rsp": 0x7FFF,
            "_label_pos": label_positions,
        })
        return state

    def run(self, program, initial, max_steps=MAX_STEPS,
            include_flags=False, initial_memory=None, include_memory=False):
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
                state["pc"] += 1
            steps += 1
        if steps >= max_steps:
            return None
        result = {r: state[r] & MASK for r in self.registers if r != "rsp"}
        if include_flags:
            result.update({flag: state[flag] for flag in ("ZF", "CF", "OF")})
        if include_memory:
            result["bellek"] = state["bellek"].snapshot()
        return result

    def matches(self, program, examples, registers):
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
                result.get(key) != expected[key]
                for key in expected
            ):
                return False
        return True

    def score(self, program, examples, registers):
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
                points += 0.5 * (tutan / max(1, len(expected)))
        return points

    def score_yogun(self, program, examples, registers):
        tam = 0
        imza_parts = []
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
                input_values = set(initial.values())
                for reg in registers:
                    if (
                        reg in result and reg in initial
                        and result[reg] != initial[reg]
                        and result[reg] in input_values
                    ):
                        ara += 1
        imza = "|".join(imza_parts)
        return (tam, imza, float(ara))

    def _hamming_puani(self, res, expected, initial, degisen_yazmaclar, cezalandir=True):
        yazmac_puanlari = []
        for reg in degisen_yazmaclar:
            if reg not in expected or reg not in res:
                continue
            exp_val = expected[reg] & MASK
            act_val = res[reg] & MASK
            init_val = initial.get(reg, 0) & MASK
            if cezalandir and exp_val != init_val and act_val == init_val:
                yazmac_puanlari.append(-0.25)
                continue
            bit_farki = bin(exp_val ^ act_val).count("1")
            yazmac_puanlari.append((64 - bit_farki) / 64.0)
        yazmac_puani = (
            sum(yazmac_puanlari) / len(yazmac_puanlari)
            if yazmac_puanlari else None
        )
        ek_puanlar = []
        bayraklar = [flag for flag in ("ZF", "CF", "OF") if flag in expected]
        if bayraklar and yazmac_puani is None:
            ek_puanlar.append(
                sum(res.get(flag) == expected[flag] for flag in bayraklar)
                / len(bayraklar)
            )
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


__all__ = [
    "SparseMemory", "Emulator", "build_ops", "OPS", "AILELER", "_CODE_TO_OP",
    "_family_of", "_mov_reg", "_mov_imm", "_update_alu_flags", "_binary_op",
    "_binary_imm", "_binary_mem_read", "_lea", "_shift_imm", "_sar_imm",
    "_xchg_reg", "_unary", "_mem_write_imm", "_mem_read_reg", "_mem_write_reg",
]
