#!/usr/bin/env python3
"""Comprehensive unit tests for ``uzuv/asm_ogren.py``.

Covers ``build_ops``, ``ops_for_level``, ``context_key``,
``_gorev_ozellik_vektoru``, ``WeightTable``, ``ASMOgretimModel``,
``LearningState``, ``Emulator``, ``TaskGenerator``, ``BeamSearchSolver``,
``AssemblyLearner``, ``SparseMemory``, ``SymbolicFlowPruner`` and
``build_flow_tasks``.

Tests are deterministic (fixed seeds) and independent. File-based tests use
``tempfile.TemporaryDirectory()``.

The module supports both package import (``from uzuv.asm_ogren import ...``)
and direct script import (``from asm_ogren import ...``); this test file does
the same so it runs from either layout.
"""

import json
import math
import random
import tempfile
import time
from pathlib import Path

import pytest

try:
    from uzuv.asm_ogren import (
        ASMOgretimModel,
        AssemblyLearner,
        BeamSearchSolver,
        CurriculumLevel,
        CURRICULUM,
        Emulator,
        LearningState,
        MASK,
        MAX_MEMORY_BYTES,
        MAX_STEPS,
        OPS,
        OP,
        REGISTERS,
        SparseMemory,
        SolveResult,
        SymbolicFlowPruner,
        Task,
        TaskGenerator,
        WeightTable,
        _extract_registers,
        _gorev_ozellik_vektoru,
        build_flow_tasks,
        build_ops,
        context_key,
        ops_for_level,
    )
except ImportError:  # pragma: no cover - doğrudan betik olarak çalıştırıldığında
    from asm_ogren import (  # type: ignore[no-redef,import-not-found]
        ASMOgretimModel,
        AssemblyLearner,
        BeamSearchSolver,
        CurriculumLevel,
        CURRICULUM,
        Emulator,
        LearningState,
        MASK,
        MAX_MEMORY_BYTES,
        MAX_STEPS,
        OPS,
        OP,
        REGISTERS,
        SparseMemory,
        SolveResult,
        SymbolicFlowPruner,
        Task,
        TaskGenerator,
        WeightTable,
        _extract_registers,
        _gorev_ozellik_vektoru,
        build_flow_tasks,
        build_ops,
        context_key,
        ops_for_level,
    )


# --------------------------------------------------------------------------- Test doubles


class _FakeAsm:
    """Stand-in for ``AsmUzuv`` that always verifies (no real codegen)."""

    def tahmin_dene(self, kod, tahmin, baslangic=None, baslangic_bellek=None):
        return {"dogru": True, "fark": {}, "surpriz": 0.0, "sonuc": {}}

    def _calistir(
        self, kod, baslangic=None, baslangic_bellek=None, bellek_adresleri=None
    ):
        return {"tamam": True}

    def program_kaydet(self, *args, **kwargs):
        return None


class _FakeAdapter:
    """Minimal ``X64DatasetAdapter`` stand-in."""

    def validate_form(self, op, form=None):
        return True, None

    def rank_ops(self, ops, *, prefer_flag_change=False):
        return list(ops)

    def get_flows(self):
        return []


def _op_by_code(code):
    """Return the first ``OP`` from ``OPS`` whose code string matches."""
    return next(op for op in OPS if op[1] == code)


def _make_training_example(inputs, outputs, flags=None):
    example = dict(inputs)
    example["cikti"] = dict(outputs)
    if flags:
        example["cikti"].update(flags)
    return example


# --------------------------------------------------------------------------- build_ops


def test_build_ops_returns_nonempty_list():
    ops = build_ops()
    assert isinstance(ops, list)
    assert len(ops) > 0
    assert len(ops) == len(OPS)


def test_build_ops_op_structure_valid():
    for prefix, code, fn in build_ops():
        assert isinstance(prefix, str) and prefix
        assert isinstance(code, str) and code
        assert callable(fn)


def test_build_ops_codes_unique():
    ops = build_ops()
    codes = [code for _prefix, code, _fn in ops]
    assert len(codes) == len(set(codes))


def test_build_ops_expected_prefixes_present():
    prefixes = {prefix for prefix, _code, _fn in build_ops()}
    expected = {
        "mov:rr", "mov:ri", "add:rr", "add:ri", "sub:rr", "sub:ri",
        "xor:rr", "xor:ri", "and:rr", "or:ri", "neg:r", "not:r",
        "inc:r", "dec:r", "shl:ri", "shr:ri", "cmp:rr", "test:rr",
        "jmp", "jz", "syscall", "label:dongu",
    }
    assert expected <= prefixes


# --------------------------------------------------------------------------- ops_for_level


def test_ops_for_level_each_level_returns_ops():
    for level in range(1, 5):
        level_ops = ops_for_level(level, OPS, CURRICULUM)
        assert isinstance(level_ops, list)
        assert len(level_ops) > 0


def test_ops_for_level_counts_increase_with_level():
    counts = {
        level: len(ops_for_level(level, OPS, CURRICULUM))
        for level in range(1, 5)
    }
    assert counts[1] < counts[2] < counts[3] <= counts[4]


def test_ops_for_level_only_allowed_registers_and_prefixes():
    for level in range(1, 5):
        cfg = CURRICULUM[level]
        allowed = set(cfg.registers)
        prefixes = cfg.op_prefixes
        for prefix, code, _fn in ops_for_level(level, OPS, CURRICULUM):
            assert any(
                prefix.startswith(oek) or code.startswith(oek) for oek in prefixes
            )
            regs = set(_extract_registers(code))
            if regs:
                assert regs <= allowed


def test_ops_for_level_invalid_level_raises_keyerror():
    with pytest.raises(KeyError):
        ops_for_level(99, OPS, CURRICULUM)


# --------------------------------------------------------------------------- context_key


def test_context_key_returns_tuple_of_strings():
    training = [_make_training_example({"rax": 1, "rbx": 2}, {"rax": 1, "rbx": 2})]
    fine, coarse = context_key(training, 1)
    assert isinstance(fine, str) and isinstance(coarse, str)


def test_context_key_fine_and_coarse_formats():
    training = [_make_training_example({"rax": 1}, {"rax": 2})]
    fine, coarse = context_key(training, 1)
    assert fine.startswith("v2:l1:")
    assert coarse.startswith("v4:L1:")


def test_context_key_coarse_unknown_without_level():
    training = [_make_training_example({"rax": 1}, {"rax": 2})]
    _fine, coarse = context_key(training, None)
    assert coarse.startswith("v4:Lunknown:")


def test_context_key_deterministic_and_sensitive():
    training_a = [_make_training_example({"rax": 1}, {"rax": 2})]
    training_b = [_make_training_example({"rax": 1}, {"rax": 3})]
    assert context_key(training_a, 1) == context_key(training_a, 1)
    assert context_key(training_a, 1) != context_key(training_b, 1)


# --------------------------------------------------------------------------- _gorev_ozellik_vektoru


def test_feature_vector_has_48_elements():
    training = [_make_training_example({"rax": 1, "rbx": 2}, {"rax": 2, "rbx": 2})]
    v = _gorev_ozellik_vektoru(training, 2, 2)
    assert isinstance(v, list)
    assert len(v) == 48


def test_feature_vector_values_in_unit_range():
    training = [_make_training_example({"rax": 1}, {"rax": 2})]
    v = _gorev_ozellik_vektoru(training, 3, 4)
    assert all(isinstance(x, float) and 0.0 <= x <= 1.0 for x in v)


def test_feature_vector_level_one_hot_and_deterministic():
    training = [_make_training_example({"rax": 1}, {"rax": 2})]
    v1 = _gorev_ozellik_vektoru(training, 1, 2)
    v4 = _gorev_ozellik_vektoru(training, 4, 2)
    assert v1[0] == 1.0 and sum(v1[:4]) == 1.0
    assert v4[3] == 1.0 and sum(v4[:4]) == 1.0
    assert _gorev_ozellik_vektoru(training, 2, 3) == _gorev_ozellik_vektoru(
        training, 2, 3
    )


def test_feature_vector_memory_and_empty_training():
    mem_training = [
        _make_training_example({"rax": 4096}, {"rax": 4096}, {"bellek": {0: 42}})
    ]
    v_mem = _gorev_ozellik_vektoru(mem_training, 2, 2)
    assert v_mem[44] == 1.0

    v_empty = _gorev_ozellik_vektoru([], 1, 1)
    assert len(v_empty) == 48
    # Only the level one-hot is set; nothing derives from empty training.
    assert sum(v_empty[:4]) == 1.0
    assert all(x == 0.0 for x in v_empty[4:])


# --------------------------------------------------------------------------- WeightTable


def test_weight_table_notr_constant_and_empty():
    wt = WeightTable()
    assert wt.NOTR == 1.0
    assert wt.weights("v2:l1:r[rax]:f[]:0000000", ["add:rr", "mov:rr"]) == {
        "add:rr": wt.NOTR,
        "mov:rr": wt.NOTR,
    }


def test_weight_table_record_attempts_updates_weights():
    wt = WeightTable()
    ctx = "v2:l1:r[rax]:f[]:0000000"
    before = wt.weights(ctx, ["add:rr", "mov:rr"])
    assert all(v == wt.NOTR for v in before.values())

    wt.record_attempts(ctx, {"add:rr": (3, 3), "mov:rr": (0, 5)})
    after = wt.weights(ctx, ["add:rr", "mov:rr"])
    assert after["add:rr"] > wt.NOTR  # perfect success is rewarded
    assert after["mov:rr"] < wt.NOTR  # pure failure is penalized


def test_weight_table_unknown_family_returns_notr():
    wt = WeightTable()
    wt.record_attempts("ctx", {"add:rr": (1, 1)})
    assert wt.weights("ctx", ["mov:ri", "unknown:fam"])["unknown:fam"] == wt.NOTR


def test_weight_table_record_attempts_rejects_invalid():
    wt = WeightTable()
    with pytest.raises((TypeError, ValueError)):
        wt.record_attempts("ctx", {"add:rr": "not-a-count"})
    with pytest.raises(ValueError):
        wt.record_attempts("ctx", {"add:rr": (-1, 2)})
    # Non-dict context storage is invalid.
    wt.records["bad"] = "not-a-dict"
    with pytest.raises(ValueError):
        wt.record_attempts("bad", {"add:rr": (1, 1)})


# --------------------------------------------------------------------------- ASMOgretimModel


def test_model_add_and_tahmin_et():
    model = ASMOgretimModel()
    features = [0.0] * 48
    features[0] = 1.0
    model.add(features, "add:rr")
    model.add(features, "mov:rr")
    predictions = model.tahmin_et(features, top_k=3)
    assert isinstance(predictions, list)
    assert len(predictions) <= 3
    families = [fam for fam, _score in predictions]
    assert "add:rr" in families and "mov:rr" in families
    # Sorted descending by similarity.
    scores = [score for _fam, score in predictions]
    assert scores == sorted(scores, reverse=True)


def test_model_tahmin_et_rejects_wrong_length():
    model = ASMOgretimModel()
    assert model.tahmin_et([0.0] * 47) == []
    assert model.tahmin_et([0.0] * 49) == []
    assert model.tahmin_et([float("nan")] * 48) == []


def test_model_add_dedupes_and_rejects_invalid():
    model = ASMOgretimModel()
    features = [0.0] * 48
    features[1] = 1.0
    model.add(features, "sub:rr")
    model.add(features, "sub:rr")  # duplicate
    assert len(model.samples) == 1
    # Invalid vector length or non-finite values are silently ignored.
    model.add([0.0] * 47, "bad")
    model.add([float("inf")] * 48, "bad")
    assert len(model.samples) == 1


def test_model_save_load_roundtrip_and_missing_file():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "model.json"
        model = ASMOgretimModel()
        features = [0.0] * 48
        features[2] = 1.0
        model.add(features, "and:rr")
        model.save(path)

        loaded = ASMOgretimModel.load(path)
        assert len(loaded.samples) == 1
        assert loaded.samples[0][1] == "and:rr"

        # Missing file yields an empty model instead of raising.
        missing = ASMOgretimModel.load(Path(d) / "does-not-exist.json")
        assert missing.samples == []


def test_model_load_unsupported_version_raises():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "bad.json"
        path.write_text(json.dumps({"version": 99, "samples": []}), encoding="utf-8")
        with pytest.raises(ValueError):
            ASMOgretimModel.load(path)


# --------------------------------------------------------------------------- LearningState


def test_learning_state_save_load_roundtrip():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "state.json"
        state = LearningState(path)
        state.max_level = 3
        state.total_tasks = 7
        state.remember_program(["ctx_a"], ["mov rax, 5"])
        state.weights.record_attempts("ctx_a", {"add:rr": (2, 2)})
        state.save()

        loaded = LearningState(path)
        loaded.load()
        assert loaded.max_level == 3
        assert loaded.total_tasks == 7
        assert ["mov rax, 5"] in loaded.programs.get("ctx_a", [])
        assert loaded.weights.records.get("ctx_a", {}).get("add:rr") == [2, 2]


def test_learning_state_load_missing_file_no_crash():
    with tempfile.TemporaryDirectory() as d:
        state = LearningState(Path(d) / "missing.json")
        state.load()  # should not raise
        assert state.max_level == 1
        assert state.total_tasks == 0


def test_remember_program_stores_program_and_primitive():
    state = LearningState(Path(tempfile.mkdtemp()) / "s.json")
    state.remember_program(["ctx_x", "ctx_x"], ["mov rax, 5"])
    assert ["mov rax, 5"] in state.programs["ctx_x"]
    assert "mov rax, 5" in state.primitives["ctx_x"]
    # Empty program is ignored.
    state.remember_program(["ctx_y"], [])
    assert "ctx_y" not in state.programs


# --------------------------------------------------------------------------- Emulator


def test_emulator_fresh_state_initializes_registers():
    emu = Emulator()
    labels = {}
    state = emu.fresh_state({"rax": 123, "rbx": 456}, labels)
    assert state["rax"] == 123
    assert state["rbx"] == 456
    assert state["ZF"] == 0 and state["CF"] == 0 and state["OF"] == 0
    assert state["pc"] == 0
    assert isinstance(state["bellek"], SparseMemory)


def test_emulator_run_executes_simple_program():
    emu = Emulator()
    mov_rax_5 = _op_by_code("mov rax, 5")
    result = emu.run([mov_rax_5], {"rax": 0, "rbx": 7})
    assert result is not None
    assert result["rax"] == 5
    assert result["rbx"] == 7  # unchanged


def test_emulator_run_infinite_loop_returns_none():
    emu = Emulator()
    label_dongu = _op_by_code("dongu:")
    jmp_dongu = _op_by_code("jmp dongu")
    result = emu.run([label_dongu, jmp_dongu], {}, max_steps=100)
    assert result is None  # endless loop until step cap


def test_emulator_matches_and_score():
    emu = Emulator()
    mov_rax_5 = _op_by_code("mov rax, 5")
    registers = ("rax", "rbx")
    matching = [{"rax": 0, "cikti": {"rax": 5}}]
    mismatching = [{"rax": 0, "cikti": {"rax": 6}}]
    assert emu.matches([mov_rax_5], matching, registers) is True
    assert emu.matches([mov_rax_5], mismatching, registers) is False
    assert emu.score([mov_rax_5], matching, registers) == 1.0
    partial = emu.score([mov_rax_5], mismatching, registers)
    assert 0.0 <= partial < 1.0


# --------------------------------------------------------------------------- SparseMemory


def test_sparse_memory_read_write_u64_roundtrip():
    mem = SparseMemory()
    mem.write_u64(0x1000, 0x0102030405060708)
    assert mem.read_u64(0x1000) == 0x0102030405060708
    # Untouched addresses read as zero.
    assert mem.read_u64(0x2000) == 0


def test_sparse_memory_snapshot_and_initial():
    mem = SparseMemory(initial={0: 0xAB, 1: 0xCD})
    assert mem.read_u64(0) == 0xCDAB  # little-endian: bytes 0xAB, 0xCD
    mem.write_u64(100, 1)
    snap = mem.snapshot()
    assert isinstance(snap, dict)
    assert 100 in snap and 101 in snap
    # Reading touches addresses, so they then appear in snapshots.
    mem.read_u64(0)
    snap2 = mem.snapshot()
    assert snap2[0] == 0xAB and snap2[1] == 0xCD


def test_sparse_memory_out_of_bounds_raises():
    mem = SparseMemory(limit=16)
    with pytest.raises(IndexError):
        mem.read_u64(10)  # 10 + 8 > 16
    with pytest.raises(IndexError):
        mem.write_u64(10, 1)
    with pytest.raises(ValueError):
        SparseMemory(limit=0)


# --------------------------------------------------------------------------- TaskGenerator


def _generate_task(gen, level, seed, length=3, tries=15):
    for attempt in range(tries):
        rng = random.Random(seed * 1000 + attempt)
        task = gen.generate(None, rng, level, length)
        if task is not None:
            return task
    return None


def test_task_generator_generate_level_one():
    emu = Emulator()
    gen = TaskGenerator(emu, OPS, CURRICULUM)
    task = _generate_task(gen, 1, 4242)
    assert task is not None
    assert isinstance(task, Task)
    assert task.level == 1
    assert 1 <= task.length <= CURRICULUM[1].max_instructions
    assert task.training and task.secret
    assert task.code


def test_task_generator_generate_all_levels():
    emu = Emulator()
    gen = TaskGenerator(emu, OPS, CURRICULUM)
    for level in range(1, 5):
        task = _generate_task(gen, level, 777 + level)
        assert task is not None, f"level {level} produced no task"
        assert task.level == level


def test_task_generator_deterministic_with_seed():
    emu = Emulator()
    gen = TaskGenerator(emu, OPS, CURRICULUM)
    rng_a = random.Random(12345)
    rng_b = random.Random(12345)
    t1 = gen.generate(None, rng_a, 1, 3)
    t2 = gen.generate(None, rng_b, 1, 3)
    assert t1 is not None and t2 is not None
    assert t1.code == t2.code
    assert t1.training == t2.training


def test_task_generator_empty_ops_returns_none():
    emu = Emulator()
    gen = TaskGenerator(emu, [], CURRICULUM)
    assert gen.generate(None, random.Random(1), 1, 3) is None


# --------------------------------------------------------------------------- BeamSearchSolver


def test_beam_search_solver_returns_solve_result():
    emu = Emulator()
    solver = BeamSearchSolver(emu, OPS, CURRICULUM)
    task = Task(
        level=1, length=1, program=[], code="mov rax, 5",
        training=[_make_training_example({"rax": 3}, {"rax": 5})],
        secret=[_make_training_example({"rax": 9}, {"rax": 5})],
    )
    result = solver.solve(_FakeAsm(), task, WeightTable(), random.Random(1), 1, None, budget=5000)
    assert isinstance(result, SolveResult)
    assert result.solved is True
    assert isinstance(result.program, list)
    assert result.program == ["mov rax, 5"]
    assert isinstance(result.attempts_detail, dict)
    assert isinstance(result.successful_detail, dict)


def test_beam_search_solver_small_budget_bounds_attempts():
    emu = Emulator()
    solver = BeamSearchSolver(emu, OPS, CURRICULUM)
    task = Task(
        level=1, length=1, program=[], code="mov rax, 5",
        training=[_make_training_example({"rax": 3, "rbx": 7}, {"rax": 5, "rbx": 2})],
        secret=[_make_training_example({"rax": 9, "rbx": 1}, {"rax": 5, "rbx": 2})],
    )
    result = solver.solve(_FakeAsm(), task, WeightTable(), random.Random(1), 1, None, budget=1)
    assert isinstance(result, SolveResult)
    assert result.attempts <= 1  # at most one candidate tried within budget


def test_beam_search_solver_timed_out_flag():
    emu = Emulator()
    solver = BeamSearchSolver(emu, OPS, CURRICULUM)
    task = Task(
        level=1, length=1, program=[], code="mov rax, 5",
        training=[_make_training_example({"rax": 3}, {"rax": 5})],
        secret=[_make_training_example({"rax": 9}, {"rax": 5})],
    )
    result = solver.solve(
        _FakeAsm(), task, WeightTable(), random.Random(1), 1, None,
        budget=5000, deadline=time.monotonic() - 1.0,
    )
    assert result.solved is False
    assert result.timed_out is True


def test_beam_search_solver_state_remembers_solution():
    emu = Emulator()
    solver = BeamSearchSolver(emu, OPS, CURRICULUM)
    task = Task(
        level=1, length=1, program=[], code="mov rax, 5",
        training=[_make_training_example({"rax": 3}, {"rax": 5})],
        secret=[_make_training_example({"rax": 9}, {"rax": 5})],
    )
    with tempfile.TemporaryDirectory() as d:
        state = LearningState(Path(d) / "state.json")
        ctx_fine, _ctx_coarse = context_key(task.training, 1)
        state.remember_program([ctx_fine], ["mov rax, 5"])
        result = solver.solve(
            _FakeAsm(), task, WeightTable(), random.Random(1), 1, state,
            budget=5000,
        )
        assert result.solved is True
        assert result.program == ["mov rax, 5"]


# --------------------------------------------------------------------------- AssemblyLearner


def test_assembly_learner_solve_examples():
    with tempfile.TemporaryDirectory() as d:
        state = LearningState(Path(d) / "state.json")
        state.load()
        learner = AssemblyLearner(
            _FakeAsm(), state, CURRICULUM, OPS, Emulator(), random.Random(1)
        )
        result = learner.solve_examples(
            [{"input": {"rax": 3}, "output": {"rax": 5}}],
            [{"input": {"rax": 9}, "output": {"rax": 5}}],
            level=1, budget=5000, timeout_seconds=10.0,
        )
        assert isinstance(result, SolveResult)
        assert result.solved is True
        assert result.program == ["mov rax, 5"]


def test_assembly_learner_solve_examples_validation_errors():
    with tempfile.TemporaryDirectory() as d:
        state = LearningState(Path(d) / "state.json")
        state.load()
        learner = AssemblyLearner(
            _FakeAsm(), state, CURRICULUM, OPS, Emulator(), random.Random(1)
        )
        with pytest.raises(ValueError):
            learner.solve_examples(
                [{"input": {"rax": 1}, "output": {"rax": 2}}],
                [{"input": {"rax": 1}, "output": {"rax": 2}}],
                level=99,
            )
        with pytest.raises(ValueError):
            learner.solve_examples(
                [], [{"input": {"rax": 1}, "output": {"rax": 2}}], level=1
            )
        with pytest.raises(ValueError):
            learner.solve_examples(
                [{"input": {"rax": 1}, "output": {"rax": 2}}],
                [{"input": {"rax": 1}, "output": {"rax": 2}}],
                level=1,
            )


def test_assembly_learner_durum_raporu_structure():
    with tempfile.TemporaryDirectory() as d:
        state = LearningState(Path(d) / "state.json")
        state.load()
        learner = AssemblyLearner(
            _FakeAsm(), state, CURRICULUM, OPS, Emulator(), random.Random(1)
        )
        learner.solve_examples(
            [{"input": {"rax": 3}, "output": {"rax": 5}}],
            [{"input": {"rax": 9}, "output": {"rax": 5}}],
            level=1, budget=5000, timeout_seconds=10.0,
        )
        rapor = learner.durum_raporu()
        assert isinstance(rapor, dict)
        for key in (
            "toplam_gorev", "maks_seviye", "azami_uzunluk",
            "son_ornek_sayisi", "son_cozulen", "son_basari_orani",
            "bilgilendirici_ornek_sayisi", "baglam_sayisi",
        ):
            assert key in rapor


# --------------------------------------------------------------------------- SymbolicFlowPruner


def test_flow_pruner_flow_ops():
    flows = [
        {"id": "F1", "seq": ["MOV RAX, RBX", "ADD RAX, 1"]},
        {"id": "F2", "steps": [{"op": "xor"}, {"op": "shl"}]},
    ]
    pruner = SymbolicFlowPruner(flows)
    assert "MOV" in pruner.flow_ops("F1")
    assert "ADD" in pruner.flow_ops("F1")
    assert pruner.flow_ops("F1") == pruner.flow_ops("F1")
    assert pruner.flow_ops("NO_SUCH_FLOW") == set()


def test_flow_pruner_level_one_and_flag_conflict():
    flows = [{"id": "F1", "seq": ["ADD RAX, RBX"]}]
    pruner = SymbolicFlowPruner(flows)
    # Level 1, normal mode: never prunes.
    pruned, reason = pruner.should_prune(["add rax, rbx"], level=1, mode="normal")
    assert pruned is False and reason is None
    # Complete path with a provable flag contradiction is pruned.
    pruned, reason = pruner.should_prune(
        ["cmp rax, rbx", "jz son", "add rax, 1"],
        level=2, mode="tam", is_complete=True,
        target_flow_id="F1",
        current_flags={"ZF": 1}, expected_flags={"ZF": 0},
    )
    assert pruned is True
    assert reason == "flag_conflict:ZF"


# --------------------------------------------------------------------------- build_flow_tasks


def test_build_flow_tasks_creates_tasks():
    flows = [
        {"id": "F_LOOP", "init": {"RCX": 5}, "end": {"RCX": 0},
         "seq": ["L0:", "ADD RAX, RCX", "DEC RCX", "JNZ L0"]},
        {"name": "F_SWAP", "init": {"RAX": 1}, "end": {"RAX": 2}, "seq": ["MOV RAX, 2"]},
    ]
    tasks = build_flow_tasks(flows)
    assert len(tasks) == 2
    for task in tasks:
        assert "task_id" in task and "source" in task
        assert "flow_id" in task and "level" in task
        assert "init" in task and "target" in task
        assert "reference_seq" in task
    assert tasks[0]["flow_id"] == "F_LOOP"
    assert tasks[1]["flow_id"] == "F_SWAP"


def test_build_flow_tasks_max_tasks_and_empty():
    flows = [{"id": f"F{i}", "init": {}, "end": {}, "seq": []} for i in range(10)]
    limited = build_flow_tasks(flows, max_tasks=3)
    assert len(limited) == 3
    assert build_flow_tasks([]) == []
    assert build_flow_tasks([], max_tasks=5) == []

