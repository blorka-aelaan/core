"""test_deger_sistemi.py — Değer ve mizac profili testleri.

Değer profili (deger_profili) ve mizac (mizac) deneyimle şekillenir:
  * hayatta_kalma, kanit, kesif, otonomi (değerler)
  * temkin, merak, sebat (mizac)

Testler:
  * Başlangıç değerleri
  * deger_etkisi() hesaplaması
  * Yaşam isteği etkisi
  * Değer aralık sınırı (0..1)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from oz_hedef import OzHedef, YASAMA_BASLIGI, GUCLENME_BASLIGI, ENERJI_KORUMA_BASLIGI


class _Drives:
    energy = 70.0
    hunger = 20.0
    pain = 0.0
    in_danger = False


def test_deger_profili_baslangic_degerleri():
    """Başlangıç değer profili değerleri doğru olmalı."""
    z = OzHedef(None, _Drives())
    assert z.deger_profili["hayatta_kalma"] == 1.0
    assert z.deger_profili["kanit"] == 0.9
    assert z.deger_profili["kesif"] == 0.35
    assert z.deger_profili["otonomi"] == 0.6


def test_mizac_baslangic_degerleri():
    """Başlangıç mizac değerleri doğru olmalı."""
    z = OzHedef(None, _Drives())
    assert z.mizac["temkin"] == 0.35
    assert z.mizac["merak"] == 0.35
    assert z.mizac["sebat"] == 0.5


def test_deger_etkisi_yasama_basligi():
    """Yaşama başlığı hayatta_kalma değerini etkiler."""
    z = OzHedef(None, _Drives())
    etki = z.deger_etkisi(YASAMA_BASLIGI)
    assert etki > 0  # hayatta_kalma değeri 1.0 olduğu için pozitif etki


def test_deger_etkisi_guc_basligi():
    """Güçlenme başlığı kanit ve otonomi değerlerini etkiler."""
    z = OzHedef(None, _Drives())
    etki = z.deger_etkisi(GUCLENME_BASLIGI)
    assert etki > 0  # kanit (0.9) ve otonomi (0.6) pozitif etki


def test_deger_etkisi_enerji_koruma_basligi():
    """Enerji koruma başlığı hayatta_kalma değerini etkiler."""
    z = OzHedef(None, _Drives())
    etki = z.deger_etkisi(ENERJI_KORUMA_BASLIGI)
    assert etki > 0


def test_deger_etkisi_bilinmeyen_baslik():
    """Bilinmeyen başlık sıfır etki verir."""
    z = OzHedef(None, _Drives())
    etki = z.deger_etkisi("Bilinmeyen Başlık")
    assert etki == 0.0


def test_deger_aralik_siniri():
    """Değer etkisi -1 ile 1 arasında sınırlıdır."""
    z = OzHedef(None, _Drives())
    # Çok fazla pozitif etki
    z.deger_profili["hayatta_kalma"] = 1.0
    z.deger_profili["kanit"] = 1.0
    z.deger_profili["kesif"] = 1.0
    z.deger_profili["otonomi"] = 1.0
    etki = z.deger_etkisi(YASAMA_BASLIGI)
    assert etki <= 1.0
    assert etki >= -1.0


def test_otonom_kendi_hedef_uret_deger_etkisi():
    """Değer profili hedef seçimini etkiler."""
    z = OzHedef(None, _Drives())
    z.son_baglam = "rahatlama"
    z.keşif_skoru = 0.8
    z.odul_gecmisi.clear()
    z.odul_gecmisi.extend([0.1, 0.1, 0.1])
    bilgi = {
        "asm": {"hazır": True, "maks_seviye": 3},
        "beden": {"komut_kapsam": 0.8, "seviye": 0.8},
        "cevre": {"derin_tarama_orani": 0.9},
    }
    hid = z.otonom_kendi_hedef_uret(100, bilgi)
    assert hid is not None
    hedef = next(h for h in z.kalici_hedefler() if h["id"] == hid)
    assert hedef is not None