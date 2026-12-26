#!/usr/bin/env python3
"""yasam.py — Yasam dongusu testleri: dogum, yaslanma, olum, ureme."""

import yasam as ym


class _Drives:
    def __init__(self, energy=70.0, hunger=20.0, alive=True):
        self.energy = energy
        self.hunger = hunger
        self.alive = alive
        self.energy_cap = 150.0


def test_yas_hesaplama():
    y = ym.YasamDongusu(maks_yas_tik=1000, dogum_tik=100)
    assert y.yas(100) == 0
    assert y.yas(500) == 400
    assert y.yas(100) >= 0


def test_yaslanma_siniri():
    y = ym.YasamDongusu(maks_yas_tik=1000, dogum_tik=100)
    assert y.yaslaniyor_mu(100) is False
    assert y.yaslaniyor_mu(1099) is False
    assert y.yaslaniyor_mu(1100) is True
    assert y.yaslaniyor_mu(5000) is True


def test_ureme_mumkun_mu_kosullar():
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100, cocuk_siniri=3)

    # Enerji yetersiz
    d = _Drives(energy=50.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 2000) is False

    # Acik yuksek
    d = _Drives(energy=90.0, hunger=50.0)
    assert y.ureme_mumkun_mu(d, 2000) is False

    # Yas cok erken
    d = _Drives(energy=90.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 500) is False

    # Cocuk siniri dolu
    y.cocuk_sayisi = 3
    d = _Drives(energy=90.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 2000) is False

    # Tum kosullar saglandi
    y.cocuk_sayisi = 0
    d = _Drives(energy=90.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 2000) is True


def test_sonuclandi_enerji_bitisi():
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100)
    d = _Drives(energy=0.0, alive=False)
    assert y.sonuclandi(d, 500) == "enerji_bitisi"

    d = _Drives(energy=70.0, alive=True)
    assert y.sonuclandi(d, 500) is None


def test_sonuclandi_yas_siniri():
    y = ym.YasamDongusu(maks_yas_tik=1000, dogum_tik=100)
    d = _Drives(energy=70.0, alive=True)
    assert y.sonuclandi(d, 1100) == "yas_siniri"
    assert y.sonuclandi(d, 1099) is None


def test_kaydet_olum_tek_seferlik():
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100)
    y.kaydet_olum("yas_siniri", 5000)
    assert y.olum_bilgisi["sebep"] == "yas_siniri"
    assert y.olum_bilgisi["tik"] == 5000
    assert y.olum_bilgisi["yas"] == 4900

    # Ikinci cagrı degistirmemeli
    y.kaydet_olum("enerji_bitisi", 6000)
    assert y.olum_bilgisi["sebep"] == "yas_siniri"
    assert y.olum_bilgisi["tik"] == 5000


def test_arttir_cocuk():
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100)
    assert y.cocuk_sayisi == 0
    assert y.arttir_cocuk() == 1
    assert y.arttir_cocuk() == 2
    assert y.cocuk_sayisi == 2


def test_rapor():
    y = ym.YasamDongusu(maks_yas_tik=5000, dogum_tik=100, cocuk_siniri=2)
    y.cocuk_sayisi = 1
    r = y.rapor()
    assert r["dogum_tik"] == 100
    assert r["maks_yas_tik"] == 5000
    assert r["cocuk_sayisi"] == 1
    assert r["cocuk_siniri"] == 2
    assert r["olum_bilgisi"] is None


# ---------------------------------------------------------------- sınır durumlar (edge cases)

def test_yas_siniri_tam_esitte():
    """Yaş tam olarak sınırın olduğu tikte yaslaniyor_mu True döner."""
    y = ym.YasamDongusu(maks_yas_tik=1000, dogum_tik=100)
    assert y.yaslaniyor_mu(1100) is True  # tam olarak sınır


def test_yas_siniri_bir_oncesi():
    """Yaş sınırının bir önceki tikte False döner."""
    y = ym.YasamDongusu(maks_yas_tik=1000, dogum_tik=100)
    assert y.yaslaniyor_mu(1099) is False


def test_ureme_enerji_tam_80():
    """Enerji tam olarak 80 ise ureme_mumkun_mu False (koşul >80, >=80 değil)."""
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100, cocuk_siniri=3)
    d = _Drives(energy=80.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 2000) is False


def test_ureme_acik_tam_30():
    """Açlık tam olarak 30 ise ureme_mumkun_mu False (koşul <30, <=30 değil)."""
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100, cocuk_siniri=3)
    d = _Drives(energy=90.0, hunger=30.0)
    assert y.ureme_mumkun_mu(d, 2000) is False


def test_ureme_yas_tam_1000():
    """Yaş tam olarak 1000 ise ureme_mumkun_mu False (koşul >1000, >=1000 değil)."""
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100, cocuk_siniri=3)
    d = _Drives(energy=90.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 1100) is False  # yas = 1000


def test_ureme_yas_bir_sonraki():
    """Yaş 1001 ise ureme_mumkun_mu True (diğer koşullar sağlansa)."""
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100, cocuk_siniri=3)
    d = _Drives(energy=90.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 1101) is True  # yas = 1001


def test_cocuk_siniri_tam_3():
    """Cocuk sayisi tam olarak sinir olduğunda ureme_mumkun_mu False."""
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100, cocuk_siniri=3)
    y.cocuk_sayisi = 3
    d = _Drives(energy=90.0, hunger=20.0)
    assert y.ureme_mumkun_mu(d, 2000) is False


def test_sonuclandi_yas_ve_enerji_iki_sebep_de():
    """Enerji 0 ve yaş sınırı aynı anda -> alive False ise 'enerji_bitisi'."""
    y = ym.YasamDongusu(maks_yas_tik=1000, dogum_tik=100)
    d = _Drives(energy=0.0, alive=False)
    assert y.sonuclandi(d, 5000) == "enerji_bitisi"


def test_kaydet_olum_iki_farkli_sebep():
    """Ikinci kaydet_olum cagrisi first sebibi korur."""
    y = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=100)
    y.kaydet_olum("enerji_bitisi", 5000)
    y.kaydet_olum("yas_siniri", 6000)
    assert y.olum_bilgisi["sebep"] == "enerji_bitisi"
    assert y.olum_bilgisi["tik"] == 5000


def test_yas_negatif_tik():
    """Negatif tik (dogum'dan once) verildiğinde yas 0'dan buyuk olmamali."""
    y = ym.YasamDongusu(maks_yas_tik=1000, dogum_tik=100)
    assert y.yas(50) == 0  # dogum tikinden once -> 0


if __name__ == "__main__":
    import sys
    adlar = [n for n in dir() if n.startswith("test_")]
    for ad in sorted(adlar):
        globals()[ad]()
        print("ok", ad)
    print("yasam testleri: ALL PASSED")