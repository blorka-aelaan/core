"""asm_ogren — Beam search çözücü (konfigürabilir strateji + metrikler)."""

from __future__ import annotations

import itertools
import logging
import random
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

try:
    from .asm_ogren_constants import (
        BEAM_WIDTH, BF_PAY, _EXACT_BONUS, _FLOW_CONTROL_CODES, MASK,
        MAX_MEMORY_BYTES, MAX_STEPS, OP, REGISTERS, _extract_registers,
        LEVEL4_TEMPLATES,
    )
except ImportError:
    from asm_ogren_constants import (
        BEAM_WIDTH, BF_PAY, _EXACT_BONUS, _FLOW_CONTROL_CODES, MASK,
        MAX_MEMORY_BYTES, MAX_STEPS, OP, REGISTERS, _extract_registers,
        LEVEL4_TEMPLATES,
    )

try:
    from .asm_ogren_core import (
        SolveResult, Task, _family_of, _gorev_ozellik_vektoru,
        _prefix_to_nn_category, _verified_family_evidence, context_key,
        filter_and_rank_candidates,
    )
except ImportError:
    from asm_ogren_core import (
        SolveResult, Task, _family_of, _gorev_ozellik_vektoru,
        _prefix_to_nn_category, _verified_family_evidence, context_key,
        filter_and_rank_candidates,
    )

try:
    from .asm_ogren_curriculum import CurriculumLevel, ops_for_level
except ImportError:
    from asm_ogren_curriculum import CurriculumLevel, ops_for_level

try:
    from .asm_ogren_emulator import (
        AILELER, Emulator, OPS, SparseMemory, build_ops,
        _mov_imm, _binary_imm, _shift_imm, _unary, _binary_op, _mov_reg,
        UNARY_OPS, BINARY_OPS,
    )
except ImportError:
    from asm_ogren_emulator import (
        AILELER, Emulator, OPS, SparseMemory, build_ops,
        _mov_imm, _binary_imm, _shift_imm, _unary, _binary_op, _mov_reg,
        UNARY_OPS, BINARY_OPS,
    )

try:
    from .asm_ogren_learning_state import LearningState
except ImportError:
    from asm_ogren_learning_state import LearningState

try:
    from .asm_ogren_nn import ASMOgretimModel, NNWeightBlender
except ImportError:
    from asm_ogren_nn import ASMOgretimModel, NNWeightBlender

logger = logging.getLogger("asm_ogren")


# ============================================================================
# Beam search strateji arayüzü
# ============================================================================

class BeamSearchStrategy:
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        raise NotImplementedError
    def on_attempt(self, family): pass
    def on_success(self, family): pass


class FamilyScatteringStrategy(BeamSearchStrategy):
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        families = {}
        for op in ordered:
            families.setdefault(op[0], []).append(op)
        result = []
        for prefix in sorted(families.keys(), key=lambda p: -_w(weights, p)):
            ops = families[prefix]
            scored = sorted(ops, key=lambda o: -_w(weights, o[0]))
            keep_top = min(4, len(scored))
            result.extend(scored[:keep_top])
            rest = scored[keep_top:]
            rng.shuffle(rest)
            result.extend(rest)
        return result


class TargetRegisterBiasStrategy(BeamSearchStrategy):
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        if not degisen_yazmaclar:
            return list(ordered)
        def _key(op):
            p = op[1].split()
            if len(p) >= 2:
                h = p[1].rstrip(",")
                if h in degisen_yazmaclar: return 0
                if h.startswith("["): return 1
            return 2
        return sorted(ordered, key=_key)


class RandomExplorationStrategy(BeamSearchStrategy):
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        result = list(ordered)
        if rng.random() < 0.15 and result:
            result.append(rng.choice(result))
        return list(dict.fromkeys(result))


class ModelSuggestionStrategy(BeamSearchStrategy):
    def __init__(self, ogretim_modeli=None):
        self.ogretim_modeli = ogretim_modeli
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        if self.ogretim_modeli is None:
            return list(ordered)
        egitim = task.training if task else []
        ozellik = _gorev_ozellik_vektoru(egitim, level, 0)
        tavsiyeler = self.ogretim_modeli.tahmin_et(ozellik, top_k=3)
        sira = {aile: i for i, (aile, _s) in enumerate(tavsiyeler)}
        # Kararlı sıralama: önerilen aileler başa, geri kalanın sırası korunur.
        return sorted(ordered, key=lambda op: sira.get(op[0], len(sira)))


class AdapterFilterStrategy(BeamSearchStrategy):
    def __init__(self, adapter=None, prefer_flag_change=False):
        self.adapter = adapter
        self.prefer_flag_change = prefer_flag_change
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        if self.adapter is None:
            return list(ordered)
        ordered_candidates, _ = filter_and_rank_candidates(
            ordered, self.adapter, weights,
            prefer_flag_change=self.prefer_flag_change,
            ctx_fine=ctx_fine, ctx_coarse=ctx_coarse,
        )
        return ordered_candidates


class Level4LabelRestrictionStrategy(BeamSearchStrategy):
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        if level != 4:
            return list(ordered)
        return [op for op in ordered if not op[1].endswith(":") or op[1] == "dongu:"]


class Level3ScratchRegisterStrategy(BeamSearchStrategy):
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        if level != 3:
            return list(ordered)
        egitim_kullanilan = set()
        for ex in (task.training if task else []):
            for r in registers:
                if r in ex:
                    egitim_kullanilan.add(r)
        yararli = egitim_kullanilan | degisen_yazmaclar
        def _hedef(op):
            p = op[1].split()
            if len(p) >= 2:
                h = p[1].rstrip(",")
                if h in REGISTERS:
                    return h
            return None
        scratch, filtered = [], []
        for op in ordered:
            h = _hedef(op)
            if h is None or h in yararli:
                filtered.append(op)
            elif len(scratch) < 1:
                scratch.append(op)
        return filtered + scratch


class CompositeStrategy(BeamSearchStrategy):
    def __init__(self, strategies):
        self.strategies = list(strategies)
    def order_ops(self, ordered, weights, ctx_fine, ctx_coarse, level,
                  degisen_yazmaclar, registers, bellek_gerekli,
                  bayrak_var, atlama_var, yigin_var, rng, task=None):
        result = list(ordered)
        for s in self.strategies:
            result = s.order_ops(result, weights, ctx_fine, ctx_coarse, level,
                                degisen_yazmaclar, registers, bellek_gerekli,
                                bayrak_var, atlama_var, yigin_var, rng, task)
        return result


def _w(weights, aile):
    if hasattr(weights, "weights"):
        return float(weights.weights("", [aile]).get(aile, 1.0))
    return float(weights.get(aile, 1.0))


# ============================================================================
# Metrikler
# ============================================================================

@dataclass
class BeamSearchMetrics:
    attempts: Dict[str, int] = field(default_factory=dict)
    successes: Dict[str, int] = field(default_factory=dict)
    strategy_attempts: Dict[str, int] = field(default_factory=dict)
    strategy_successes: Dict[str, int] = field(default_factory=dict)

    def record_attempt(self, family, strategy=None):
        self.attempts[family] = self.attempts.get(family, 0) + 1
        if strategy:
            self.strategy_attempts[strategy] = self.strategy_attempts.get(strategy, 0) + 1

    def record_success(self, family, strategy=None):
        self.successes[family] = self.successes.get(family, 0) + 1
        if strategy:
            self.strategy_successes[strategy] = self.strategy_successes.get(strategy, 0) + 1

    def get_success_rate(self, family):
        a = self.attempts.get(family, 0)
        return self.successes.get(family, 0) / a if a else 0.0

    def get_report(self):
        return {
            "family_attempts": dict(self.attempts),
            "family_successes": dict(self.successes),
            "family_success_rates": {f: self.get_success_rate(f) for f in self.attempts},
            "strategy_attempts": dict(self.strategy_attempts),
            "strategy_successes": dict(self.strategy_successes),
        }


# ============================================================================
# Yardımcı işlevler
# ============================================================================

def _dedup_uygun(code):
    if isinstance(code, (list, tuple)):
        return all(_dedup_uygun(c) for c in code)
    c = code.lower()
    if c.endswith(":"):
        return False
    return not any(fc in c for fc in _FLOW_CONTROL_CODES)


def score_yogun(emulator, program, egitim, registers, memory_registers):
    if not egitim:
        return 0.0
    seen = set()
    for ex in egitim:
        initial = {r: ex.get(r, 0) for r in registers}
        im = ex.get("bellek_girdi")
        result = emulator.run(program, initial, include_flags=False,
                              include_memory=bool(memory_registers),
                              initial_memory=im)
        if result is None:
            return 0.0
        rs = tuple(result[r] for r in registers if r != "rsp")
        ms = tuple(sorted(result.get("bellek", {}).items())) if memory_registers else ()
        seen.add((rs, ms))
    return len(seen) / max(1, len(egitim))


def _cached_program_mutations(programs, training, registers, max_per_program=64):
    imm_cands = []
    seen = set()
    def add_imm(v):
        if v not in seen:
            seen.add(v)
            imm_cands.append(v)
    for ex in training:
        outs = ex.get("cikti", {})
        for reg in registers:
            if reg not in outs:
                continue
            out = int(outs[reg]) & MASK
            init = int(ex.get(reg, 0)) & MASK
            diff = (out - init) & MASK
            for v in (diff, out, init):
                add_imm(v if v < (1 << 63) else v - (MASK + 1))
    for v in (0, 1, 2, 3, 5, 7, 10, -3, 100, 255):
        add_imm(v)
    imm_cands = imm_cands[:16]
    mutations = []
    seen_mut = set()
    for codes in programs:
        if max_per_program <= 0:
            break
        imm_pos = []
        for idx, code in enumerate(codes):
            parts = code.split()
            if len(parts) < 3:
                continue
            imm = parts[-1].rstrip(",")
            if imm.lstrip("-").isdigit() or imm.lower().startswith("0x"):
                imm_pos.append((idx, code, imm))
        if not imm_pos:
            continue
        per_prog = 0
        for idx, code, old_imm in imm_pos:
            for v in imm_cands:
                if str(v) == old_imm:
                    continue
                parts = code.split()
                parts[-1] = str(v)
                mut = list(codes)
                mut[idx] = " ".join(parts)
                k = tuple(mut)
                if k in seen_mut:
                    continue
                seen_mut.add(k)
                mutations.append(mut)
                per_prog += 1
                if per_prog >= max_per_program:
                    break
            if per_prog >= max_per_program:
                break
        if len(imm_pos) > 1 and per_prog < max_per_program:
            for vals in itertools.product(imm_cands, repeat=len(imm_pos)):
                mut = list(codes)
                for (idx, code, _old), v in zip(imm_pos, vals):
                    parts = code.split()
                    parts[-1] = str(v)
                    mut[idx] = " ".join(parts)
                k = tuple(mut)
                if k in seen_mut:
                    continue
                seen_mut.add(k)
                mutations.append(mut)
                per_prog += 1
                if per_prog >= max_per_program:
                    break
    return mutations


def _limit_diverse_beam(candidates, limit):
    if limit <= 0 or not candidates:
        return []
    ranked = sorted(candidates, key=lambda item: -item[1])
    if len(ranked) <= limit:
        return ranked

    def signature(program):
        res = []
        for prefix, code, _fn in program:
            parts = code.split(maxsplit=1)
            operands = [o.strip() for o in parts[1].split(",")] if len(parts) > 1 else []
            t = operands[0] if operands else ""
            s = operands[1] if len(operands) > 1 else ""
            if s and s not in REGISTERS and not s.startswith("["):
                if s.lstrip("-").isdigit() or s.lower().startswith("0x"):
                    s = "imm"
            res.append((prefix, t, s))
        return tuple(res)

    selected = []
    selected_ids = set()
    seen_sigs = set()
    if all(len(p) > 1 for p, _ in ranked):
        bfo = {}
        for cand in ranked:
            bfo.setdefault(cand[0][0][1], cand)
        for cand in sorted(bfo.values(), key=lambda i: -i[1]):
            selected.append(cand)
            selected_ids.add(id(cand))
            seen_sigs.add(signature(cand[0]))
            if len(selected) == limit:
                return selected
    for cand in ranked:
        k = signature(cand[0])
        if k in seen_sigs:
            continue
        seen_sigs.add(k)
        selected.append(cand)
        selected_ids.add(id(cand))
        if len(selected) == limit:
            return selected
    for cand in ranked:
        if id(cand) not in selected_ids:
            selected.append(cand)
            if len(selected) == limit:
                break
    return selected


def _select_beam_ops(ops, scores, target_registers, registers,
                     memory_required, flags_required):
    if not target_registers:
        return list(ops)
    scratch = set(registers) - target_registers - {"rsp"}
    buckets = {}
    selected_codes = set()
    limits = {}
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
        elif target in scratch:
            key = (target, op[0])
            limits[key] = 2
        else:
            continue
        buckets.setdefault(key, []).append(op)
    for key, cands in buckets.items():
        ranked = sorted(cands, key=lambda op: -scores.get(op[1], 0.0))
        selected_codes.update(op[1] for op in ranked[:limits[key]])
    return [op for op in ops if op[1] in selected_codes]


# ============================================================================
# SymbolicFlowPruner ve build_flow_tasks
# ============================================================================

class SymbolicFlowPruner:
    def __init__(self, flows):
        self.flows = flows
        self._flow_ops_by_id = {}
        self._all_flow_ops = set()
        for flow in flows:
            fid = str(flow.get("id") or flow.get("name") or flow.get("flow_id") or "")
            ops = self._extract_flow_ops(flow)
            if fid:
                self._flow_ops_by_id[fid] = ops
            self._all_flow_ops.update(ops)

    @staticmethod
    def _normalize_op(op):
        t = str(op).strip()
        if not t:
            return ""
        return t.split(maxsplit=1)[0].upper().split(":", 1)[0]

    @classmethod
    def _extract_flow_ops(cls, flow):
        found = set()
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

    def flow_ops(self, flow_id):
        if not flow_id:
            return set()
        return self._flow_ops_by_id.get(flow_id, set())

    def should_prune(self, path_ops, level=1, mode="normal",
                     target_flow_id=None, current_flags=None,
                     expected_flags=None, is_complete=False):
        if level < 2 and mode.lower() != "tam":
            return False, None
        upper_ops = [self._normalize_op(op) for op in path_ops if op]
        upper_ops = [o for o in upper_ops if o]
        if not upper_ops:
            return False, None
        if is_complete and current_flags and expected_flags:
            for flag, exp_val in expected_flags.items():
                if exp_val is not None and flag in current_flags:
                    if current_flags[flag] != exp_val and len(upper_ops) >= 3:
                        return True, f"flag_conflict:{flag}"
        return False, None


def build_flow_tasks(flows, max_tasks=None):
    tasks = []
    for idx, flow in enumerate(flows):
        fid = str(flow.get("id") or flow.get("name") or f"FLOW_{idx}")
        init = flow.get("init") or flow.get("in") or {}
        end = flow.get("end") or flow.get("out") or {}
        seq = flow.get("seq") or flow.get("steps") or []
        tasks.append({
            "task_id": f"sym_{fid}_{idx}",
            "source": "03_x64_flows_symbolic.jsonl",
            "flow_id": fid,
            "level": int(flow.get("level", 2)),
            "init": dict(init) if isinstance(init, dict) else init,
            "target": dict(end) if isinstance(end, dict) else end,
            "reference_seq": list(seq) if isinstance(seq, list) else [],
        })
        if max_tasks is not None and len(tasks) >= max_tasks:
            break
    return tasks


# ============================================================================
# BeamSearchSolver
# ============================================================================

class BeamSearchSolver:
    def __init__(self, emulator, ops, curriculum, ogretim_modeli=None,
                 adapter=None, pruner=None, strategies=None, metrics=None):
        self._deneme_sayaci = {}
        self.emulator = emulator
        self.ops = ops
        self.curriculum = curriculum
        self.ogretim_modeli = ogretim_modeli
        self.adapter = adapter
        self.pruner = pruner
        self.strategies = list(strategies) if strategies else self._default_strategies()
        self.metrics = metrics or BeamSearchMetrics()
        self._bfs_exhausted = False

    def _default_strategies(self):
        return [
            FamilyScatteringStrategy(),
            TargetRegisterBiasStrategy(),
            RandomExplorationStrategy(),
            ModelSuggestionStrategy(self.ogretim_modeli),
            AdapterFilterStrategy(self.adapter),
            Level4LabelRestrictionStrategy(),
            Level3ScratchRegisterStrategy(),
        ]

    def _selected_ops(self, level):
        return ops_for_level(level, self.ops, self.curriculum)

    def _limiti_sec(self, kutu):
        if len(kutu) <= 50:
            return kutu
        eder = sorted(kutu, key=lambda x: -self._deneme_sayaci.get(x, 0))
        return set(eder[:40])

    def _kayitla_basarisizlik(self, state, ctx, kodu, deneme, failure_type="bilinmiyor"):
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
        v = self._deneme_sayaci.get(kodu, 0) + 1
        self._deneme_sayaci[kodu] = v
        # Failure type takibi
        ft_kutu = state.failure_types.setdefault(ctx, {})
        ft_kutu[failure_type] = ft_kutu.get(failure_type, 0) + 1
        if v >= 3:
            logger.warning(f"[NM] tekrarlayan başarısızlık (ctx={ctx[:12]}): {kodu[:4]}... deneme={v} tür={failure_type}")

    def _determine_failure_type(self, sonuc):
        """asm_dogrula sonucundan failure type'ı çıkarır."""
        if not sonuc.get("tamam"):
            asama = sonuc.get("asama", "")
            hata = sonuc.get("hata", "") or ""
            if asama == "derleme":
                return "derleme"
            if asama == "calisma":
                if "SIGSEGV" in hata or "SIGBUS" in hata:
                    return "sinyal"
                if "SIGXCPU" in hata or "zaman aşımı" in hata.lower():
                    return "zaman_asimi"
                if "sandbox_kill" in hata:
                    return "sinyal"
                return "calisma_hatasi"
            return "bilinmiyor"
        return "cikis_hatasi"  # tamam=True ama karşılaştırma başarısız

    def _verify_real_all(self, asm, code, examples, registers, cache,
                         deadline=None, record_evidence=True):
        try:
            from .asm_dogrula import karsilastir
        except ImportError:
            from asm_dogrula import karsilastir
        for example in examples:
            initial = {r: example.get(r, 0) for r in registers}
            if deadline is not None and time.monotonic() >= deadline:
                return False, "zaman_asimi"
            expected = example["cikti"]
            initial_memory = example.get("bellek_girdi")
            mem_out = expected.get("bellek")
            mem_addrs = mem_out.keys() if isinstance(mem_out, dict) else None
            key = (
                code,
                tuple(sorted(initial.items())),
                tuple(sorted(initial_memory.items())) if isinstance(initial_memory, dict)
                else tuple(initial_memory) if initial_memory is not None else None,
                tuple(sorted(mem_addrs)) if mem_addrs is not None else None,
            )
            if key in cache:
                if not cache[key]:
                    return False, "bilinmiyor"
                continue
            if record_evidence:
                sonuc = asm.tahmin_dene(code, expected, initial, initial_memory)
                ok = sonuc.get("dogru", False)
                failure_type = None if ok else self._determine_failure_type(sonuc.get("sonuc", {}))
            else:
                sonuc = asm._calistir(code, initial, initial_memory, mem_addrs)
                ok = sonuc["tamam"] and not karsilastir(expected, sonuc)
                failure_type = None if ok else self._determine_failure_type(sonuc)
            cache[key] = ok
            if not ok:
                return False, failure_type or "bilinmiyor"
        return True, None

    def _verify_independent(self, asm, codes, registers, known_examples,
                            cache, deadline, record_evidence, level):
        code = "\n".join(codes)
        mem_regs = set(r.lower() for r in re.findall(
            r"\[\s*(rax|rbx|rcx|rdx|rsi|rdi|rbp|rsp|r(?:[89]|1[0-5]))\s*\]",
            code, re.I,
        ))
        op_by_code = {op[1]: op for op in self._selected_ops(level)}
        program = [op_by_code.get(line) for line in codes]
        if any(op is None for op in program):
            return False
        resolved = [op for op in program if op is not None]
        fw = {"add", "sub", "imul", "and", "or", "xor", "inc", "dec", "neg",
              "shl", "shr", "cmp", "test"}
        lfi = max((i for i, op in enumerate(resolved)
                   if op[0].split(":", 1)[0] in fw), default=-1)
        lfw = resolved[lfi][0] if lfi >= 0 else None
        safter = any(op[0] == "syscall" for op in resolved[lfi + 1:])
        oflags = lfw in ("cmp:rr", "test:rr") and not safter
        bases = (0x5555555555555555, 0xAAAAAAAAAAAAAAAA, 0x8000000000000003,
                 0x7FFFFFFFFFFFFFFD, 0x0123456789ABCDEF)
        moffs = (0, 248, 256, 4096, 1 << 20, 1 << 28,
                 MAX_MEMORY_BYTES // 4, (MAX_MEMORY_BYTES * 3) // 4,
                 MAX_MEMORY_BYTES - 8)
        seen = {tuple(ex.get(r, 0) for r in registers) for ex in known_examples}
        probes = []
        pcnt = max(len(bases), len(moffs)) if mem_regs else len(bases)
        for pi in range(pcnt):
            if deadline is not None and time.monotonic() >= deadline:
                return False
            base = bases[pi % len(bases)]
            initial = {r: (base + i * 0x101010101010101) & MASK
                       for i, r in enumerate(registers)}
            for i, r in enumerate(sorted(mem_regs)):
                if r in initial:
                    oi = (pi + i) % len(moffs)
                    initial[r] = moffs[oi]
            ik = tuple(initial[r] for r in registers)
            if ik in seen:
                continue
            seen.add(ik)
            expected = self.emulator.run(resolved, initial, include_flags=oflags,
                                         include_memory=bool(mem_regs))
            if expected is None:
                return False
            imem = None
            if mem_regs:
                imem = {a: (a * 29 + pi * 71 + 19) & 255 for a in expected["bellek"]}
                expected = self.emulator.run(resolved, initial, include_flags=oflags,
                                             initial_memory=imem, include_memory=True)
                if expected is None:
                    return False
            ex = {**initial, "cikti": expected}
            if imem is not None:
                ex["bellek_girdi"] = imem
            probes.append(ex)
        return bool(probes) and self._verify_real_all(
            asm, code, probes, registers, cache, deadline, record_evidence
        )

    def solve_bfs(self, asm, task, level, deadline=None, record_to_brain=True):
        import os
        self._bfs_exhausted = False
        try:
            from .asm_ogren import BFS_ON_ASAMA, BFS_MAKS_SEVIYE as _BFS_MAX_SEVIYE, BFS_DERINLIK as _BFS_DERINLIK, BFS_SURE as _BFS_SURE
        except ImportError:
            from asm_ogren import BFS_ON_ASAMA, BFS_MAKS_SEVIYE as _BFS_MAX_SEVIYE, BFS_DERINLIK as _BFS_DERINLIK, BFS_SURE as _BFS_SURE
        BFS_MAX = _BFS_MAX_SEVIYE
        BFS_DEP = _BFS_DERINLIK
        BFS_T = _BFS_SURE
        if not BFS_ON_ASAMA or level > BFS_MAX:
            return None
        cg = None
        try:
            from .asm_ogren import _BFS_COZ as _bfs_coz
            cg = _bfs_coz
        except ImportError:
            from asm_ogren import _BFS_COZ as _bfs_coz
            cg = _bfs_coz
        if cg is None:
            cg = _bfs_yukle()
        if cg is None:
            return None
        egitim, sakli = task.training, task.secret
        regs = self.curriculum[level].registers
        kalan = BFS_T
        if deadline is not None:
            kalan = min(kalan, deadline - time.monotonic())
        if kalan < 0.5:
            return None

        def kabul(p):
            try:
                return self.emulator.matches(p, sakli, regs)
            except KeyError:
                return False

        r = cg(task, maks_derinlik=BFS_DEP, zaman_siniri=kalan, kabul=kabul)
        prog = r.get("program")
        if not prog:
            self._bfs_exhausted = bool(not r.get("zaman_asimi", False))
            return None
        codes = [k for _, k, _ in prog]
        code = "\n".join(codes)
        cache = {}
        ok1, _ = self._verify_real_all(asm, code, egitim, regs, cache, deadline, record_evidence=record_to_brain)
        ok2, _ = self._verify_real_all(asm, code, sakli, regs, cache, deadline, record_evidence=record_to_brain)
        ok3 = (not task.program
               or self._verify_independent(asm, codes, regs, egitim + sakli,
                                           cache, deadline, record_to_brain, level))
        if not (ok1 and ok2 and ok3):
            self._bfs_exhausted = False
            return None
        deg = int(r.get("degerlendirme", 0))
        if record_to_brain:
            cf, _ = context_key(egitim, level)
            asm.program_kaydet(code, cf, deneme=deg)
        aileler = {p: 1 for p, _, _ in prog}
        return SolveResult(True, list(codes), deg, 0, dict(aileler), dict(aileler), kaynak="bfs")

    def solve_esdeger(self, asm, task, level, deadline=None, record_to_brain=True):
        import os
        try:
            from .asm_ogren import (ESDEGER_ON_ASAMA, ESDEGER_MAKS_SEVIYE as _ES_MAX,
                                    BFS_DERINLIK as _BFS_DERINLIK, BFS_SURE as _BFS_SURE)
        except ImportError:
            from asm_ogren import (ESDEGER_ON_ASAMA, ESDEGER_MAKS_SEVIYE as _ES_MAX,
                                  BFS_DERINLIK as _BFS_DERINLIK, BFS_SURE as _BFS_SURE)
        ES_ON = ESDEGER_ON_ASAMA
        ES_MAX = _ES_MAX
        BFS_T = _BFS_SURE
        if not ES_ON or level > ES_MAX:
            return None
        egitim, sakli = task.training, task.secret
        regs = self.curriculum[level].registers
        try:
            from .esdeger_genel import Problem, coz_genel as eg_coz
        except ImportError:
            import esdeger_genel
            Problem = esdeger_genel.Problem
            eg_coz = esdeger_genel.coz_genel
        mem_gerekli = bool(getattr(task, "flow_id", None)) or any(
            "bellek_girdi" in ex or "bellek" in ex.get("cikti", {}) for ex in egitim
        )
        pr = Problem(task, bellek_ops_dahil=mem_gerekli)
        if not pr.uygun:
            return None
        kalan = BFS_T
        if deadline is not None:
            kalan = min(kalan, deadline - time.monotonic())
        if kalan < 0.5:
            return None

        def kabul(p):
            try:
                return self.emulator.matches(p, sakli, regs)
            except KeyError:
                return False

        r = eg_coz(task, maks_derinlik=_BFS_DERINLIK, zaman_siniri=kalan, kabul=kabul)
        prog = r.get("program")
        if not prog:
            return None
        codes = [k for _, k, _ in prog]
        code = "\n".join(codes)
        cache = {}
        ok1, _ = self._verify_real_all(asm, code, egitim, regs, cache, deadline, record_evidence=record_to_brain)
        ok2, _ = self._verify_real_all(asm, code, sakli, regs, cache, deadline, record_evidence=record_to_brain)
        ok3 = (not task.program
               or self._verify_independent(asm, codes, regs, egitim + sakli,
                                           cache, deadline, record_to_brain, level))
        if not (ok1 and ok2 and ok3):
            return None
        deg = int(r.get("degerlendirme", 0))
        if record_to_brain:
            cf, _ = context_key(egitim, level)
            asm.program_kaydet(code, cf, deneme=deg)
        aileler = {p: 1 for p, _, _ in prog}
        return SolveResult(True, list(codes), deg, 0, dict(aileler), dict(aileler), kaynak="esdeger")

    def solve(self, asm, task, weights, rng, level, state,
              record_to_brain=True, budget=60000, max_length=None, deadline=None):
        import os
        budget = max(1, int(budget))
        explored = [0]
        attempts = 0
        emu_mismatch = 0
        att_detail = {}
        succ_detail = {}

        def exhausted():
            return explored[0] >= budget or (deadline is not None and time.monotonic() >= deadline)

        egitim, sakli = task.training, task.secret
        regs = self.curriculum[level].registers
        mem_gerekli = bool(getattr(task, "flow_id", None)) or any(
            "bellek_girdi" in ex or "bellek" in ex.get("cikti", {}) for ex in egitim
        )
        mem_regs = set(regs) if (self.curriculum[level].memory and mem_gerekli) else set()
        cf, cco = context_key(egitim, level)
        ge = ("son", "baslangic", "kontrol", "cikis")
        bayrak_var = any(f in ex["cikti"] for ex in egitim for f in ("ZF", "CF", "OF"))
        atlama_var = self.curriculum[level].jumps
        yigin_var = self.curriculum[level].stack
        degisen = {r for r in regs if r != "rsp" and any(
            ex["cikti"].get(r, ex.get(r, 0)) != (ex.get(r, 0) & MASK) for ex in egitim)}

        def _rsp_hedef(ks):
            p = ks.split()
            return len(p) >= 2 and p[1].rstrip(",") == "rsp"

        sel_ops = [op for op in self._selected_ops(level)
                   if not any(e in op[1] for e in ge)
                   and (bayrak_var or atlama_var or op[0] not in ("cmp:rr", "test:rr"))
                   and (yigin_var or "rsp" in degisen or not _rsp_hedef(op[1]))
                   and (mem_gerekli or "[" not in op[1] or op[1].startswith("lea "))]

        ek = set()
        if level == 3:
            for ex in egitim:
                for r in regs:
                    if r in ex:
                        ek.add(r)
        yararli = ek | degisen

        def _h(op):
            p = op[1].split()
            if len(p) >= 2:
                h = p[1].rstrip(",")
                if h in REGISTERS:
                    return h
            return None

        scr_ops, filt_ops = [], []
        scr_kullanilan = set()
        for op in sel_ops:
            h = _h(op)
            if h is None or h in yararli:
                filt_ops.append(op)
            elif h in scr_kullanilan or len(scr_ops) < 1:
                scr_ops.append(op)
                scr_kullanilan.add(h)
        sel_ops = filt_ops + scr_ops

        smax = self.curriculum[level].max_instructions
        if task.program:
            smax = min(smax, len(task.program))
        if max_length is not None:
            smax = min(smax, max(1, int(max_length)))

        ordered = list(sel_ops)
        for strategy in self.strategies:
            ordered = strategy.order_ops(
                ordered, weights, cf, cco, level, degisen, regs,
                mem_gerekli, bayrak_var, atlama_var, yigin_var, rng, task,
            )

        def beam_cap(depth):
            lvls = list(range(depth, smax))
            if not lvls:
                return BEAM_WIDTH
            lw = [2 if c == 1 else 1 for c in lvls]
            cw = 2 if depth == 1 else 1
            rb = max(1, budget - explored[0])
            return min(BEAM_WIDTH, max(1, rb * cw // (max(1, len(ordered)) * sum(lw))))

        mode = "tam"
        tfid = task.flow_id if task and getattr(task, "flow_id", None) else None
        pruner = self.pruner or SymbolicFlowPruner(
            self.adapter.get_flows() if self.adapter else []
        )
        self.pruner = pruner
        fops = pruner.flow_ops(tfid) if tfid else (pruner._all_flow_ops if mode == "tam" else set())
        if fops:
            fos = set(fops)
            if mode == "tam":
                ordered = sorted(ordered, key=lambda op: 0 if pruner._normalize_op(op[1]) in fos else 2)
            else:
                ordered = sorted(ordered, key=lambda op: pruner._normalize_op(op[1]) not in fops)

        seen = set()
        cache = {}
        fail_cache = set()

        def remember(codes):
            if state is None:
                return
            state.remember_program((cf, cco), codes)

        # 0. Sketch/template tabanlı ön-geçiş: yaygın x86-64 idiomlarını
        #    beam search'e düşmeden önce dene. Basit görevler (tek yazmac
        #    dönüşümü, sabit atama) için çok daha hızlıdır.
        sketch_result = self._try_sketch_solutions(
            asm, task, egitim, sakli, regs, sel_ops, mem_gerekli, mem_regs,
            cache, deadline, record_to_brain, [attempts], att_detail, succ_detail, cf,
        )
        if sketch_result is not None:
            return sketch_result

        # 0.5. Seviye 4 şablon kalıpları: çoklu komutlu x86-64 idiomlarını
        #      beam search'e düşmeden önce dene.
        if level >= 4:
            l4_result = self._try_level4_templates(
                asm, task, egitim, sakli, regs, sel_ops,
                cache, deadline, record_to_brain, [attempts], att_detail, succ_detail, cf,
                exhausted,
            )
            if l4_result is not None:
                return l4_result

        # 1. Önbellekli programlar
        if state is not None:
            kp = [p for ctx in (cf, cco) for p in state.programs.get(ctx, [])]
            kprim = [p for ctx in (cf, cco) for p in state.primitives.get(ctx, [])]
            kp.extend([c] for c in kprim)
            obc = {c: (p, c, f) for p, c, f in sel_ops}
            ac = set()
            for codes in kp:
                if exhausted():
                    break
                k = tuple(codes)
                if k in ac or not k or len(k) > smax:
                    continue
                ac.add(k)
                cand = [obc.get(c) for c in codes]
                if any(o is None for o in cand):
                    continue
                prog = [o for o in cand if o is not None]
                explored[0] += 1
                attempts += 1
                for pfx, _, _ in prog:
                    att_detail[pfx] = att_detail.get(pfx, 0) + 1
                    self.metrics.record_attempt(pfx)
                cs = "\n".join(codes)
                ok1, ft1 = self._verify_real_all(asm, cs, egitim, regs, {}, deadline, record_evidence=record_to_brain)
                ok2, ft2 = self._verify_real_all(asm, cs, sakli, regs, {}, deadline, record_evidence=record_to_brain)
                ok3 = self._verify_independent(asm, codes, regs, egitim + sakli, cache, deadline, record_to_brain, level)
                if (self.emulator.matches(prog, egitim, regs)
                        and ok1 and ok2 and ok3):
                    remember(codes)
                    if record_to_brain:
                        asm.program_kaydet(cs, cf, deneme=attempts)
                    for pfx, _, _ in prog:
                        self.metrics.record_success(pfx)
                    return SolveResult(True, list(codes), attempts, 0, att_detail, succ_detail)
                if state is not None:
                    if not ok1:
                        self._kayitla_basarisizlik(state, cf, (cs,), attempts + 1, ft1 or "bilinmiyor")
                    if not ok2:
                        self._kayitla_basarisizlik(state, cf, (cs,), attempts + 1, ft2 or "bilinmiyor")

        # 2. Şablon mutasyonu
        solution = None
        if solution is None and state is not None and smax >= 1 and not exhausted():
            kfm = []
            sp = set()
            for ctx in (cf, cco):
                for prog in state.programs.get(ctx, [])[:12]:
                    t = tuple(prog)
                    if t not in sp:
                        sp.add(t)
                        kfm.append(prog)
                    if len(kfm) >= 12:
                        break
                if len(kfm) >= 12:
                    break
            if kfm:
                mb = min(250, max(1, int(budget * 0.15)))
                ma = 0
                for vc in _cached_program_mutations(kfm, egitim, regs):
                    if solution is not None or ma >= mb or exhausted():
                        break
                    k = tuple(vc)
                    if k in ac:
                        continue
                    ac.add(k)
                    cand = [obc.get(c) for c in vc]
                    if any(o is None for o in cand):
                        continue
                    prog = [o for o in cand if o is not None]
                    ma += 1
                    explored[0] += 1
                    attempts += 1
                    for pfx, _, _ in prog:
                        att_detail[pfx] = att_detail.get(pfx, 0) + 1
                        self.metrics.record_attempt(pfx)
                    if not self.emulator.matches(prog, egitim, regs):
                        continue
                    for pfx, _, _ in prog:
                        succ_detail[pfx] = succ_detail.get(pfx, 0) + 1
                    cs = "\n".join(vc)
                    ok1, ft1 = self._verify_real_all(asm, cs, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                    ok2, ft2 = self._verify_real_all(asm, cs, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                    ok3 = (not task.program
                           or self._verify_independent(asm, vc, regs, egitim + sakli, cache, deadline, record_to_brain, level))
                    if ok1 and ok2 and ok3:
                        solution = vc
                        break
                    if state is not None:
                        if not ok1:
                            self._kayitla_basarisizlik(state, cf, (cs,), attempts + 1, ft1 or "bilinmiyor")
                        if not ok2:
                            self._kayitla_basarisizlik(state, cf, (cs,), attempts + 1, ft2 or "bilinmiyor")

        def try_candidate(prog, families):
            nonlocal attempts, emu_mismatch
            if exhausted():
                return None
            explored[0] += 1
            attempts += 1
            for a in families:
                att_detail[a] = att_detail.get(a, 0) + 1
                self.metrics.record_attempt(a)
            if not self.emulator.matches(prog, egitim, regs):
                return None
            for a in families:
                succ_detail[a] = succ_detail.get(a, 0) + 1
            return [k for _, k, _ in prog]

        # Uzunluk 1
        for prefix, code, fn in ordered:
            if solution is not None:
                break
            if state is not None and (code,) in fail_cache:
                continue
            solution = try_candidate([(prefix, code, fn)], [prefix])
            if solution is not None:
                cs = "\n".join(solution)
                ok1, ft1 = self._verify_real_all(asm, cs, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                ok2, ft2 = self._verify_real_all(asm, cs, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                ok3 = (not task.program
                       or self._verify_independent(asm, solution or [], regs, egitim + sakli,
                                                   cache, deadline, record_to_brain, level))
                if ok1 and ok2 and ok3:
                    break
                solution = None
                if state is not None:
                    if not ok1:
                        self._kayitla_basarisizlik(state, cf, (cs,), attempts + 1, ft1 or "bilinmiyor")
                    if not ok2:
                        self._kayitla_basarisizlik(state, cf, (cs,), attempts + 1, ft2 or "bilinmiyor")
                emu_mismatch += 1
                if state is not None:
                    self._kayitla_basarisizlik(state, cf, (code,), attempts + 1)
                    fail_cache.add((code,))

        # 3. Böl ve fethet (Divide & Conquer): her değişen yazmacı ayrı ayrı çöz
        if (
            solution is None
            and len(degisen) >= 2
            and not mem_gerekli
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

            for hedef_reg in sorted(degisen):
                if exhausted():
                    parca_basarili = False
                    break
                reg_ops = [
                    op for op in tekil_ops
                    if len(op[1].split()) >= 2 and op[1].split()[1].rstrip(",") == hedef_reg
                ]
                bulunan_parca: Optional[List[str]] = None

                for op in reg_ops:
                    if exhausted():
                        break
                    explored[0] += 1
                    attempts += 1
                    att_detail[op[0]] = att_detail.get(op[0], 0) + 1
                    self.metrics.record_attempt(op[0])
                    if all(
                        (res := self.emulator.run([op], {r: ex.get(r, 0) for r in regs})) is not None
                        and res.get(hedef_reg) == ex["cikti"].get(hedef_reg)
                        for ex in egitim
                    ):
                        bulunan_parca = [op[1]]
                        break

                if bulunan_parca is None and smax >= 2:
                    for op1 in reg_ops:
                        if bulunan_parca is not None or exhausted():
                            break
                        for op2 in reg_ops:
                            if exhausted():
                                break
                            explored[0] += 1
                            attempts += 1
                            att_detail[op1[0]] = att_detail.get(op1[0], 0) + 1
                            att_detail[op2[0]] = att_detail.get(op2[0], 0) + 1
                            self.metrics.record_attempt(op1[0])
                            self.metrics.record_attempt(op2[0])
                            if all(
                                (res := self.emulator.run([op1, op2], {r: ex.get(r, 0) for r in regs})) is not None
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
                def _okunan_yazmac_sayisi(reg: str) -> int:
                    kodlar = " ".join(parcalar_by_reg[reg])
                    digerleri = [r for r in degisen if r != reg]
                    return sum(1 for r in digerleri if re.search(rf"\b{r}\b", kodlar))

                sirali_normal = sorted(degisen)
                sirali_ters = list(reversed(sirali_normal))
                sirali_bagimli = sorted(degisen, key=lambda r: (-_okunan_yazmac_sayisi(r), r))

                aday_siralamalar: List[List[str]] = []
                for sira in (sirali_bagimli, sirali_normal, sirali_ters):
                    aday = [kod for r in sira for kod in parcalar_by_reg[r]]
                    if 1 <= len(aday) <= smax and aday not in aday_siralamalar:
                        aday_siralamalar.append(aday)

                for parca_program in aday_siralamalar:
                    kod_str = "\n".join(parca_program)
                    ok1, ft1 = self._verify_real_all(asm, kod_str, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                    ok2, ft2 = self._verify_real_all(asm, kod_str, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                    ok3 = (not task.program
                           or self._verify_independent(asm, parca_program, regs, egitim + sakli, cache, deadline, record_to_brain, level))
                    if ok1 and ok2 and ok3:
                        solution = parca_program
                        break
                    if state is not None:
                        if not ok1:
                            self._kayitla_basarisizlik(state, cf, (kod_str,), attempts + 1, ft1 or "bilinmiyor")
                        if not ok2:
                            self._kayitla_basarisizlik(state, cf, (kod_str,), attempts + 1, ft2 or "bilinmiyor")

        # 4. Primitive kombinasyonları
        if solution is None and state is not None:
            primitives = [
                primitive
                for ctx in (cf, cco)
                for primitive in state.primitives.get(ctx, [])
            ]
            obc2 = {c: (p, c, f) for p, c, f in sel_ops}
            for i in range(len(primitives)):
                if solution is not None or exhausted():
                    break
                for j in range(i + 1, len(primitives)):
                    if exhausted():
                        break
                    kombinasyon = [primitives[i], primitives[j]]
                    if len(kombinasyon) > smax:
                        continue
                    cand = [obc2.get(c) for c in kombinasyon]
                    if any(o is None for o in cand):
                        continue
                    prog = [o for o in cand if o is not None]
                    explored[0] += 1
                    attempts += 1
                    for pfx, _, _ in prog:
                        att_detail[pfx] = att_detail.get(pfx, 0) + 1
                        self.metrics.record_attempt(pfx)
                    if self.emulator.matches(prog, egitim, regs):
                        kod_str = "\n".join(kombinasyon)
                        ok1, ft1 = self._verify_real_all(asm, kod_str, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                        ok2, ft2 = self._verify_real_all(asm, kod_str, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                        ok3 = (not task.program
                               or self._verify_independent(asm, kombinasyon, regs, egitim + sakli, cache, deadline, record_to_brain, level))
                        if ok1 and ok2 and ok3:
                            solution = kombinasyon
                            break
                        if state is not None:
                            if not ok1:
                                self._kayitla_basarisizlik(state, cf, (kod_str,), attempts + 1, ft1 or "bilinmiyor")
                            if not ok2:
                                self._kayitla_basarisizlik(state, cf, (kod_str,), attempts + 1, ft2 or "bilinmiyor")

        # 5. Kaba kuvvet: uzunluk 2
        _bf_basla = explored[0]
        _bf_limit_2 = max(1, int(budget * BF_PAY * 0.4))
        _bf_limit_34 = max(1, int(budget * BF_PAY * 0.6))

        def bf_bitti_2() -> bool:
            return exhausted() or (explored[0] - _bf_basla) >= _bf_limit_2

        def bf_bitti_34() -> bool:
            return exhausted() or (explored[0] - _bf_basla) >= _bf_limit_2 + _bf_limit_34

        if solution is None and smax >= 2:
            hedef_ops = [
                op for op in ordered
                if op[1].split()[0] not in ("jmp", "jz", "jnz", "call", "ret")
                and not op[1].endswith(":")
                and (
                    not degisen
                    or (len(op[1].split()) >= 2 and op[1].split()[1].rstrip(",") in degisen)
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
                    att_detail[ilk[0]] = att_detail.get(ilk[0], 0) + 1
                    att_detail[ikinci[0]] = att_detail.get(ikinci[0], 0) + 1
                    self.metrics.record_attempt(ilk[0])
                    self.metrics.record_attempt(ikinci[0])
                    if not self.emulator.matches(candidate, egitim, regs):
                        continue
                    kod = "\n".join(candidate_codes)
                    ok1, ft1 = self._verify_real_all(asm, kod, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                    ok2, ft2 = self._verify_real_all(asm, kod, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                    ok3 = (not task.program
                           or self._verify_independent(asm, candidate_codes, regs, egitim + sakli, cache, deadline, record_to_brain, level))
                    if ok1 and ok2 and ok3:
                        solution = candidate_codes
                        break
                    if state is not None:
                        if not ok1:
                            self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft1 or "bilinmiyor")
                        if not ok2:
                            self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft2 or "bilinmiyor")

        # 6. Kaba kuvvet: uzunluk 3-4
        if solution is None and smax >= 3:
            scratch_regs = set(regs) - degisen - {"rsp"}
            odak_ops = [
                op for op in ordered
                if op[1].split()[0] not in ("jmp", "jz", "jnz", "call", "ret")
                and not op[1].endswith(":")
            ]

            def _odak_sirala(op: OP) -> tuple:
                parcalar = op[1].split()
                if len(parcalar) >= 2:
                    hedef = parcalar[1].rstrip(",")
                    if hedef in scratch_regs:
                        return (0, op[1])
                    if hedef in degisen:
                        return (1, op[1])
                return (2, op[1])

            odak_ops.sort(key=_odak_sirala)
            scratch_ops = [op for op in odak_ops if _odak_sirala(op)[0] == 0]
            target_ops = [op for op in odak_ops if _odak_sirala(op)[0] == 1]
            other_ops = [op for op in odak_ops if _odak_sirala(op)[0] == 2]
            odak_ops = scratch_ops[:36] + target_ops[:24] + other_ops[:8]
            for uzunluk in range(3, min(5, smax + 1)):
                if solution is not None or bf_bitti_34():
                    break
                for candidate in itertools.product(odak_ops, repeat=uzunluk):
                    if solution is not None or bf_bitti_34():
                        break
                    codes = [op[1] for op in candidate]
                    if len(set(codes)) == 1:
                        continue
                    explored[0] += 1
                    attempts += 1
                    for prefix, _code, _fn in candidate:
                        att_detail[prefix] = att_detail.get(prefix, 0) + 1
                        self.metrics.record_attempt(prefix)
                    if not self.emulator.matches(candidate, egitim, regs):
                        continue
                    kod = "\n".join(codes)
                    ok1, ft1 = self._verify_real_all(asm, kod, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                    ok2, ft2 = self._verify_real_all(asm, kod, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                    ok3 = (not task.program
                           or self._verify_independent(asm, codes, regs, egitim + sakli, cache, deadline, record_to_brain, level))
                    if ok1 and ok2 and ok3:
                        solution = codes
                        break
                    if state is not None:
                        if not ok1:
                            self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft1 or "bilinmiyor")
                        if not ok2:
                            self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft2 or "bilinmiyor")

        # 7. Scratch register kalıbı: mov scratch, rax; op scratch, imm; op rax, scratch; op scratch, scratch
        if solution is None and smax >= 4:
            scratch_regs = sorted(set(regs) - degisen - {"rsp"})
            copy_ops = [
                op for op in ordered
                if op[1].split()[0] == "mov"
                and len(op[1].split()) >= 3
                and op[1].split()[2].rstrip(",") == "rax"
                and op[1].split()[1].rstrip(",") in scratch_regs
            ]
            modify_ops = [
                op for op in ordered
                if op[1].split()[0] in ("add", "sub", "xor", "and", "or")
                and len(op[1].split()) >= 3
                and op[1].split()[1].rstrip(",") in scratch_regs
                and op[1].split()[2].rstrip(",").lstrip("-").isdigit()
            ]
            combine_ops = [
                op for op in ordered
                if op[1].split()[0] in ("add", "sub", "xor", "and", "or")
                and len(op[1].split()) >= 3
                and op[1].split()[1].rstrip(",") in degisen
                and op[1].split()[2].rstrip(",") in scratch_regs
            ]
            restore_ops = [
                op for op in ordered
                if op[1].split()[0] in ("xor", "sub")
                and len(op[1].split()) >= 3
                and op[1].split()[1].rstrip(",") in scratch_regs
                and op[1].split()[2].rstrip(",") == op[1].split()[1].rstrip(",")
            ]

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
                                att_detail[prefix] = att_detail.get(prefix, 0) + 1
                                self.metrics.record_attempt(prefix)
                            if not self.emulator.matches(candidate, egitim, regs):
                                continue
                            kod = "\n".join(codes)
                            ok1, ft1 = self._verify_real_all(asm, kod, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                            ok2, ft2 = self._verify_real_all(asm, kod, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                            ok3 = (not task.program
                                   or self._verify_independent(asm, codes, regs, egitim + sakli, cache, deadline, record_to_brain, level))
                            if ok1 and ok2 and ok3:
                                solution = codes
                                break
                            if state is not None:
                                if not ok1:
                                    self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft1 or "bilinmiyor")
                                if not ok2:
                                    self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft2 or "bilinmiyor")

        # 8. Beam search döngüsü
        if solution is None:
            beam: List[Tuple[List[OP], float]] = []
            for prefix, code, fn in ordered:
                if exhausted():
                    break
                if state is not None and (code,) in fail_cache:
                    continue
                if (code,) in seen:
                    continue
                seen.add((code,))
                explored[0] += 1
                attempts += 1
                att_detail[prefix] = att_detail.get(prefix, 0) + 1
                self.metrics.record_attempt(prefix)
                hamming_toplam_init = 0.0
                skip_init = False
                for ex in egitim:
                    initial = {r: ex.get(r, 0) for r in regs}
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
                        res, expected, initial, degisen, cezalandir=False
                    )
                if skip_init:
                    continue
                puan = hamming_toplam_init / max(1, len(egitim))
                if code.endswith(":"):
                    puan += 0.5
                beam.append(([(prefix, code, fn)], puan))

            if (
                level == 2
                and not getattr(task, "flow_id", None)
                and not atlama_var
                and not yigin_var
                and degisen
            ):
                beam_ops = _select_beam_ops(
                    ordered,
                    {op[1]: _w(weights, op[0]) for op in ordered},
                    degisen,
                    regs,
                    mem_gerekli,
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
            beam = _limit_diverse_beam(beam, beam_cap(1))

            mevcut_uzunluk = 1
            dedup_seen: Set[Tuple] = set()
            while (
                mevcut_uzunluk < self.curriculum[level].max_instructions
                and mevcut_uzunluk < smax
                and beam
                and solution is None
                and not exhausted()
            ):
                yeni_beam: List[Tuple[List[OP], float]] = []
                for program, _ in beam:
                    etiket_var = any(k.endswith(":") for _, k, _ in program)
                    for prefix, code, fn in ordered:
                        if not etiket_var and code.endswith("dongu"):
                            continue
                        if etiket_var and code.endswith(":"):
                            continue
                        yeni_program = program + [(prefix, code, fn)]

                        anahtar = tuple(k for _, k, _ in yeni_program)
                        if state is not None and anahtar in fail_cache:
                            continue
                        if anahtar in seen:
                            continue
                        seen.add(anahtar)
                        if exhausted():
                            break

                        branch_ops = [c for _, c, _ in yeni_program]
                        goal_flags: Dict[str, Any] = {}
                        if egitim:
                            for f in ("ZF", "CF", "OF"):
                                if f in egitim[0].get("cikti", {}):
                                    goal_flags[f] = egitim[0]["cikti"][f]

                        dedup_safe = all(_dedup_uygun(c) for _, c, _ in yeni_program)
                        dedup_sig_parts = []
                        branch_flags: Dict[str, Any] = {}
                        hamming_toplam = 0.0
                        tam_eslesme = 0.0
                        kirli = True
                        run_failed = False

                        for ex_i, ex in enumerate(egitim):
                            initial = {r: ex.get(r, 0) for r in regs}
                            expected = ex["cikti"]
                            res = self.emulator.run(
                                yeni_program,
                                initial,
                                include_flags=True,
                                include_memory=bool(mem_regs),
                                initial_memory=ex.get("bellek_girdi"),
                            )
                            if res is None:
                                run_failed = True
                                break
                            if ex_i == 0:
                                branch_flags = {f: res[f] for f in ("ZF", "CF", "OF") if f in res}
                            if kirli:
                                for r in regs:
                                    if r != "rsp" and res.get(r, 0) != initial.get(r, 0):
                                        kirli = False
                                        break
                                if kirli:
                                    for f in ("ZF", "CF", "OF"):
                                        if f in res and res[f] != initial.get(f, 0):
                                            kirli = False
                                            break
                            if dedup_safe:
                                reg_part = tuple(res[r] for r in regs if r != "rsp")
                                flag_part = (res["ZF"], res["CF"], res["OF"])
                                mem_part = (
                                    tuple(sorted(res.get("bellek", {}).items()))
                                    if mem_regs else ()
                                )
                                dedup_sig_parts.append((reg_part, flag_part, mem_part))

                            hamming_toplam += self.emulator._hamming_puani(
                                res, expected, initial, degisen, cezalandir=False
                            )
                            if all(res.get(k) == expected[k] for k in expected):
                                tam_eslesme += 1.0

                        if run_failed or kirli:
                            continue

                        pruned, reason = pruner.should_prune(
                            branch_ops,
                            level=level,
                            mode=mode,
                            target_flow_id=tfid,
                            current_flags=branch_flags,
                            expected_flags=goal_flags,
                            is_complete=len(branch_ops) >= smax,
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
                        att_detail[prefix] = att_detail.get(prefix, 0) + 1
                        self.metrics.record_attempt(prefix)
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
                if exhausted():
                    yeni_beam = [x for x in yeni_beam if x[1] >= _EXACT_BONUS]
                    if not yeni_beam:
                        break
                etiketliler = [x for x in yeni_beam if any(k.endswith(":") for _, k, _ in x[0])]
                normals = [x for x in yeni_beam if not any(k.endswith(":") for _, k, _ in x[0])]
                etiketliler.sort(key=lambda item: -item[1])
                normals.sort(key=lambda item: -item[1])
                sonraki_derinlik = mevcut_uzunluk + 1
                sonraki_limit = (
                    beam_cap(sonraki_derinlik)
                    if sonraki_derinlik < smax
                    else BEAM_WIDTH
                )
                if all(p == 0 for _, p in yeni_beam):
                    beam = _limit_diverse_beam(
                        etiketliler + normals, sonraki_limit
                    )
                else:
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
                        ok1, ft1 = self._verify_real_all(asm, kod, egitim, regs, cache, deadline, record_evidence=record_to_brain)
                        ok2, ft2 = self._verify_real_all(asm, kod, sakli, regs, cache, deadline, record_evidence=record_to_brain)
                        ok3 = (not task.program
                               or self._verify_independent(asm, kodlar, regs, egitim + sakli, cache, deadline, record_to_brain, level))
                        if ok1 and ok2 and ok3:
                            solution = kodlar
                            break
                        emu_mismatch += 1
                        if state is not None:
                            if not ok1:
                                self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft1 or "bilinmiyor")
                            if not ok2:
                                self._kayitla_basarisizlik(state, cf, (kod,), attempts + 1, ft2 or "bilinmiyor")
                            fail_cache.add(tuple(k for _, k, _ in program))

        # --- 3. Doğrulanan programları sonraki aynı-bağlam aramalarında kullan ---
        if solution is not None:
            remember(solution)

        # --- 4. Çözülen programı AsmUzuv beynine kalıcı yaz ---
        if solution is not None and asm is not None and record_to_brain:
            asm.program_kaydet("\n".join(solution), cf, deneme=attempts)

        return SolveResult(
            solved=solution is not None,
            program=solution,
            attempts=attempts,
            emulator_mismatch=emu_mismatch,
            attempts_detail=att_detail,
            successful_detail=succ_detail,
            timed_out=deadline is not None and time.monotonic() >= deadline,
        )

    # ============================================================================
    # Sketch/template tabanlı ön-geçiş
    # ============================================================================

    def _try_sketch_solutions(
        self,
        asm: Any,
        task: Task,
        egitim: Sequence[Dict[str, Any]],
        sakli: Sequence[Dict[str, Any]],
        regs: Sequence[str],
        sel_ops: List[OP],
        mem_gerekli: bool,
        mem_regs: Set[str],
        cache: Dict[Tuple[Any, ...], bool],
        deadline: Optional[float],
        record_to_brain: bool,
        attempts_ref: List[int],
        att_detail: Dict[str, int],
        succ_detail: Dict[str, int],
        ctx_fine: str,
    ) -> Optional[SolveResult]:
        """Yaygın x86-64 idiomlarını deneyerek hızlı çözüm bulmaya çalışır.

        Şablonlar:
          - Tek yazmacı sabitle: mov reg, imm / xor reg, reg; add reg, imm
          - Tek yazmacı dönüştür: add/sub/xor/and/or reg, imm / shl/shr reg, imm / neg/not/inc/dec reg
          - Yazmac arası kopyala: mov reg1, reg2 / add reg1, reg2 / sub reg1, reg2 / xor reg1, reg2
          - İki yazmacı + sabit: mov reg1, reg2; add reg1, imm
        """
        if mem_gerekli:
            return None
        smax_local = self.curriculum[task.level].max_instructions
        if task.program:
            smax_local = min(smax_local, len(task.program))
        sel_op_prefixes = {op[0] for op in sel_ops}

        # Her eğitim örneğinde değişen yazmaçları ve dönüşüm türünü belirle
        degisen_regs = {
            r for r in regs if r != "rsp" and any(
                ex["cikti"].get(r, ex.get(r, 0)) != (ex.get(r, 0) & MASK) for ex in egitim
            )
        }
        if not degisen_regs:
            return None

        # Sabit değerleri topla (çıktı değerleri ve farklar)
        imm_candidates: Set[int] = set()
        for ex in egitim:
            cikti = ex["cikti"]
            for r in degisen_regs:
                out_val = cikti.get(r, ex.get(r, 0)) & MASK
                in_val = ex.get(r, 0) & MASK
                imm_candidates.add(out_val)
                imm_candidates.add((out_val - in_val) & MASK)
                imm_candidates.add((in_val - out_val) & MASK)
        # Shift işlemleri için 0-63 aralığı, diğerleri için full 64-bit
        imm_candidates_gen = sorted(v for v in imm_candidates if v < (1 << 63))[:32]
        imm_candidates_shift = sorted(
            v for v in imm_candidates if 0 <= v <= 63
        )[:8]

        # Tek yazmacı dönüşüm dene (1 komut)
        single_reg_templates = [
            ("mov:ri", "mov {reg}, {imm}", lambda reg, imm: ("mov:ri", f"mov {reg}, {imm}", _mov_imm(reg, imm))),
            ("add:ri", "add {reg}, {imm}", lambda reg, imm: ("add:ri", f"add {reg}, {imm}", _binary_imm(reg, imm, "add", BINARY_OPS["add"]))),
            ("sub:ri", "sub {reg}, {imm}", lambda reg, imm: ("sub:ri", f"sub {reg}, {imm}", _binary_imm(reg, imm, "sub", BINARY_OPS["sub"]))),
            ("xor:ri", "xor {reg}, {imm}", lambda reg, imm: ("xor:ri", f"xor {reg}, {imm}", _binary_imm(reg, imm, "xor", BINARY_OPS["xor"]))),
            ("and:ri", "and {reg}, {imm}", lambda reg, imm: ("and:ri", f"and {reg}, {imm}", _binary_imm(reg, imm, "and", BINARY_OPS["and"]))),
            ("or:ri", "or {reg}, {imm}", lambda reg, imm: ("or:ri", f"or {reg}, {imm}", _binary_imm(reg, imm, "or", BINARY_OPS["or"]))),
            ("shl:ri", "shl {reg}, {imm}", lambda reg, imm: ("shl:ri", f"shl {reg}, {imm}", _shift_imm(reg, imm, True))),
            ("shr:ri", "shr {reg}, {imm}", lambda reg, imm: ("shr:ri", f"shr {reg}, {imm}", _shift_imm(reg, imm, False))),
            ("neg:r", "neg {reg}", lambda reg, _: ("neg:r", f"neg {reg}", _unary(reg, UNARY_OPS["neg"]))),
            ("not:r", "not {reg}", lambda reg, _: ("not:r", f"not {reg}", _unary(reg, UNARY_OPS["not"]))),
            ("inc:r", "inc {reg}", lambda reg, _: ("inc:r", f"inc {reg}", _unary(reg, UNARY_OPS["inc"]))),
            ("dec:r", "dec {reg}", lambda reg, _: ("dec:r", f"dec {reg}", _unary(reg, UNARY_OPS["dec"]))),
        ]

        # Tek yazmacı, tek komut
        for reg in sorted(degisen_regs):
            for ex in egitim:
                out_val = ex["cikti"].get(reg, ex.get(reg, 0)) & MASK
                in_val = ex.get(reg, 0) & MASK
                if out_val == in_val:
                    continue
                for prefix, code_tmpl, mk_op in single_reg_templates:
                    if "{imm}" in code_tmpl:
                        imm_list = imm_candidates_shift if prefix in ("shl:ri", "shr:ri", "sar:ri") else imm_candidates_gen
                        for imm in imm_list:
                            if imm == 0 and prefix != "mov:ri":
                                continue
                            pfx, code, fn = mk_op(reg, imm)
                            if pfx not in sel_op_prefixes:
                                continue
                            prog = [(pfx, code, fn)]
                            if not self.emulator.matches(prog, egitim, regs):
                                continue
                            cs = code
                            if self._verify_single(asm, cs, egitim, sakli, regs, cache, deadline, record_to_brain, task):
                                return self._build_result(asm, cs, attempts_ref[0], 0, att_detail, succ_detail, record_to_brain, ctx_fine, "sketch")
                    else:
                        pfx, code, fn = mk_op(reg, 0)
                        if pfx not in sel_op_prefixes:
                            continue
                        prog = [(pfx, code, fn)]
                        if not self.emulator.matches(prog, egitim, regs):
                            continue
                        cs = code
                        if self._verify_single(asm, cs, egitim, sakli, regs, cache, deadline, record_to_brain, task):
                            return self._build_result(asm, cs, attempts_ref[0], 0, att_detail, succ_detail, record_to_brain, ctx_fine, "sketch")

        # Yazmac arası kopyala (1 komut)
        if smax_local >= 1:
            for reg1 in sorted(degisen_regs):
                for reg2 in regs:
                    if reg2 == reg1 or reg2 == "rsp":
                        continue
                    # Tüm örneklerde reg2'nin değeri reg1'nin hedef değeriyle eşleşiyor mu?
                    if all(
                        ex["cikti"].get(reg1, ex.get(reg1, 0)) & MASK == ex.get(reg2, 0) & MASK
                        for ex in egitim
                    ):
                        for prefix, code_tmpl, mk_op in [
                            ("mov:rr", "mov {r1}, {r2}", lambda r1, r2: ("mov:rr", f"mov {r1}, {r2}", _mov_reg(r1, r2))),
                            ("add:rr", "add {r1}, {r2}", lambda r1, r2: ("add:rr", f"add {r1}, {r2}", _binary_op(r1, r2, "add", BINARY_OPS["add"]))),
                            ("xor:rr", "xor {r1}, {r2}", lambda r1, r2: ("xor:rr", f"xor {r1}, {r2}", _binary_op(r1, r2, "xor", BINARY_OPS["xor"]))),
                        ]:
                            pfx, code, fn = mk_op(reg1, reg2)
                            if pfx not in sel_op_prefixes:
                                continue
                            prog = [(pfx, code, fn)]
                            if not self.emulator.matches(prog, egitim, regs):
                                continue
                            cs = code
                            if self._verify_single(asm, cs, egitim, sakli, regs, cache, deadline, record_to_brain, task):
                                return self._build_result(asm, cs, attempts_ref[0], 0, att_detail, succ_detail, record_to_brain, ctx_fine, "sketch")

        # İki komut: mov reg1, reg2; op reg1, imm
        if smax_local >= 2:
            for reg1 in sorted(degisen_regs):
                for reg2 in regs:
                    if reg2 == reg1 or reg2 == "rsp":
                        continue
                    # reg2'nin değeri, reg1'nin başlangıç değeriyle eşleşiyor mu?
                    if all(
                        ex.get(reg2, 0) & MASK == ex.get(reg1, 0) & MASK
                        for ex in egitim
                    ):
                        for imm in imm_candidates:
                            if imm == 0:
                                continue
                            # mov reg1, reg2; add reg1, imm
                            ops = [
                                ("mov:rr", f"mov {reg1}, {reg2}", _mov_reg(reg1, reg2)),
                                ("add:ri", f"add {reg1}, {imm}", _binary_imm(reg1, imm, "add", BINARY_OPS["add"])),
                            ]
                            if not all(op[0] in sel_op_prefixes for op in ops):
                                continue
                            prog = list(ops)
                            if not self.emulator.matches(prog, egitim, regs):
                                continue
                            cs = "\n".join(op[1] for op in ops)
                            if self._verify_single(asm, cs, egitim, sakli, regs, cache, deadline, record_to_brain, task):
                                return self._build_result(asm, cs, attempts_ref[0], 0, att_detail, succ_detail, record_to_brain, ctx_fine, "sketch")

        return None

    def _try_level4_templates(
        self,
        asm: Any,
        task: Task,
        egitim: Sequence[Dict[str, Any]],
        sakli: Sequence[Dict[str, Any]],
        regs: Sequence[str],
        sel_ops: List[Tuple[str, str, Callable]],
        cache: Dict[Tuple[Any, ...], bool],
        deadline: Optional[float],
        record_to_brain: bool,
        attempts_ref: List[int],
        att_detail: Dict[str, int],
        succ_detail: Dict[str, int],
        cf: str,
        exhausted: Callable[[], bool],
    ) -> Optional[SolveResult]:
        """Seviye 4 için çoklu komutlu şablon kalıplarını dene.

        Bu kalıplar beam search'e düşmeden önce denenir ve sık karşılaşılan
        x86-64 idiomlarını (ör. mov+add, xor+add, push+pop, cmp+jz) hızlıca
        deneme imkanı sağlar.

        Önce emülatörle hızlı filtreleme yapılır; sadece emülatörle eşleşen
        kalıplar gerçek makineye (as/ld) gönderilir. Bu sayede subprocess
        maliyeti minimize edilir.
        """
        if not LEVEL4_TEMPLATES:
            return None

        sel_op_prefixes = {op[0] for op in sel_ops}
        smax_local = self.curriculum[task.level].max_instructions
        if task.program:
            smax_local = min(smax_local, len(task.program))

        l4_explored = 0
        emulator_pass = 0

        for name, codes, mk_ops in LEVEL4_TEMPLATES:
            if exhausted():
                break
            if len(codes) > smax_local:
                continue

            # Her kalıp için op fonksiyonlarını oluştur
            try:
                ops = mk_ops()
            except Exception:
                continue

            # Tüm op prefixleri destekleniyor mu?
            if not all(op[0] in sel_op_prefixes for op in ops):
                continue

            prog = list(ops)
            l4_explored += 1
            attempts_ref[0] += 1
            for pfx, _, _ in prog:
                att_detail[pfx] = att_detail.get(pfx, 0) + 1
                self.metrics.record_attempt(pfx)

            # --- Hızlı emülatör filtresi (subprocess yok) ---
            if not self.emulator.matches(prog, egitim, regs):
                continue
            emulator_pass += 1

            for pfx, _, _ in prog:
                succ_detail[pfx] = succ_detail.get(pfx, 0) + 1

            cs = "\n".join(codes)
            ok1, ft1 = self._verify_real_all(
                asm, cs, egitim, regs, cache, deadline,
                record_evidence=record_to_brain,
            )
            if not ok1:
                continue
            ok2, ft2 = self._verify_real_all(
                asm, cs, sakli, regs, cache, deadline,
                record_evidence=record_to_brain,
            )
            if not ok2:
                continue
            ok3 = (not task.program
                   or self._verify_independent(
                       asm, codes, regs, egitim + sakli,
                       cache, deadline, record_to_brain, task.level,
                   ))
            if not ok3:
                continue

            # Başarılı!
            for pfx, _, _ in prog:
                self.metrics.record_success(pfx)
            return self._build_result(
                asm, cs, attempts, 0, att_detail, succ_detail,
                record_to_brain, cf, "l4_template",
            )

        return None

    def _verify_single(
        self, asm: Any, code: str,
        egitim: Sequence[Dict[str, Any]],
        sakli: Sequence[Dict[str, Any]],
        regs: Sequence[str],
        cache: Dict[Tuple[Any, ...], bool],
        deadline: Optional[float],
        record_evidence: bool,
        task: Task,
    ) -> bool:
        """Tek komutlu çözümü eğitim, gizli ve bağımsız örneklerle doğrula."""
        ok1, _ = self._verify_real_all(asm, code, egitim, regs, cache, deadline, record_evidence=record_evidence)
        ok2, _ = self._verify_real_all(asm, code, sakli, regs, cache, deadline, record_evidence=record_evidence)
        ok3 = (not task.program
               or self._verify_independent(asm, [code], regs, egitim + sakli, cache, deadline, record_evidence, task.level))
        return ok1 and ok2 and ok3

    def _build_result(
        self,
        asm: Any,
        code: str,
        attempts: int,
        emu_mismatch: int,
        att_detail: Dict[str, int],
        succ_detail: Dict[str, int],
        record_to_brain: bool,
        cf: str,
        kaynak: str,
    ) -> SolveResult:
        """SolveResult oluştur ve kaydet."""
        aileler: Dict[str, int] = {}
        for cl in code.split("\n"):
            pfx = cl.split(":")[0] if ":" in cl else cl.split()[0]
            aileler[pfx] = aileler.get(pfx, 0) + 1

        if record_to_brain and asm is not None:
            asm.program_kaydet(code, cf, deneme=attempts)

        return SolveResult(
            True, [code], attempts, emu_mismatch,
            dict(aileler), dict(aileler), kaynak=kaynak,
        )


_BFS_COZ = None
_BFS_UYARILDI = False


def _bfs_yukle():
    global _BFS_COZ, _BFS_UYARILDI
    if _BFS_COZ is not None:
        return _BFS_COZ
    try:
        try:
            from .esdeger_genel import coz_genel
        except ImportError:
            import esdeger_genel
            coz_genel = esdeger_genel.coz_genel
    except ImportError:
        if not _BFS_UYARILDI:
            logger.warning("esdeger_genel bulunamadı: BFS ön aşaması kapalı")
            _BFS_UYARILDI = True
        return None
    _BFS_COZ = coz_genel
    return _BFS_COZ


__all__ = [
    "BeamSearchStrategy", "CompositeStrategy",
    "FamilyScatteringStrategy", "TargetRegisterBiasStrategy",
    "RandomExplorationStrategy", "ModelSuggestionStrategy",
    "AdapterFilterStrategy", "Level4LabelRestrictionStrategy",
    "Level3ScratchRegisterStrategy",
    "BeamSearchMetrics", "BeamSearchSolver",
    "SymbolicFlowPruner", "build_flow_tasks",
    "_dedup_uygun", "score_yogun", "_cached_program_mutations",
    "_limit_diverse_beam", "_select_beam_ops",
]
