#!/usr/bin/env python3
"""uzuv/esdeger_genel.py'nin BeamSearchSolver entegrasyon testleri.

Kapsam:
- coz_genel'in dondurdugu sozlukte beklenen anahtarlar
- Problem class baslatilmasi
- BeamSearchSolver.solve_esdeger entegrasyonu (asm mock'li ve gercek makine)
- ESDEGER_ON_ASAMA / ESDEGER_MAKS_SEVIYE ortam degiskenleriyle devre disi birakma

Calistirma (core/ dizininden):  pytest test_esdeger_genel_entegre.py
"""
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

try:
    from uzuv.asm_ogren import (  # noqa: E402
        AsmUzuv,
        AssemblyLearner,
        BeamSearchSolver,
        CURRICULUM,
        Emulator,
        LearningState,
        OPS,
        OP,
        SolveResult,
        TaskGenerator,
        ops_for_level,
    )
    from uzuv.esdeger_genel import coz_genel, Problem  # noqa: E402
except ImportError:  # pragma: no cover - dogrudan betik olarak calistirildiginda
    _BU = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(_BU, "uzuv"))
    import asm_ogren as _ao  # noqa: E402
    import esdeger_genel as _eg  # noqa: E402
    AsmUzuv = _ao.AsmUzuv
    AssemblyLearner = _ao.AssemblyLearner
    BeamSearchSolver = _ao.BeamSearchSolver
    CURRICULUM = _ao.CURRICULUM
    Emulator = _ao.Emulator
    LearningState = _ao.LearningState
    OPS = _ao.OPS
    OP = _ao.OP
    SolveResult = _ao.SolveResult
    TaskGenerator = _ao.TaskGenerator
    ops_for_level = _ao.ops_for_level
    coz_genel = _eg.coz_genel
    Problem = _eg.Problem


def _uret(n, seviye, uzunluk, tohum):
    """Deterministik (fixed seed) gorev uretici; tempfile ile izole."""
    rng = random.Random(tohum)
    emu = Emulator()
    asm = AsmUzuv(root=Path(tempfile.mkdtemp(prefix="esdeger_ent_")))
    gen = TaskGenerator(emu, OPS, CURRICULUM)
    out = []
    while len(out) < n:
        t = gen.generate(asm, rng, seviye, uzunluk)
        if t is not None:
            out.append(t)
    return out


class _FakeAsm:
    """tahmin_dene her zaman onaylayan, kod uretme yapmayan asm takidi."""

    def __init__(self):
        self.kaydedildi = False

    def tahmin_dene(self, kod, tahmin, baslangic=None, baslangic_bellek=None):
        return {"dogru": True, "fark": {}, "surpriz": 0.0, "sonuc": {}}

    def _calistir(self, kod, baslangic=None, baslangic_bellek=None, bellek_adresleri=None):
        return {"tamam": True}

    def program_kaydet(self, *args, **kwargs):
        self.kaydedildi = True


# --------------------------------------------------------------------------- coz_genel sozluk yapisi


def test_coz_genel_dondurulen_sozluk_beklenen_anahtarlara_sahip():
    t = _uret(1, 1, 2, 7)[0]
    r = coz_genel(t, maks_derinlik=2, zaman_siniri=10)
    assert isinstance(r, dict)
    for anahtar in ("program", "derinlik", "faz", "katman_boyut", "degerlendirme",
                    "sure", "sahte", "zaman_asimi"):
        assert anahtar in r, anahtar


def test_coz_genel_program_none_olabilir():
    t = _uret(1, 1, 2, 99)[0]
    r = coz_genel(t, maks_derinlik=1, zaman_siniri=5, kabul=lambda p: False)
    assert isinstance(r, dict)
    assert r["program"] is None or isinstance(r["program"], list)


# --------------------------------------------------------------------------- Problem baslatma


def test_problem_baslatilir_kayit_ve_stride_tutarlidir():
    t = _uret(1, 2, 3, 5)[0]
    reg = tuple(r for r in CURRICULUM[2].registers if r != "rsp")
    pr = Problem(t, bellek_ops_dahil=True)
    assert pr.kayit == reg
    assert pr.R == len(reg)
    assert isinstance(pr.sig0, tuple)
    assert pr.ops
    expected_stride = pr.R + pr.F + (2 if pr.bellek_izle else 0)
    assert pr.stride == expected_stride
    assert len(pr.sig0) == pr.N * pr.stride


def test_problem_belleksiz_seviyede_bellek_islemleri_dahil_degil():
    adaylar = _uret(10, 2, 2, 3)
    t = next(t for t in adaylar
             if not any("bellek" in e["cikti"] or e.get("bellek_girdi")
                        for e in t.training))
    pr = Problem(t, bellek_ops_dahil=False)
    assert not pr.bellek_izle
    assert all("[" not in o[1] or o[1].startswith("lea ") for o in pr.ops)


# --------------------------------------------------------------------------- solve_esdeger entegrasyonu


def _solver_ve_gorev(tohum=11):
    t = _uret(1, 1, 2, tohum)[0]
    solver = BeamSearchSolver(Emulator(), OPS, CURRICULUM)
    return solver, t


def test_solve_esdeger_cozum_bulunca_kaynak_esdeger(monkeypatch):
    solver, t = _solver_ve_gorev()
    fake_asm = _FakeAsm()
    ops = ops_for_level(1, OPS, CURRICULUM)
    secilen = ops[0]
    program = [secilen]

    def fake_coz(task, maks_derinlik=3, zaman_siniri=60.0, kabul=None):
        return {"program": program, "derinlik": 1, "faz": "yazmaç",
                "katman_boyut": [1, 1], "degerlendirme": 4,
                "sure": 0.1, "sahte": 0, "zaman_asimi": False}

    monkeypatch.setattr(sys.modules["uzuv.asm_ogren"].esdeger_genel, "coz_genel",
                        fake_coz)
    monkeypatch.setattr(solver, "_verify_real_all", lambda *a, **k: True)
    monkeypatch.setattr(solver, "_verify_independent", lambda *a, **k: True)

    res = solver.solve_esdeger(fake_asm, t, 1, record_to_brain=True)
    assert res is not None
    assert isinstance(res, SolveResult)
    assert res.solved is True
    assert res.kaynak == "esdeger"
    assert res.program == [secilen[1]]
    assert fake_asm.kaydedildi is True


def test_solve_esdeger_cozum_yoksa_none_doner(monkeypatch):
    solver, t = _solver_ve_gorev()
    monkeypatch.setattr(sys.modules["uzuv.asm_ogren"].esdeger_genel, "coz_genel",
                        lambda *a, **k: {"program": None, "degerlendirme": 0})
    monkeypatch.setattr(solver, "_verify_real_all", lambda *a, **k: True)
    monkeypatch.setattr(solver, "_verify_independent", lambda *a, **k: True)
    assert solver.solve_esdeger(_FakeAsm(), t, 1) is None


def test_solve_esdeger_dogrulama_basarisizsa_none(monkeypatch):
    solver, t = _solver_ve_gorev()
    ops = ops_for_level(1, OPS, CURRICULUM)
    monkeypatch.setattr(sys.modules["uzuv.asm_ogren"].esdeger_genel, "coz_genel",
                        lambda *a, **k: {"program": [ops[0]], "degerlendirme": 1})
    monkeypatch.setattr(solver, "_verify_real_all", lambda *a, **k: False)
    assert solver.solve_esdeger(_FakeAsm(), t, 1) is None


def test_solve_esdeger_gercek_makineyle_dogrulanir():
    emu = Emulator()
    asm = AsmUzuv(root=Path(tempfile.mkdtemp(prefix="esdeger_ent_real_")))
    gen = TaskGenerator(emu, OPS, CURRICULUM)
    rng = random.Random(1234)
    solver = BeamSearchSolver(Emulator(), OPS, CURRICULUM)
    for _ in range(30):
        t = gen.generate(asm, rng, 1, 2)
        if t is None:
            continue
        res = solver.solve_esdeger(asm, t, 1, record_to_brain=False)
        if res is not None:
            assert res.solved is True
            assert res.kaynak == "esdeger"
            assert res.program
            reg = CURRICULUM[1].registers
            cozum = [op for kod in res.program
                     for op in ops_for_level(1, OPS, CURRICULUM) if op[1] == kod]
            assert emu.matches(cozum, t.training, reg)
            assert emu.matches(cozum, t.secret, reg)
            return
    pytest.fail("esdeger on asamasi 30 gorevde cozum bulamadi")


# --------------------------------------------------------------------------- ortam degiskenleriyle devre disi birakma


def test_solve_esdeger_bayrak_false_ise_none(monkeypatch):
    solver, t = _solver_ve_gorev()
    eski = sys.modules["uzuv.asm_ogren"].ESDEGER_ON_ASAMA
    try:
        sys.modules["uzuv.asm_ogren"].ESDEGER_ON_ASAMA = False
        assert solver.solve_esdeger(_FakeAsm(), t, 1) is None
    finally:
        sys.modules["uzuv.asm_ogren"].ESDEGER_ON_ASAMA = eski


def test_solve_esdeger_maks_seviye_asildiginda_none(monkeypatch):
    solver, t = _solver_ve_gorev()
    mod = sys.modules["uzuv.asm_ogren"]
    eski = mod.ESDEGER_MAKS_SEVIYE
    try:
        mod.ESDEGER_MAKS_SEVIYE = 0
        assert solver.solve_esdeger(_FakeAsm(), t, 1) is None
    finally:
        mod.ESDEGER_MAKS_SEVIYE = eski


def test_esdeger_on_asama_env_degeri_importta_okunur():
    env = dict(os.environ)
    env["ESDEGER_ON_ASAMA"] = "0"
    env["ESDEGER_MAKS_SEVIYE"] = "2"
    kod = ("import uzuv.asm_ogren as ao; "
           "print(ao.ESDEGER_ON_ASAMA, ao.ESDEGER_MAKS_SEVIYE)")
    p = subprocess.run([sys.executable, "-c", kod], capture_output=True,
                       text=True, env=env, cwd="/home/emrah/Genel/core")
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == "False 2", p.stdout


# --------------------------------------------------------------------------- run() dongusuyle calisma


def test_run_dongusu_esdeger_on_asamasinda_cozuler_kaydi_eder(monkeypatch):
    state = LearningState(Path(tempfile.mkdtemp()) / "s.json")
    asm = AsmUzuv(root=Path(tempfile.mkdtemp(prefix="esdeger_run_")))
    ogr = AssemblyLearner(asm, state, CURRICULUM, OPS, Emulator(), random.Random(3))
    fake = SolveResult(True, ["mov rax, rbx"], 1, 0, {}, {}, kaynak="esdeger")
    monkeypatch.setattr(ogr.solver, "solve_bfs", lambda *a, **k: None)
    monkeypatch.setattr(ogr.solver, "solve_esdeger", lambda *a, **k: fake)
    monkeypatch.setattr(ogr.solver, "solve", lambda *a, **k: None)
    ogr.run(0.2)
    assert state.history, "run() en az bir gorev kaydetmeli"
    assert all(g.get("kaynak") == "esdeger" for g in state.history), state.history


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
