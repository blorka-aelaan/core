"""test_yasam_istegi.py — Yaşam isteği (will to live) testleri.

Organizmanın yaşam isteği (yasam_istegi) davranışını test eder:
  * Başlangıç değeri 0.5
  * Her tikte hafif azalma
  * Enerji yüksekse korunur/artar, kritikse hızlı azalır
  * Hedef tamamlandığında artar (+0.03)
  * Ölüm riski yüksekse azalır (-0.02)
  * Canlanma sonrası geçici temkin etkisi
  * Kritik seviye (<0.20) tespiti
"""

from drives import Drives


class _Cfg:
    metabolism = {
        "energy_start": 300,
        "energy_cap": 150,
        "hunger_start": 10,
        "energy_decay_per_tick": 4,
        "hunger_growth_per_tick": 4.0,
        "eat_hunger_relief": 45.0,
        "eat_energy_ratio": 0.65,
        "eat_hunger_threshold": 40.0,
        "pain_threshold": 30,
        "pain_penalty": 4.0,
        "relief_bonus": 8.0,
        "epsilon_start": 0.35,
    }


def _make_drives():
    cfg = {"metabolism": _Cfg.metabolism}
    return Drives(cfg)


def test_yasam_istegi_baslangic_degeri():
    """Yeni organizma yaşam isteği 0.5 ile başlar."""
    d = _make_drives()
    assert d.yasam_istegi_degeri == 0.5
    assert d.yasam_istegi_kritik is False


def test_yasam_istegi_her_tikte_degisir():
    """Her tikte yaşam isteği değişir (enerji yüksekse artar, düşükse azalır)."""
    d = _make_drives()
    once = d.yasam_istegi_degeri
    d.tick()
    sonra = d.yasam_istegi_degeri
    # Enerji yüksek (300/150 = 2.0 > 0.7) olduğunda yaşam isteği artar
    assert sonra >= once
    assert sonra <= d.yasam_istegi_max


def test_yasam_istegi_enerji_kritikte_hizli_azalir():
    """Enerji çok düşük olduğunda yaşam isteği daha hızlı azalır."""
    d = _make_drives()
    d.energy = 10.0  # Kritik seviye (pain_threshold=30'nin çok altında)
    once = d.yasam_istegi_degeri
    d.tick()
    sonra = d.yasam_istegi_degeri
    assert sonra <= once - 0.002  # Normalden daha hızlı azalma


def test_yasam_istegi_hedef_tamamlandiginda_artir():
    """Hedef tamamlandığında yaşam isteği artar."""
    d = _make_drives()
    once = d.yasam_istegi_degeri
    d.yasam_istegi_guncelle(0.03, "hedef_tamamlandi")
    assert d.yasam_istegi_degeri == round(once + 0.03, 4)


def test_yasam_istegi_olum_riskinde_azalir():
    """Yüksek ölüm riskinde yaşam isteği azalır."""
    d = _make_drives()
    once = d.yasam_istegi_degeri
    d.yasam_istegi_guncelle(-0.02, "olum_riski_yuksek")
    assert d.yasam_istegi_degeri == round(once - 0.02, 4)


def test_yasam_istegi_sinirlari():
    """Yaşam isteği 0.05 ile 1.0 arasında sınırlıdır."""
    d = _make_drives()
    # Üst sınır
    d.yasam_istegi_guncelle(10.0, "test")
    assert d.yasam_istegi_degeri == 1.0
    # Alt sınır
    d.yasam_istegi_guncelle(-10.0, "test")
    assert d.yasam_istegi_degeri == 0.05


def test_yasam_istegi_kritik_seviye():
    """Yaşam isteği 0.20'nin altında ise kritik sayılır."""
    d = _make_drives()
    d.yasam_istegi = 0.25
    assert d.yasam_istegi_kritik is False
    d.yasam_istegi = 0.19
    assert d.yasam_istegi_kritik is True


def test_canlanma_sonrasi_temkin_etkisi():
    """Canlanma sonrası geçici temkin etkisi uygulanır."""
    d = _make_drives()
    once = d.yasam_istegi_degeri
    d.canlanma_sonra_etki(sure_tik=50, temkin_artisi=0.15)
    assert d.canlanma_sonra_guven == 50
    assert d.canlanma_sonra_temkin == 0.15
    # Yakın-ölüm yaşam isteğini düşürür
    assert d.yasam_istegi_degeri == round(once - 0.10, 4)


def test_canlanma_sonra_guven_azalir():
    """Canlanma sonrası güven etkisi her tikte azalır."""
    d = _make_drives()
    d.canlanma_sonra_etki(sure_tik=3, temkin_artisi=0.15)
    assert d.canlanma_sonra_guven == 3
    d.tick()
    assert d.canlanma_sonra_guven == 2
    d.tick()
    assert d.canlanma_sonra_guven == 1
    d.tick()
    assert d.canlanma_sonra_guven == 0
    assert d.canlanma_sonra_temkin == 0.0