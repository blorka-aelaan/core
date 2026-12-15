#!/usr/bin/env python3
"""uzuv/esdeger.py (davranışsal denklik BFS prototipi) için testler.

Çalıştırma (core/ dizininden):  python3 test_esdeger.py
(as + ld gerekir: görev üretimi gerçek harness'i kullanır.)
"""
import itertools
import os
import random
import sys
import tempfile
from pathlib import Path

_BU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_BU, "uzuv"))

import asm_ogren as ao  # noqa: E402
import esdeger as ed    # noqa: E402

_TMP = tempfile.mkdtemp(prefix="esdeger_test_")
_ASM = ao.AsmUzuv(root=Path(_TMP))
_EMU = ao.Emulator()
_GEN = ao.TaskGenerator(_EMU, ao.OPS, ao.CURRICULUM)
_OPS = ed.seviye_ops(1)


def _gorevler(n, uzunluk, tohum):
    rng = random.Random(tohum)
    cikti = []
    while len(cikti) < n:
        t = _GEN.generate(_ASM, rng, 1, uzunluk)
        if t is not None:
            cikti.append(t)
    return cikti


def test_hizli_yol_resmi_emulatorle_ayni():
    t = _gorevler(1, 3, 3)[0]
    rng = random.Random(5)
    for _ in range(300):
        prog = [rng.choice(_OPS) for _ in range(rng.randint(1, 4))]
        for ex in t.training + t.secret:
            ref = _EMU.run(prog, {"rax": ex["rax"], "rbx": ex["rbx"]})
            sig = (ex["rax"] & ed.MASK, ex["rbx"] & ed.MASK)
            for (_p, _c, fn) in prog:
                sig = ed._uygula(fn, sig)
            assert ref is not None and (ref["rax"], ref["rbx"]) == sig


def test_tekillestirme_kayipsiz_derinlik2():
    """BFS (derinlik<=2) eğitime tutan program bulur <=> ham kaba kuvvet bulur."""
    for t in _gorevler(6, 2, 11):
        r = ed.coz(t, maks_derinlik=2, ops=_OPS)
        kaba = any(
            _EMU.matches(list(p), t.training, ed.KAYITLAR)
            for L in (1, 2) for p in itertools.product(_OPS, repeat=L)
        )
        assert bool(r["adaylar"]) == kaba, (t.code, r["adaylar"], kaba)


def test_uzunluk3_gorevleri_cozulur_ve_gizlide_gecer():
    gorevler = _gorevler(10, 3, 21)
    cozulen = 0
    for t in gorevler:
        kabul = lambda pk, t=t: _EMU.matches([_OPS[k] for k in pk], t.secret, ed.KAYITLAR)
        r = ed.coz(t, maks_derinlik=3, ops=_OPS, kabul=kabul)
        if r["adaylar"]:
            prog = [_OPS[k] for k in r["adaylar"][0]]
            assert _EMU.matches(prog, t.training, ed.KAYITLAR)
            assert _EMU.matches(prog, t.secret, ed.KAYITLAR)
            cozulen += 1
    assert cozulen >= 9, cozulen


def test_kabul_sahte_adayi_eler():
    t = _gorevler(1, 2, 31)[0]
    r = ed.coz(t, maks_derinlik=2, ops=_OPS, kabul=lambda pk: False)
    assert r["adaylar"] == [] and r["sahte"] >= 1


def test_katmanlar_tekillestirmeyle_kucuk_kalir():
    t = _gorevler(1, 3, 41)[0]
    r = ed.coz(t, maks_derinlik=3, ops=_OPS)
    assert r["katman_boyut"][1] <= len(_OPS)
    assert r["katman_boyut"][2] < len(_OPS) ** 2 // 2     # ham 10404'ün çok altı


if __name__ == "__main__":
    hata = 0
    for ad, f in sorted(globals().items()):
        if ad.startswith("test_") and callable(f):
            try:
                f(); print("  ok   ", ad)
            except Exception as e:
                hata += 1; print("  HATA ", ad, "->", repr(e))
    print("\nTümü geçti" if not hata else f"\n{hata} test başarısız")
    sys.exit(1 if hata else 0)
