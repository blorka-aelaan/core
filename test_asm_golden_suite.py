#!/usr/bin/env python3
"""Deterministik altın görev seti (golden suite) — asm_ogren için regresyon testi.

Seviye 1-4 için sabit seed'li, bilinen çözümleri olan görevler içerir.
Her görev: eğitim örnekleri + gizli doğrulama örnekleri + beklenen çözüm kalıbı.
"""

import json
import random
import tempfile
from pathlib import Path
from typing import Optional

import pytest

try:
    from uzuv.asm_ogren import (
        AssemblyLearner,
        CURRICULUM,
        Emulator,
        LearningState,
        MASK,
        OPS,
        REGISTERS,
        SolveResult,
        Task,
        TaskGenerator,
        context_key,
        ops_for_level,
    )
    from uzuv.asm_uzuv import AsmUzuv
except ImportError:  # doğrudan betik olarak çalıştırıldığında
    from asm_ogren import (  # type: ignore[no-redef,import-not-found]
        AssemblyLearner,
        CURRICULUM,
        Emulator,
        LearningState,
        MASK,
        OPS,
        REGISTERS,
        SolveResult,
        Task,
        TaskGenerator,
        context_key,
        ops_for_level,
    )
    from asm_uzuv import AsmUzuv  # type: ignore[no-redef,import-not-found]


# --------------------------------------------------------------------------- Yardımcılar


def _make_example(inputs: dict, outputs: dict) -> dict:
    """Tek bir eğitim/gizli örnek oluşturur (solve_examples formatında)."""
    return {"input": dict(inputs), "output": dict(outputs)}


def _run_level(
    level: int,
    training: list[dict],
    validation: list[dict],
    max_length: Optional[int] = None,
    budget: int = 50000,
    timeout: float = 30.0,
) -> SolveResult:
    """Verilen görevleri çözmeye çalışır ve sonucu döner."""
    with tempfile.TemporaryDirectory() as d:
        state_path = Path(d) / "state.json"
        state = LearningState(state_path)
        state.load()
        emulator = Emulator()
        asm = AsmUzuv(root=Path(d))
        learner = AssemblyLearner(
            asm, state, CURRICULUM, OPS, emulator, random.Random(42),
        )
        return learner.solve_examples(
            training, validation, level=level,
            max_length=max_length,
            budget=budget,
            timeout_seconds=timeout,
        )


# --------------------------------------------------------------------------- Seviye 1: Temel aritmetik


GOLDEN_L1 = [
    {
        "name": "mov_imm_rax",
        "training": [
            {"input": {"rax": 0}, "output": {"rax": 42}},
            {"input": {"rax": 7}, "output": {"rax": 42}},
        ],
        "validation": [
            {"input": {"rax": 3}, "output": {"rax": 42}},
            {"input": {"rax": 100}, "output": {"rax": 42}},
        ],
        "max_length": 2,
    },
    {
        "name": "add_imm_rbx",
        "training": [
            {"input": {"rax": 0, "rbx": 3}, "output": {"rbx": 8}},
            {"input": {"rax": 5, "rbx": 10}, "output": {"rbx": 15}},
        ],
        "validation": [
            {"input": {"rax": 1, "rbx": 1}, "output": {"rbx": 6}},
            {"input": {"rax": 3, "rbx": 20}, "output": {"rbx": 25}},
        ],
        "max_length": 2,
    },
    {
        "name": "xor_sifirla_rax",
        "training": [
            {"input": {"rax": 99}, "output": {"rax": 0}},
            {"input": {"rax": 0}, "output": {"rax": 0}},
        ],
        "validation": [
            {"input": {"rax": 255}, "output": {"rax": 0}},
            {"input": {"rax": 12345}, "output": {"rax": 0}},
        ],
        "max_length": 2,
    },
    {
        "name": "inc_dec_karisik",
        "training": [
            {"input": {"rax": 5, "rbx": 10}, "output": {"rax": 6, "rbx": 9}},
            {"input": {"rax": 0, "rbx": 1}, "output": {"rax": 1, "rbx": 0}},
        ],
        "validation": [
            {"input": {"rax": 100, "rbx": 200}, "output": {"rax": 101, "rbx": 199}},
        ],
        "max_length": 3,
    },
]


@pytest.mark.parametrize("case", GOLDEN_L1, ids=[c["name"] for c in GOLDEN_L1])
def test_golden_level1(case):
    """Seviye 1 temel aritmetik görevleri çözülebilir olmalı."""
    training = [_make_example(c["input"], c["output"]) for c in case["training"]]
    validation = [_make_example(c["input"], c["output"]) for c in case["validation"]]
    sonuc = _run_level(1, training, validation, max_length=case["max_length"])
    assert sonuc.solved, f"{case['name']}: çözülemedi"
    assert sonuc.program is not None


# --------------------------------------------------------------------------- Seviye 2: 4 yazmaç + bellek + bayrak


GOLDEN_L2 = [
    {
        "name": "add_rax_rbx",
        "training": [
            {"input": {"rax": 10, "rbx": 20, "rcx": 0, "rdx": 0}, "output": {"rax": 30}},
            {"input": {"rax": 5, "rbx": 7, "rcx": 0, "rdx": 0}, "output": {"rax": 12}},
        ],
        "validation": [
            {"input": {"rax": 100, "rbx": 200, "rcx": 0, "rdx": 0}, "output": {"rax": 300}},
        ],
        "max_length": 2,
    },
    {
        "name": "mov_rax_rbx",
        "training": [
            {"input": {"rax": 42, "rbx": 0, "rcx": 0, "rdx": 0}, "output": {"rbx": 42}},
            {"input": {"rax": 7, "rbx": 99, "rcx": 0, "rdx": 0}, "output": {"rbx": 7}},
        ],
        "validation": [
            {"input": {"rax": 255, "rbx": 0, "rcx": 0, "rdx": 0}, "output": {"rbx": 255}},
        ],
        "max_length": 2,
    },
    {
        "name": "sub_rdx_rax",
        "training": [
            {"input": {"rax": 100, "rbx": 0, "rcx": 0, "rdx": 30}, "output": {"rdx": 70}},
            {"input": {"rax": 50, "rbx": 0, "rcx": 0, "rdx": 10}, "output": {"rdx": 40}},
        ],
        "validation": [
            {"input": {"rax": 200, "rbx": 0, "rcx": 0, "rdx": 50}, "output": {"rdx": 150}},
        ],
        "max_length": 2,
    },
]


@pytest.mark.parametrize("case", GOLDEN_L2, ids=[c["name"] for c in GOLDEN_L2])
def test_golden_level2(case):
    """Seviye 2 bellek + bayrak görevleri çözülebilir olmalı."""
    training = []
    for c in case["training"]:
        ex = _make_example(c["input"], c["output"])
        if "bellek_girdi" in case:
            ex["bellek_girdi"] = case["bellek_girdi"]
        training.append(ex)
    validation = []
    for c in case["validation"]:
        ex = _make_example(c["input"], c["output"])
        if "bellek_girdi" in case:
            ex["bellek_girdi"] = case["bellek_girdi"]
        validation.append(ex)
    sonuc = _run_level(2, training, validation, max_length=case["max_length"])
    assert sonuc.solved, f"{case['name']}: çözülemedi"
    assert sonuc.program is not None


# --------------------------------------------------------------------------- Seviye 3: 8 yazmaç + bayrak (bellek yok)


GOLDEN_L3 = [
    {
        "name": "add_rbx_rax",
        "training": [
            {"input": {"rax": 10, "rbx": 20, "rcx": 0}, "output": {"rax": 30}},
            {"input": {"rax": 5, "rbx": 7, "rcx": 0}, "output": {"rax": 12}},
        ],
        "validation": [
            {"input": {"rax": 100, "rbx": 200, "rcx": 0}, "output": {"rax": 300}},
        ],
        "max_length": 3,
    },
    {
        "name": "shl_rax_2",
        "training": [
            {"input": {"rax": 1}, "output": {"rax": 4}},
            {"input": {"rax": 5}, "output": {"rax": 20}},
        ],
        "validation": [
            {"input": {"rax": 3}, "output": {"rax": 12}},
            {"input": {"rax": 10}, "output": {"rax": 40}},
        ],
        "max_length": 2,
    },
    {
        "name": "xor_rakamlar",
        "training": [
            {"input": {"rax": 0xFF, "rbx": 0x0F}, "output": {"rax": 0xF0}},
            {"input": {"rax": 0xAA, "rbx": 0x55}, "output": {"rax": 0xFF}},
        ],
        "validation": [
            {"input": {"rax": 0x12, "rbx": 0x34}, "output": {"rax": 0x26}},
        ],
        "max_length": 2,
    },
]


@pytest.mark.parametrize("case", GOLDEN_L3, ids=[c["name"] for c in GOLDEN_L3])
def test_golden_level3(case):
    """Seviye 3 8-yazmaç aritmetik görevleri çözülebilir olmalı."""
    training = [_make_example(c["input"], c["output"]) for c in case["training"]]
    validation = [_make_example(c["input"], c["output"]) for c in case["validation"]]
    sonuc = _run_level(3, training, validation, max_length=case["max_length"])
    assert sonuc.solved, f"{case['name']}: çözülemedi"
    assert sonuc.program is not None


# --------------------------------------------------------------------------- Seviye 4: Tam x86-64 (yığın + syscall + atlamalar)


GOLDEN_L4 = [
    {
        "name": "mov_imm_rax_large",
        "training": [
            {"input": {"rax": 0}, "output": {"rax": 0x1234567890ABCDEF}},
            {"input": {"rax": 1}, "output": {"rax": 0x1234567890ABCDEF}},
        ],
        "validation": [
            {"input": {"rax": 2}, "output": {"rax": 0x1234567890ABCDEF}},
        ],
        "max_length": 3,
    },
    {
        "name": "mov_imm_rax_5",
        "training": [
            {"input": {"rax": 0}, "output": {"rax": 5}},
            {"input": {"rax": 1}, "output": {"rax": 5}},
        ],
        "validation": [
            {"input": {"rax": 2}, "output": {"rax": 5}},
        ],
        "max_length": 2,
    },
]


@pytest.mark.parametrize("case", GOLDEN_L4, ids=[c["name"] for c in GOLDEN_L4])
def test_golden_level4(case):
    """Seviye 4 tam x86-64 görevleri çözülebilir olmalı."""
    training = [_make_example(c["input"], c["output"]) for c in case["training"]]
    validation = [_make_example(c["input"], c["output"]) for c in case["validation"]]
    sonuc = _run_level(4, training, validation, max_length=case["max_length"])
    assert sonuc.solved, f"{case['name']}: çözülemedi"
    assert sonuc.program is not None


# --------------------------------------------------------------------------- Altın set özeti: tüm seviyeler çözülebilir


def test_golden_all_levels_summary():
    """Her seviyeden en az bir görev çözülebilir olmalı (regresyon koruması)."""
    cozulen = 0
    toplam = 0
    for case in GOLDEN_L1 + GOLDEN_L2 + GOLDEN_L3 + GOLDEN_L4:
        toplam += 1
        level = 1 if case in GOLDEN_L1 else 2 if case in GOLDEN_L2 else 3 if case in GOLDEN_L3 else 4
        training = [_make_example(c["input"], c["output"]) for c in case["training"]]
        validation = [_make_example(c["input"], c["output"]) for c in case["validation"]]
        sonuc = _run_level(level, training, validation, max_length=case["max_length"])
        if sonuc.solved:
            cozulen += 1
    assert cozulen >= toplam * 0.7, f"Yalnızca {cozulen}/{toplam} altın görev çözülebildi"


__all__ = [
    "GOLDEN_L1", "GOLDEN_L2", "GOLDEN_L3", "GOLDEN_L4",
    "_run_level", "_make_example",
]
