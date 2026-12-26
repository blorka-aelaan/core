#!/usr/bin/env python3
"""dikkat.py — Dikkat odaklama testleri."""

import dikkat as dk


class _Drives:
    def __init__(self, energy=70.0, hunger=20.0, pain=0.0, in_danger=False):
        self.energy = energy
        self.hunger = hunger
        self.pain = pain
        self.in_danger = in_danger
        self.energy_cap = 150.0


def _stim(boyut=48):
    return [0.5] * boyut


def test_tehlike_durumunda_enerji_aci_tehlike_agirlikli():
    d = _Drives(energy=20.0, pain=0.8, in_danger=True)
    odak = dk.DikkatOdagi()
    sonuc = odak.guncelle(d, _stim())

    from noral_beyn import IDX_ENERJI, IDX_ACI, IDX_TEHLIKE
    assert sonuc[IDX_ENERJI] > 0.5   # agirlik 2.2
    assert sonuc[IDX_ACI] > 0.5      # agirlik 2.2
    assert sonuc[IDX_TEHLIKE] > 0.5  # agirlik 2.2


def test_aclik_durumunda_enerji_acik_agirlikli():
    d = _Drives(energy=50.0, hunger=80.0, in_danger=False)
    odak = dk.DikkatOdagi()
    sonuc = odak.guncelle(d, _stim())

    from noral_beyn import IDX_ENERJI, IDX_ACLIK
    assert sonuc[IDX_ENERJI] > 0.5
    assert sonuc[IDX_ACLIK] > 0.5


def test_rahatlama_durumunda_surpriz_gorev_agirlikli():
    d = _Drives(energy=100.0, hunger=10.0, in_danger=False)
    odak = dk.DikkatOdagi()
    sonuc = odak.guncelle(d, _stim())

    from noral_beyn import IDX_SURPRIZ, IDX_GOREV
    assert sonuc[IDX_SURPRIZ] > 0.5
    assert sonuc[IDX_GOREV] > 0.5


def test_son_odak_indeksleri_kaydedilir():
    d = _Drives(energy=20.0, pain=0.8, in_danger=True)
    odak = dk.DikkatOdagi()
    odak.guncelle(d, _stim())
    assert len(odak.son_odak_indeksleri) <= 8
    assert all(0 <= i < 48 for i in odak.son_odak_indeksleri)


def test_odak_raporu():
    d = _Drives(energy=20.0, pain=0.8, in_danger=True)
    odak = dk.DikkatOdagi()
    odak.guncelle(d, _stim())
    rapor = odak.odak_raporu()
    assert "en_cok_odaklanan" in rapor
    assert "toplam_agirlik" in rapor
    assert rapor["toplam_agirlik"] > 48.0  # agirliklar 1'den buyukler var


def test_sifir_agirlik_korunur():
    d = _Drives(energy=100.0, hunger=10.0, in_danger=False)
    odak = dk.DikkatOdagi()
    stim = [0.0] * 48
    sonuc = odak.guncelle(d, stim)
    assert all(v == 0.0 for v in sonuc)


# ---------------------------------------------------------------- sınır durumlar (edge cases)

def test_dikkat_boyut_farki():
    """Farkli boyutlu stim ile calistirilabilmeli."""
    d = _Drives(energy=100.0, hunger=10.0, in_danger=False)
    odak = dk.DikkatOdagi(boyut=10)
    stim = [1.0] * 10
    sonuc = odak.guncelle(d, stim)
    assert len(sonuc) == 10


def test_dikkat_negatif_stim():
    """Negatif degerli stim de calismali."""
    d = _Drives(energy=100.0, hunger=10.0, in_danger=False)
    odak = dk.DikkatOdagi()
    stim = [-1.0] * 48
    sonuc = odak.guncelle(d, stim)
    assert len(sonuc) == 48


def test_dikkat_tehlike_ve_acik_birlikte():
    """Hem tehlike hem acik varsa tehlike oncelikli olmalı."""
    d = _Drives(energy=20.0, hunger=90.0, pain=0.9, in_danger=True)
    odak = dk.DikkatOdagi()
    stim = [1.0] * 48
    sonuc = odak.guncelle(d, stim)

    from noral_beyn import IDX_ENERJI, IDX_ACI, IDX_TEHLIKE, IDX_ACLIK
    # Tehlike modunda acilim da yuksek agirlikli
    assert sonuc[IDX_ENERJI] > 1.0
    assert sonuc[IDX_ACI] > 1.0
    assert sonuc[IDX_TEHLIKE] > 1.0
    assert sonuc[IDX_ACLIK] > 1.0


def test_dikkat_toplam_agirlik_ornek():
    """Agirliklarin ortalamasi 1.0'nin yakininda olmalı."""
    d = _Drives(energy=20.0, pain=0.8, in_danger=True)
    odak = dk.DikkatOdagi()
    stim = [2.0] * 48
    sonuc = odak.guncelle(d, stim)
    ortalama = sum(sonuc) / len(sonuc)
    assert abs(ortalama - 2.0) < 1.0


def test_dikkat_cagrilmamis_halde_agirliklar():
    """guncelle cagrilmadan agirliklarin hepsi 1.0 olmalı."""
    odak = dk.DikkatOdagi()
    assert all(w == 1.0 for w in odak.agirliklar)
    assert odak.son_odak_indeksleri == []


if __name__ == "__main__":
    adlar = [n for n in dir() if n.startswith("test_")]
    for ad in sorted(adlar):
        globals()[ad]()
        print("ok", ad)
    print("dikkat testleri: ALL PASSED")