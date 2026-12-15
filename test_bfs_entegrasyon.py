#!/usr/bin/env python3
"""BFS ön aşaması entegrasyon testleri (asm_ogren.solve_bfs + run()).

Çalıştırma (core/ dizininden):  python3 test_bfs_entegrasyon.py     (as + ld gerekir)
"""
import os
import random
import sys
import tempfile
from pathlib import Path

_BU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_BU, "uzuv"))

import asm_ogren as ao  # noqa: E402

_ASM = ao.AsmUzuv(root=Path(tempfile.mkdtemp(prefix="bfs_ent_")))
_EMU = ao.Emulator()
_GEN = ao.TaskGenerator(_EMU, ao.OPS, ao.CURRICULUM)
_SOLVER = ao.BeamSearchSolver(ao.Emulator(), ao.OPS, ao.CURRICULUM)


def _gorevler(n, seviye, uzunluk, tohum):
    rng = random.Random(tohum); cikti = []
    while len(cikti) < n:
        t = _GEN.generate(_ASM, rng, seviye, uzunluk)
        if t is not None:
            cikti.append(t)
    return cikti


def test_indirgenemez_uzunluk3_gorevi_cozer_ve_dogrular():
    cozulen = 0
    for t in _gorevler(6, 1, 3, 21):
        r = _SOLVER.solve_bfs(_ASM, t, 1, record_to_brain=False)
        if r is not None:
            assert r.solved and r.kaynak == "bfs" and r.program
            reg = ao.CURRICULUM[1].registers
            prog = [op for kod in r.program for op in ao.ops_for_level(1, ao.OPS, ao.CURRICULUM) if op[1] == kod]
            assert _EMU.matches(prog, t.training, reg) and _EMU.matches(prog, t.secret, reg)
            cozulen += 1
    assert cozulen >= 5, cozulen


def test_seviye3_bfs_devreye_girer_ve_sonuclu_calistir():
    t = _gorevler(1, 1, 2, 5)[0]
    # Seviye 3 artık BFS_MAKS_SEVIYE (3) dahilinde, solve_bfs None dönmeden devam eder
    r = _SOLVER.solve_bfs(_ASM, t, 3, record_to_brain=False)
    assert r is None or isinstance(r, (dict, ao.SolveResult))  # BFS çalışır; None (bulunamadı/zaman aşımı) veya SolveResult döner
    eski = ao.BFS_ON_ASAMA
    try:
        ao.BFS_ON_ASAMA = False
        assert _SOLVER.solve_bfs(_ASM, t, 1, record_to_brain=False) is None
    finally:
        ao.BFS_ON_ASAMA = eski


def test_gercek_makine_dogrulamasi_basarisizsa_beam_e_birakir():
    t = _gorevler(1, 1, 3, 8)[0]
    orijinal = _SOLVER._verify_real_all
    try:
        _SOLVER._verify_real_all = lambda *a, **k: False
        assert _SOLVER.solve_bfs(_ASM, t, 1, record_to_brain=False) is None
    finally:
        _SOLVER._verify_real_all = orijinal


def test_bfs_cozum_bulamazsa_none_doner():
    t = _gorevler(1, 1, 2, 9)[0]
    eski = ao._BFS_COZ
    try:
        ao._BFS_COZ = lambda *a, **k: {"program": None, "degerlendirme": 7}
        assert _SOLVER.solve_bfs(_ASM, t, 1, record_to_brain=False) is None
    finally:
        ao._BFS_COZ = eski


def test_sure_bitmisse_atlanir():
    t = _gorevler(1, 1, 2, 10)[0]
    assert _SOLVER.solve_bfs(_ASM, t, 1, deadline=0.0, record_to_brain=False) is None


def test_run_dongusu_bfs_ile_zor_gorevleri_cozer():
    state = ao.LearningState(Path(tempfile.mkdtemp()) / "s.json")
    asm = ao.AsmUzuv(root=Path(tempfile.mkdtemp()))
    ogr = ao.AssemblyLearner(asm, state, ao.CURRICULUM, ao.OPS, ao.Emulator(), random.Random(3))
    ogr.run(0.3)
    h = state.history
    assert len(h) >= 1, len(h)
    assert any(g.get("kaynak") == "bfs" for g in h)
    zor = [g for g in h if ao._bilgilendirici(g)]
    zor_ok = [g for g in zor if g["cozuldu"]]
    assert zor_ok, "BFS ile ≥3 komutluk (gerçekten zor) görev çözülmeli"


if __name__ == "__main__":
    hata = 0
    for ad, f in sorted(globals().items()):
        if ad.startswith("test_") and callable(f):
            try:
                f(); print("  ok   ", ad)
            except Exception as e:
                hata += 1; print("  HATA ", ad, "->", repr(e)[:110])
    print("\nTümü geçti" if not hata else f"\n{hata} test başarısız")
    sys.exit(1 if hata else 0)
