#!/usr/bin/env python3
"""asm_ogren.py seviye kontrolcüsü testleri (seviye_karari + run() duman testi).

Çalıştırma (core/ dizininden): python3 test_seviye_kontrol.py
"""
import json
import os
import random
import sys
import tempfile
from pathlib import Path

_BU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_BU, "uzuv"))

import asm_ogren as ao  # noqa: E402

K = ao.seviye_karari if hasattr(ao, "seviye_karari") else None


def _g(seviye, uzunluk, cozuldu, cozum=None):
    return {"seviye": seviye, "uzunluk": uzunluk, "cozuldu": cozuldu,
            "deneme": 100, "cozum_uzunluk": cozum}


def test_sansli_kisa_gorev_serisi_terfi_ettirmez():
    h = [_g(1, random.Random(i).randint(1, 2), True, 1) for i in range(40)]
    assert K(h, 1, 4) == 0


def test_zor_gorevlerde_surekli_basari_terfi_ettirir():
    h = []
    for i in range(40):
        h.append(_g(1, 4, True, 4) if i % 2 == 0 else _g(1, 1, True, 1))
    assert K(h, 1, 4) == 1


def test_indirgenebilir_cozumler_bilgilendirici_degil():
    # nominal 4 ama 2 komutla çözülmüş: yeteneği ölçmez -> karar yok
    h = [_g(2, 4, True, 2) for _ in range(40)]
    assert K(h, 2, 4) == 0


def test_dusuk_zor_basari_seviyeyi_dusurur_ve_seviye1_den_asagi_inmez():
    h = [_g(2, 4, False) for _ in range(30)]
    assert K(h, 2, 4) == -1
    assert K([_g(1, 4, False) for _ in range(30)], 1, 4) == 0


def test_min_kalis_dolmadan_terfi_yok():
    h = [_g(1, 4, True, 4) for _ in range(14)]       # kalış < 15
    assert K(h, 1, 4) == 0
    h += [_g(1, 4, True, 4) for _ in range(15)]
    assert K(h, 1, 4) == 1


def test_dususten_sonra_soguma_suresi():
    onceki = [_g(3, 4, False) for _ in range(5)]
    h = onceki + [_g(2, 4, True, 4) for _ in range(40)]   # 3 -> 2 düşüş, 40 görev önce
    assert K(h, 2, 4) == 0                                  # soğuma (<100) sürüyor
    h = onceki + [_g(2, 4, True, 4) for _ in range(110)]
    assert K(h, 2, 4) == 1


def test_eski_kayitlar_cozum_uzunlugu_yok():
    # çözüm uzunluğu bilinmeyen çözülmüşler sayılmaz; çözülememiş zor görevler hata sayılır
    h = [{"seviye": 2, "uzunluk": 4, "cozuldu": True, "deneme": 5} for _ in range(40)]
    assert K(h, 2, 4) == 0
    h = [{"seviye": 2, "uzunluk": 4, "cozuldu": False, "deneme": 5} for _ in range(30)]
    assert K(h, 2, 4) == -1


def test_bozuk_gecmis_kayitlari_yuklemede_atlanir():
    gecerli = _g(1, 4, False)
    bozuk = [
        None,
        {"seviye": 1, "uzunluk": None, "cozuldu": False, "deneme": 3},
        {"seviye": 1, "uzunluk": 4, "cozuldu": "false", "deneme": 3},
        {"seviye": 1, "uzunluk": 4, "cozuldu": False, "deneme": True},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "asm_state.json"
        path.write_text(
            json.dumps({"gecmis": [gecerli, *bozuk]}), encoding="utf-8"
        )
        state = ao.LearningState(path)
        state.load()
        assert state.history == [gecerli]
        path.write_text(
            json.dumps({"gecmis": "invalid"}), encoding="utf-8"
        )
        state = ao.LearningState(path)
        state.load()
        assert state.history == []


def test_bozuk_uzunluk_ve_seviye_degerleri_karari_bozmaz():
    assert not ao._bilgilendirici({
        "uzunluk": None, "cozuldu": False,
    })
    assert not ao._bilgilendirici({
        "uzunluk": 4, "cozuldu": True, "cozum_uzunluk": None,
    })
    assert K([{"seviye": None}], 1, 4) == 0
    history = [{"seviye": None}] + [_g(2, 4, True, 4) for _ in range(30)]
    assert K(history, 2, 4) == 0


def test_run_duman_testi_yeni_alan_yazilir_ve_zor_gorev_uretilir():
    state = ao.LearningState(Path(tempfile.mkdtemp()) / "s.json")
    asm = ao.AsmUzuv(root=Path(tempfile.mkdtemp()))
    ogr = ao.AssemblyLearner(asm, state, ao.CURRICULUM, ao.OPS, ao.Emulator(), random.Random(3))
    ogr.run(0.25)
    assert len(state.history) >= 1, len(state.history)
    assert all("cozum_uzunluk" in g for g in state.history)
    assert any(g["uzunluk"] >= ao.ZOR_ESIK for g in state.history)
    ogr.report()    # rapor çökmemeli


def test_context_key_seviyelere_gore_ayrilir():
    training = [{"rax": 1, "cikti": {"rax": 2}}]
    k1, c1 = ao.context_key(training, 1)
    k2, c2 = ao.context_key(training, 2)
    assert k1 != k2
    assert c1 != c2


def test_yuzde_elli_bilgilendirici_basari_terfi_ettirir():
    h = [_g(2, 4, i < 15, 4 if i < 15 else None) for i in range(30)]
    assert ao.TERFI_ORANI == 0.50
    assert K(h, 2, 4) == 1

if __name__ == "__main__":
    hata = 0
    for ad, f in sorted(globals().items()):
        if ad.startswith("test_") and callable(f):
            try:
                assert K is not None, "seviye_karari yok (yama uygulanmamış)"
                f(); print("  ok   ", ad)
            except Exception as e:
                hata += 1; print("  HATA ", ad, "->", repr(e)[:90])
    print("\nTümü geçti" if not hata else f"\n{hata} test başarısız")
    sys.exit(1 if hata else 0)
