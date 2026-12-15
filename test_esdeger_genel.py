#!/usr/bin/env python3
"""uzuv/esdeger_genel.py (Seviye 1-2: yazmaç + bayrak + bellek) için testler.

Çalıştırma (core/ dizininden):  python3 test_esdeger_genel.py     (as + ld gerekir)
"""
import os
import random
import sys
import tempfile
from pathlib import Path

_BU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_BU, "uzuv"))

import asm_ogren as ao       # noqa: E402
import esdeger_genel as eg   # noqa: E402

_ASM = ao.AsmUzuv(root=Path(tempfile.mkdtemp(prefix="esdeger_genel_test_")))
_EMU = ao.Emulator()
_GEN = ao.TaskGenerator(_EMU, ao.OPS, ao.CURRICULUM)


def _gorevler(n, seviye, uzunluk, tohum, bellekli=None):
    rng = random.Random(tohum); cikti = []
    while len(cikti) < n:
        t = _GEN.generate(_ASM, rng, seviye, uzunluk)
        if t is None:
            continue
        if bellekli is not None:
            var = any("bellek" in e["cikti"] or e.get("bellek_girdi") for e in t.training)
            if var != bellekli:
                continue
        cikti.append(t)
    return cikti


def test_durum_zinciri_resmi_emulatorle_ayni():
    """Rastgele programlar: geçerlilik ve (yazmaç + bayrak + bellek) durumu emülatörle birebir aynı."""
    rng = random.Random(9)
    for t in _gorevler(4, 2, 3, 9):
        pr = eg.Problem(t, bellek_ops_dahil=True, tam_izle=True)
        for _ in range(100):
            idx = [rng.randrange(len(pr.ops)) for _ in range(rng.randint(1, 5))]
            sig = pr.sig0
            for k in idx:
                sig = pr.uygula(pr.ops[k][2], pr.mem_op[k], sig)
                if sig is None:
                    break
            refs = [_EMU.run([pr.ops[k] for k in idx], {r: ex[r] for r in pr.kayit}, include_flags=True,
                             initial_memory=ex.get("bellek_girdi"), include_memory=True) for ex in t.training]
            assert all(r is not None for r in refs) == (sig is not None)
            if sig is None:
                continue
            for j, ref in enumerate(refs):
                v = sig[j * pr.stride:(j + 1) * pr.stride]; R, F = pr.R, pr.F
                d = dict(v[R + F]); snap = {a: d.get(a, 0) for a in v[R + F + 1]}
                assert tuple(v[:R]) == tuple(ref[r] for r in pr.kayit)
                assert tuple(v[R:R + 3]) == tuple(ref[f] for f in eg.BAYRAK)
                assert snap == ref["bellek"]


def test_yalniz_yazmac_gorevinde_bayrak_ve_bellek_izlenmez():
    t = next(t for t in _gorevler(10, 2, 2, 3)
             if not any(f in e for e in (x["cikti"] for x in t.training) for f in eg.BAYRAK)
             and not any("bellek" in x["cikti"] or x.get("bellek_girdi") for x in t.training))
    pr = eg.Problem(t, bellek_ops_dahil=False)
    assert not pr.bayrak_izle and not pr.bellek_izle
    assert all(o[0] not in eg.FLAG_AILE + eg.BELLEK_AILE for o in pr.ops)


def test_seviye2_uzunluk3_cozulur_ve_gizlide_gecer():
    cozulen = 0
    for t in _gorevler(6, 2, 3, 21):
        reg = tuple(r for r in ao.CURRICULUM[2].registers if r != "rsp")
        r = eg.coz_genel(t, maks_derinlik=3, zaman_siniri=40,
                         kabul=lambda p, t=t: _EMU.matches(p, t.secret, reg))
        if r["program"] is not None:
            assert _EMU.matches(r["program"], t.training, reg)
            assert _EMU.matches(r["program"], t.secret, reg)
            cozulen += 1
    assert cozulen >= 5, cozulen


def test_bellekli_gorev_cozulur():
    t = _gorevler(1, 2, 2, 77, bellekli=True)[0]
    reg = tuple(r for r in ao.CURRICULUM[2].registers if r != "rsp")
    r = eg.coz_genel(t, maks_derinlik=3, zaman_siniri=40,
                     kabul=lambda p: _EMU.matches(p, t.secret, reg))
    assert r["program"] is not None and r["faz"] == "bellekli"


def test_kabul_hepsini_reddederse_cozum_yok():
    t = _gorevler(1, 2, 2, 5)[0]
    r = eg.coz_genel(t, maks_derinlik=2, zaman_siniri=30, kabul=lambda p: False)
    assert r["program"] is None and r["sahte"] >= 1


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
