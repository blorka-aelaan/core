#!/usr/bin/env python3
"""Tests for solving user-provided ASM input/output examples."""

import contextlib
import io
import json
import random
import tempfile
import time
from pathlib import Path

from uzuv.asm_ogren import (
    AssemblyLearner,
    BeamSearchSolver,
    CURRICULUM,
    Emulator,
    LearningState,
    MAX_MEMORY_BYTES,
    OPS,
    SolveResult,
    SymbolicFlowPruner,
    Task,
    TaskGenerator,
    WeightTable,
    _normalize_memory_mapping,
    context_key,
    main,
)
from uzuv.asm_uzuv import AsmUzuv
from uzuv.esdeger_genel import Problem


with tempfile.TemporaryDirectory() as temp_dir:
    root = Path(temp_dir)
    asm = AsmUzuv(root=root)
    state = LearningState(root / "uzuv" / "asm_ogren.json")
    learner = AssemblyLearner(
        asm, state, CURRICULUM, OPS, Emulator(), random.Random(7)
    )
    initial_stats = dict(asm.istatistikler)
    initial_programs = dict(asm.bilinen_programlar)

    result = learner.solve_examples(
        training=[
            {"input": {"rax": 2}, "output": {"rax": 3}},
            {"input": {"rax": 7}, "output": {"rax": 8}},
        ],
        validation=[
            {"input": {"rax": 20}, "output": {"rax": 21}},
        ],
        max_length=1,
        budget=1000,
    )
    assert result.solved, result
    assert result.program and len(result.program) == 1

    emulator = Emulator()
    cmp_op = next(op for op in OPS if op[1] == "cmp rax, rbx")
    generator = TaskGenerator(emulator, [cmp_op], CURRICULUM)
    task = generator.generate(
        asm, random.Random(13), level=2, length=1, max_attempts=1
    )
    assert task is not None
    assert len(task.training) == 6
    assert len(task.secret) == 4
    train_inputs = {
        tuple(row[register] for register in CURRICULUM[2].registers)
        for row in task.training
    }
    validation_inputs = {
        tuple(row[register] for register in CURRICULUM[2].registers)
        for row in task.secret
    }
    assert train_inputs.isdisjoint(validation_inputs)
    assert all({"ZF", "CF", "OF"}.issubset(row["cikti"]) for row in task.training)

    cmp_equal = emulator.run(
        [cmp_op], {"rax": 5, "rbx": 5}, include_flags=True
    )
    cmp_below = emulator.run(
        [cmp_op], {"rax": 3, "rbx": 5}, include_flags=True
    )
    assert cmp_equal is not None
    assert cmp_equal["ZF"] == 1 and cmp_equal["CF"] == 0
    assert cmp_below is not None
    assert cmp_below["ZF"] == 0 and cmp_below["CF"] == 1

    memory_initial = {
        address: (address * 17 + 3) & 255
        for address in range(8, 16)
    }
    write_imm = next(op for op in OPS if op[1] == "mov [rax], 5")
    read_mem = next(op for op in OPS if op[1] == "mov rbx, [rax]")
    memory_program = [write_imm, read_mem]
    memory_prediction = emulator.run(
        memory_program,
        {"rax": 8, "rbx": 0, "rcx": 0, "rdx": 0},
        initial_memory=memory_initial,
        include_memory=True,
    )
    expected_memory = {
        address: value for address, value in memory_initial.items()
    }
    expected_memory.update({address: 0 for address in range(8, 16)})
    expected_memory[8] = 5
    assert memory_prediction is not None
    assert memory_prediction["rbx"] == 5
    assert memory_prediction["bellek"] == expected_memory
    assert emulator.run(
        [write_imm],
        {"rax": MAX_MEMORY_BYTES - 4},
        initial_memory=memory_initial,
    ) is None

    memory_result = asm._calistir(
        "mov [rax], 5\nmov rbx, [rax]",
        {"rax": 8},
        memory_initial,
        range(8, 16),
    )
    assert memory_result["tamam"], memory_result
    assert memory_result["yazmac"]["rbx"] == 5
    assert memory_result["bellek"] == expected_memory
    boundary_result = asm._calistir(
        "mov [rax], 5",
        {"rax": MAX_MEMORY_BYTES - 8},
        {MAX_MEMORY_BYTES - 8: 0},
        range(MAX_MEMORY_BYTES - 8, MAX_MEMORY_BYTES),
    )
    assert boundary_result["tamam"], boundary_result
    assert boundary_result["bellek"] == {
        MAX_MEMORY_BYTES - 8: 5,
        **{address: 0 for address in range(MAX_MEMORY_BYTES - 7, MAX_MEMORY_BYTES)},
    }
    outside_result = asm._calistir(
        "mov [rax], 5", {"rax": MAX_MEMORY_BYTES - 4}
    )
    assert not outside_result["tamam"]

    state = LearningState(root / "uzuv" / "asm_ogren.json")
    solver = BeamSearchSolver(emulator, [cmp_op], CURRICULUM)
    solved = solver.solve(
        asm, task, state.weights, random.Random(13), 2, state,
        record_to_brain=False, max_length=1,
    )
    assert solved.solved and solved.program == ["cmp rax, rbx"], solved
    assert solved.attempts_detail.get("cmp:rr", 0) > 0
    assert state.programs

    reused = solver.solve(
        asm, task, state.weights, random.Random(13), 2, state,
        record_to_brain=False, max_length=1,
    )
    assert reused.solved and reused.program == solved.program
    expired = solver.solve(
        asm, task, state.weights, random.Random(13), 2, state,
        record_to_brain=False, max_length=1, deadline=time.monotonic() - 1,
    )
    assert expired.timed_out and expired.attempts == 0

    state.save()
    restored_state = LearningState(state.path)
    restored_state.load()
    assert restored_state.programs == state.programs

    wide_root = root / "wide"
    wide_root.mkdir()
    wide_state = LearningState(wide_root / "asm_ogren.json")
    for index in range(600):
        context = f"context-{index}"
        wide_state.failures[context] = {(f"failure-{index}",)}
        wide_state.primitives[context] = [f"primitive-{index}"]
        wide_state.programs[context] = [[f"program-{index}"]]
    wide_state.save()
    restored_wide_state = LearningState(wide_state.path)
    restored_wide_state.load()
    assert len(restored_wide_state.failures) == 600
    assert len(restored_wide_state.primitives) == 600
    assert len(restored_wide_state.programs) == 600

    flow_id = "flow-add"
    flow_spec = {
        "flow_id": flow_id,
        "reference_seq": ["add rax, 1"],
        "init": {"rax": 0},
        "target": {"rax": 1},
    }
    flow_generator = TaskGenerator(emulator, OPS, CURRICULUM)
    flow_task = flow_generator._flow_task_to_task(
        flow_spec,
        [op for op in OPS if op[1] == "add rax, 1"],
        CURRICULUM[2].registers,
        level=2,
    )
    assert flow_task is not None
    assert flow_task.flow_id == flow_id and flow_task.level == 2

    flow_pruner = SymbolicFlowPruner([
        {"id": flow_id, "seq": ["add rax, 1", "add rbx, 2"]},
    ])
    assert flow_pruner.flow_ops(flow_id) == {"ADD"}
    assert flow_pruner.should_prune(
        ["xor rax, rax", "sub rbx, 1"],
        level=2,
        target_flow_id=flow_id,
    ) == (False, None)
    flag_mismatch = {
        "level": 2,
        "current_flags": {"ZF": 0},
        "expected_flags": {"ZF": 1},
    }
    assert flow_pruner.should_prune(
        ["cmp rax, 1", "xor rbx, rbx", "or rcx, rcx"],
        **flag_mismatch,
    ) == (False, None)
    assert flow_pruner.should_prune(
        ["cmp rax, 1", "xor rbx, rbx", "or rcx, rcx"],
        is_complete=True,
        **flag_mismatch,
    ) == (True, "flag_conflict:ZF")

    memory_task = Task(
        level=4,
        length=1,
        program=[],
        code="memory-ops",
        training=[{"rax": 0, "cikti": {"rax": 0}}],
        secret=[],
    )
    register_phase = Problem(memory_task, bellek_ops_dahil=False)
    memory_phase = Problem(memory_task, bellek_ops_dahil=True)
    memory_codes = {
        "mov [rax], 5",
        "mov rax, [rbx]",
        "mov [rax], rbx",
        "add rax, [rbx]",
    }
    register_codes = {code for _prefix, code, _fn in register_phase.ops}
    memory_ops_by_code = {
        code: (fn, is_memory)
        for (_prefix, code, fn), is_memory in zip(
            memory_phase.ops, memory_phase.mem_op
        )
    }
    assert memory_codes.isdisjoint(register_codes)
    assert all(memory_ops_by_code[code][1] for code in memory_codes)
    for code in memory_codes:
        fn, is_memory = memory_ops_by_code[code]
        assert memory_phase.uygula_hizli(fn, is_memory, memory_phase.sig0) is not None
    assert any(code.startswith("lea ") for _prefix, code, _fn in register_phase.ops)

    bfs_error_root = root / "bfs-error"
    bfs_error_root.mkdir()
    bfs_error_learner = AssemblyLearner(
        asm,
        LearningState(bfs_error_root / "state.json"),
        CURRICULUM,
        OPS,
        emulator,
        random.Random(8),
    )

    class _OneBfsErrorTask:
        def generate(self, *_args, **_kwargs):
            return Task(
                level=1,
                length=1,
                program=[],
                code="bfs-error",
                training=[
                    {"rax": 1, "cikti": {"rax": 2}},
                    {"rax": 3, "cikti": {"rax": 4}},
                ],
                secret=[{"rax": 5, "cikti": {"rax": 6}}],
            )

    class _BfsTypeErrorSolver:
        def solve_bfs(self, *_args, **_kwargs):
            raise TypeError("internal BFS failure")

        def solve(self, *_args, **_kwargs):
            raise AssertionError("BFS TypeError must not fall through to beam")

    setattr(bfs_error_learner, "generator", _OneBfsErrorTask())
    setattr(bfs_error_learner, "solver", _BfsTypeErrorSolver())
    try:
        bfs_error_learner.run(
            0.001, solution_path=bfs_error_root / "solutions.jsonl"
        )
    except TypeError as error:
        assert str(error) == "internal BFS failure"
    else:
        raise AssertionError("an internal BFS TypeError was swallowed")

    bfs_state = LearningState(root / "bfs-state.json")
    bfs_learner = AssemblyLearner(
        asm, bfs_state, CURRICULUM, OPS, emulator, random.Random(5)
    )
    bfs_task = Task(
        level=1,
        length=1,
        program=[],
        code="bfs-cache",
        training=[
            {"rax": 1, "cikti": {"rax": 2}},
            {"rax": 3, "cikti": {"rax": 4}},
        ],
        secret=[{"rax": 9, "cikti": {"rax": 10}}],
    )
    bfs_learner._bfs_cozumunu_kaydet(
        bfs_task,
        1,
        1,
        SolveResult(
            solved=True,
            program=["add rax, 1"],
            attempts=1,
            emulator_mismatch=0,
            attempts_detail={},
            successful_detail={},
            kaynak="bfs",
        ),
    )
    bfs_fine, bfs_coarse = context_key(bfs_task.training, 1)
    for context in (bfs_fine, bfs_coarse):
        assert ["add rax, 1"] in bfs_state.programs[context]
        assert "add rax, 1" in bfs_state.primitives[context]

    model_state = LearningState(root / "asm-model-state.json")
    model_learner = AssemblyLearner(
        asm, model_state, CURRICULUM, OPS, emulator, random.Random(6)
    )
    for index in range(5):
        features = [0.0] * 48
        features[index] = 1.0
        model_learner.bfs_cozum_kayitlari.append(
            (features, ["add rax, 1"], 1, 1)
        )
    model_learner._ogretim_modelini_egit()
    assert model_learner.ogretim_modeli is not None
    assert model_learner.ogretim_modeli.tahmin_et(
        [1.0] + [0.0] * 47, top_k=1
    )[0][0] == "add:ri"
    restored_model_learner = AssemblyLearner(
        asm, model_state, CURRICULUM, OPS, emulator, random.Random(7)
    )
    assert restored_model_learner.ogretim_modeli is not None
    assert restored_model_learner.ogretim_modeli.tahmin_et(
        [1.0] + [0.0] * 47, top_k=1
    )[0][0] == "add:ri"

    coarse_training = [
        {"rax": 1, "cikti": {"rax": 2}},
        {"rax": 3, "cikti": {"rax": 4}},
    ]
    fine_different_training = [
        {"rax": 1, "rbx": 0, "cikti": {"rax": 2, "rbx": 0}},
        {"rax": 3, "rbx": 0, "cikti": {"rax": 4, "rbx": 0}},
    ]
    fine_old, coarse_old = context_key(coarse_training, 1)
    fine_new, coarse_new = context_key(fine_different_training, 1)
    assert fine_old != fine_new
    assert coarse_old == coarse_new
    coarse_task = Task(
        level=1, length=1, program=[], code="coarse-reuse",
        training=fine_different_training,
        secret=[
            {"rax": 9, "rbx": 0, "cikti": {"rax": 10, "rbx": 0}},
        ],
    )
    coarse_solver = BeamSearchSolver(emulator, OPS, CURRICULUM)
    coarse_program_state = LearningState(root / "coarse-program.json")
    coarse_program_state.programs[coarse_old] = [["add rax, 1"]]
    coarse_program_result = coarse_solver.solve(
        asm, coarse_task, coarse_program_state.weights, random.Random(1), 1,
        coarse_program_state, record_to_brain=False, max_length=1,
    )
    assert coarse_program_result.solved
    assert coarse_program_result.attempts == 1
    assert ["add rax, 1"] in coarse_program_state.programs[fine_new]

    mismatched_coarse_state = LearningState(root / "coarse-mismatch.json")
    mismatched_coarse_state.programs[coarse_old] = [["add rax, 2"]]
    mismatched_coarse_result = coarse_solver.solve(
        asm, coarse_task, mismatched_coarse_state.weights, random.Random(1), 1,
        mismatched_coarse_state, record_to_brain=False, max_length=1,
    )
    assert mismatched_coarse_result.solved
    assert mismatched_coarse_result.program == ["add rax, 1"]

    coarse_primitive_state = LearningState(root / "coarse-primitive.json")
    coarse_primitive_state.primitives[coarse_old] = ["add rax, 1"]
    coarse_primitive_result = coarse_solver.solve(
        asm, coarse_task, coarse_primitive_state.weights, random.Random(1), 1,
        coarse_primitive_state, record_to_brain=False, max_length=1,
    )
    assert coarse_primitive_result.solved
    assert coarse_primitive_result.attempts == 1
    assert "add rax, 1" in coarse_primitive_state.primitives[fine_new]

    memory_ops = [op for op in OPS if op[1] == "mov [rax], 5"]
    memory_generator = TaskGenerator(emulator, memory_ops, CURRICULUM)
    memory_task = memory_generator.generate(
        asm, random.Random(17), level=4, length=1, max_attempts=1
    )
    assert memory_task is not None
    assert "bellek" in memory_task.training[0]["cikti"]
    memory_solver = BeamSearchSolver(emulator, memory_ops, CURRICULUM)
    memory_solved = memory_solver.solve(
        asm, memory_task, {}, random.Random(17), 4, None,
        record_to_brain=False, max_length=1,
    )
    assert memory_solved.solved, memory_solved

    feedback_root = root / "feedback"
    feedback_root.mkdir()
    feedback_state = LearningState(feedback_root / "asm_ogren.json")
    feedback_training = [
        {"rax": 2, "rbx": 0, "cikti": {"rax": 3, "rbx": 0}},
        {"rax": 7, "rbx": 0, "cikti": {"rax": 8, "rbx": 0}},
    ]
    feedback_task = Task(
        level=1, length=1,
        program=[next(op for op in OPS if op[1] == "sub rax, 1")],
        code="sub rax, 1", training=feedback_training, secret=[],
    )

    weight_table = WeightTable()
    weight_table.record_attempts(
        "ctx", {"add:ri": (1, 1), "sub:ri": (0, 4)}
    )
    weight_scores = weight_table.weights(
        "ctx", ["add:ri", "sub:ri", "mov:ri"]
    )
    assert weight_table.records["ctx"]["add:ri"] == [1, 1]
    assert weight_table.records["ctx"]["sub:ri"] == [0, 4]
    assert weight_scores["add:ri"] > weight_scores["mov:ri"]
    assert weight_scores["mov:ri"] > weight_scores["sub:ri"]
    legacy_weights = WeightTable(records={"ctx": {"add:ri": [5, 0]}})
    assert legacy_weights.weights("ctx", ["add:ri"])["add:ri"] == WeightTable.NOTR
    legacy_weights.record_attempts("ctx", {"add:ri": (1, 1)})
    assert legacy_weights.records["ctx"]["add:ri"] == [1, 1]

    legacy_fine = "v2:r[rax]:f[]:000"
    level_fine = "v2:l2:r[rax]:f[]:000"
    legacy_context_weights = WeightTable(records={
        level_fine: {"add:ri": [1, 2], "sub:ri": [1, 2]},
        legacy_fine: {"add:ri": [8, 10], "sub:ri": [0, 10]},
    })
    recovered_weights = legacy_context_weights.weights(
        level_fine, ["add:ri", "sub:ri"], "v4:L2:+"
    )
    assert recovered_weights["add:ri"] > recovered_weights["sub:ri"]

    legacy_context_weights.records[level_fine] = {
        "add:ri": [0, 10], "sub:ri": [8, 10],
    }
    current_weights = legacy_context_weights.weights(
        level_fine, ["add:ri", "sub:ri"], "v4:L2:+"
    )
    assert current_weights["sub:ri"] > current_weights["add:ri"]

    class _OneTaskGenerator:
        def generate(self, *_args, **_kwargs):
            return feedback_task

    class _FeedbackSolver:
        def __init__(self):
            self.deadlines = []

        def solve(self, *_args, deadline=None, **_kwargs):
            self.deadlines.append(deadline)
            assert deadline is not None
            time.sleep(max(0.0, deadline - time.monotonic() + 0.01))
            return SolveResult(
                solved=True, program=["add rax, 1"], attempts=5,
                emulator_mismatch=0, attempts_detail={"add:ri": 3, "sub:ri": 2},
                successful_detail={"add:ri": 3, "sub:ri": 2},
            )

    feedback_solver = _FeedbackSolver()
    feedback_learner = AssemblyLearner(
        asm, feedback_state, CURRICULUM, OPS, emulator,
        random.Random(3),
    )
    setattr(feedback_learner, "generator", _OneTaskGenerator())
    setattr(feedback_learner, "solver", feedback_solver)
    feedback_learner.run(
        0.001, solution_path=feedback_root / "solutions.jsonl"
    )
    feedback_fine, feedback_coarse = context_key(feedback_training, 1)
    for ctx in (feedback_fine, feedback_coarse):
        assert feedback_state.weights.records[ctx]["add:ri"] == [1, 1]
        assert feedback_state.weights.records[ctx]["sub:ri"] == [0, 1]
    print("ASM solver feedback test: OK")
    assert len(feedback_solver.deadlines) == 1
    assert feedback_solver.deadlines[0] is not None

    rejected = learner.solve_examples(
        training=[
            {"input": {"rax": 2}, "output": {"rax": 3}},
        ],
        validation=[
            {"input": {"rax": 20}, "output": {"rax": 22}},
        ],
        max_length=1,
        budget=1000,
    )
    assert not rejected.solved, "a program that failed held-out validation was accepted"

    try:
        learner.solve_examples(
            training=[
                {"input": {"rax": 2}, "output": {"rax": 3}},
            ],
            validation=[
                {"input": {"rax": 2}, "output": {"rax": 3}},
            ],
            max_length=1,
        )
    except ValueError as error:
        assert "separate" in str(error)
    else:
        raise AssertionError("overlapping validation input was accepted")

    try:
        learner.solve_examples(
            training=[{"input": {"rax": True}, "output": {"rax": 1}}],
            validation=[{"input": {"rax": 2}, "output": {"rax": 3}}],
        )
    except ValueError as error:
        assert "integer" in str(error)
    else:
        raise AssertionError("boolean register value was accepted")

    assert _normalize_memory_mapping(
        {"8": 5, 9: 0}, "memory"
    ) == {8: 5, 9: 0}
    for bad_memory in (
        {True: 1},
        {-1: 1},
        {8.0: 1},
        {"8": True},
        {"8": 1.5},
        {"8": 256},
        {MAX_MEMORY_BYTES: 0},
        {8: 0, "8": 1},
    ):
        try:
            _normalize_memory_mapping(bad_memory, "memory")
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid memory example was accepted: {bad_memory!r}")

    for field, bad_memory in (
        ("bellek_girdi", []),
        ("bellek_girdi", {"8": True}),
        ("bellek_girdi", {MAX_MEMORY_BYTES: 0}),
        ("bellek", []),
        ("bellek", {"8": 256}),
        ("bellek", {"8": 1.5}),
    ):
        row = {
            "input": {"rax": 1},
            "output": {"rax": 1},
            field: bad_memory,
        }
        try:
            learner.solve_examples(
                training=[row],
                validation=[
                    {"input": {"rax": 2}, "output": {"rax": 2}},
                ],
                max_length=1,
            )
        except ValueError as error:
            assert field in str(error)
        else:
            raise AssertionError(f"invalid {field} was accepted: {bad_memory!r}")

    cli_root = root / "cli"
    cli_root.mkdir(exist_ok=True)
    task_path = root / "task.json"
    task_path.write_text(json.dumps({
        "training": [
            {"input": {"rax": 3}, "output": {"rax": 4}},
            {"input": {"rax": 8}, "output": {"rax": 9}},
        ],
        "validation": [
            {"input": {"rax": 30}, "output": {"rax": 31}},
        ],
    }), encoding="utf-8")
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        exit_code = main([
            "--coz-json", str(task_path),
            "--kok", str(cli_root),
            "--azami-komut", "1",
        ])
    assert exit_code == 0
    assert json.loads(output.getvalue())["cozuldu"] is True
    invalid_task_path = root / "invalid-task.json"
    invalid_task_path.write_text(json.dumps({"training": []}), encoding="utf-8")
    with contextlib.redirect_stderr(io.StringIO()):
        invalid_exit_code = main([
            "--coz-json", str(invalid_task_path),
            "--kok", str(cli_root),
        ])
    assert invalid_exit_code == 2

    # --rapor testi: raporlama modu çökmemeli ve çıkış kodu 0 döndürmeli
    cli_root = root / "cli"
    cli_root.mkdir(exist_ok=True)
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        rapor_exit = main(["--rapor", "--kok", str(cli_root)])
    assert rapor_exit == 0
    rapor_cikti = output.getvalue()
    assert "öğrenilen kalıp sayısı:" in rapor_cikti
    assert "ASM Uzuv Raporu" in rapor_cikti or "öğrenilen kalıp sayısı:" in rapor_cikti

    # --kiyas testi: küçük bir karşılaştırma; çıkış kodu 0 döndürmeli
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        kiyas_exit = main(["--kiyas", "3", "--kok", str(cli_root)])
    assert kiyas_exit == 0

print("ASM example solver tests: ALL PASSED")
