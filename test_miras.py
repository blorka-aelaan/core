"""test_miras.py — Miras deposu ve değer hesaplama testleri.

Miras (legacy) sistemi test eder:
  * hedefler, deger_profili, mizac, biyografi, dersler, olum kaydı
  * miras_degeri() hesaplaması (0..1 arası)
  * kaydet_olum() tek seferlik kayıt
  * ekle_ders() ders ekleme/güncelleme
"""

import json
import os
import tempfile
from pathlib import Path
from miras import Miras, olum_risk_sinyali


class _Drives:
    energy = 70.0
    hunger = 20.0
    energy_cap = 150.0

    def pain(self):
        return 0.0


class _Yasam:
    maks_yas_tik = 10_000

    def yas(self, simdiki_tik=0):
        return 100


def test_miras_baslangic_degerleri():
    """Yeni miras deposu boş başlar."""
    with tempfile.TemporaryDirectory() as tmp:
        m = Miras(Path(tmp) / "miras.json")
        assert m.veri["surum"] == 1
        assert m.veri["hedefler"] == []
        assert m.veri["deger_profili"] == {}
        assert m.veri["mizac"] == {}
        assert m.veri["dersler"] == []
        assert m.veri["olum"] is None


def test_miras_kaydet_ve_yukle():
    """Miras deposu diske kaydedilir ve yeniden yüklenir."""
    with tempfile.TemporaryDirectory() as tmp:
        yol = Path(tmp) / "miras.json"
        m = Miras(yol)
        m.guncelle_hedefler([{"id": "h1", "baslik": "Test Hedef", "durum": "tamamlandi"}])
        m.guncelle_degerler({"hayatta_kalma": 0.9}, {"temkin": 0.4})
        m.ekle_ders("test_ders", "Bu bir test dersidir", onem=0.8)
        m.kaydet()

        # Yeni instance ile yükle
        m2 = Miras(yol)
        assert m2.veri["hedefler"][0]["baslik"] == "Test Hedef"
        assert m2.veri["deger_profili"]["hayatta_kalma"] == 0.9
        assert m2.veri["mizac"]["temkin"] == 0.4
        assert len(m2.veri["dersler"]) == 1
        assert m2.veri["dersler"][0]["anahtar"] == "test_ders"


def test_miras_degeri_bos():
    """Boş miras deposu 0.0 değer döner."""
    with tempfile.TemporaryDirectory() as tmp:
        m = Miras(Path(tmp) / "miras.json")
        assert m.miras_degeri() == 0.0


def test_miras_degeri_tamamlanan_hedef():
    """Tamamlanan hedefler miras değerini artırır."""
    with tempfile.TemporaryDirectory() as tmp:
        m = Miras(Path(tmp) / "miras.json")
        m.guncelle_hedefler([
            {"id": "h1", "baslik": "H1", "durum": "tamamlandi"},
            {"id": "h2", "baslik": "H2", "durum": "aktif"},
        ])
        deger = m.miras_degeri()
        assert 0.0 < deger <= 1.0
        # %50 tamamlanma → hedef_oran = 0.5 → değer > 0


def test_miras_degeri_ders_ile():
    """Ders sayısı miras değerini artırır."""
    with tempfile.TemporaryDirectory() as tmp:
        m = Miras(Path(tmp) / "miras.json")
        deger_baslangic = m.miras_degeri()
        for i in range(60):  # 50 üzeri = tam puan
            m.ekle_ders(f"ders_{i}", f"Ders {i}", onem=0.5)
        deger_sonra = m.miras_degeri()
        assert deger_sonra > deger_baslangic


def test_miras_kaydet_olum_tek_seferlik():
    """Ölüm kaydı tek seferlik yapılır."""
    with tempfile.TemporaryDirectory() as tmp:
        m = Miras(Path(tmp) / "miras.json")
        m.kaydet_olum("yas_siniri", 1000, 500, 2)
        assert m.veri["olum"]["sebep"] == "yas_siniri"
        assert m.veri["olum"]["tik"] == 1000
        assert m.veri["olum"]["yas"] == 500
        assert m.veri["olum"]["cocuk_sayisi"] == 2

        # İkinci kayıt üzerine yazılmamalı (tek seferlik)
        m.kaydet_olum("enerji_bitisi", 2000, 600, 3)
        assert m.veri["olum"]["sebep"] == "yas_siniri"  # Değişmedi


def test_olum_risk_sini_dusuk():
    """Yüksek enerji, düşük açlık = düşük ölüm riski."""
    d = _Drives()
    d.energy = 140.0  # Yüksek enerji
    d.hunger = 10.0   # Düşük açlık
    y = _Yasam()
    risk = olum_risk_sinyali(d, y)
    assert risk < 0.5


def test_olum_risk_sini_yuksek():
    """Düşük enerji, yüksek açlık = yüksek ölüm riski."""
    d = _Drives()
    d.energy = 10.0   # Kritik enerji
    d.hunger = 90.0   # Yüksek açlık
    y = _Yasam()
    y.maks_yas_tik = 1000
    # yas() 0 döndürür (simdiki_tik=0), yaş oranı 0
    risk = olum_risk_sinyali(d, y)
    assert risk > 0.5