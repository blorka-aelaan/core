#!/usr/bin/env python3
"""test_organism_yasam_dikkat.py — Organizm yasam ve dikkat entegrasyon testleri.

Organism.__init__()'unda yasam ve dikkat modüllerinin doğru başlatıldığını,
tik_at()'te yasam kontrolünün çalıştığını ve dikkat ağırlıklarının
uygulandığını doğrular.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

import zeka  # noqa: E402
import yasam as ym  # noqa: E402
import dikkat as dk  # noqa: E402
import noral_beyn as nb  # noqa: E402


class _Drives:
    energy = 90.0
    hunger = 10.0
    pain = 0.0
    in_danger = False
    alive = True
    energy_cap = 150.0


class _Jour:
    def __init__(self):
        self.kayit = []

    def log(self, kind, **kw):
        self.kayit.append((kind, kw))


class _MockOrganism:
    """
    Organism.__init__ ve tik_at'deki yasam/dikkat kısımlarını izole eden stub.
    Gerçek Organism sınıfı numpy gerektiriyor; bu stub sadece ilgili mantığı
    tekrarlayarak test eder.
    """

    def __init__(self, cfg, state_ticks, drives):
        self.cfg = cfg
        self.state = {"ticks": state_ticks}
        self.drives = drives
        self.jour = _Jour()

        # Yasam başlatma (organism.py'den kopyalanan mantık)
        cfg_yasam = self.cfg.get("yasam", {})
        self.yasam = ym.YasamDongusu(
            maks_yas_tik=int(cfg_yasam.get("maks_tik", 10_000)),
            dogum_tik=int(self.state.get("ticks", 0)),
            cocuk_siniri=int(cfg_yasam.get("cocuk_siniri", 3)),
        )
        # Dikkat başlatma
        self.dikkat = dk.DikkatOdagi()

    def yas_kontrol(self, tik):
        """tik_at()'teki yasam kontrol mantığını tekralar."""
        olum_sebe = self.yasam.sonuclandi(self.drives, tik)
        if olum_sebe == "yas_siniri":
            self.yasam.kaydet_olum("yas_siniri", tik)
            return False, "yas_siniri"
        if olum_sebe == "enerji_bitisi" and not self.drives.alive:
            return False, "enerji_bitisi"
        return True, None

    def dikkat_uygula(self, stim_ust):
        """tik_at()'teki dikkat uygulama mantığını tekralar."""
        return self.dikkat.guncelle(self.drives, stim_ust)


# ---------------------------------------------------------------- testler

def test_yasam_baslatilir():
    cfg = {"yasam": {"maks_tik": 5000, "cocuk_siniri": 2}}
    org = _MockOrganism(cfg, state_ticks=100, drives=_Drives())
    assert org.yasam.dogum_tik == 100
    assert org.yasam.maks_yas_tik == 5000
    assert org.yasam.cocuk_siniri == 2
    assert org.yasam.cocuk_sayisi == 0
    assert org.yasam.yas(100) == 0
    assert org.yasam.yas(6000) == 5900


def test_yasam_varsayilan_degerler():
    cfg = {}
    org = _MockOrganism(cfg, state_ticks=0, drives=_Drives())
    assert org.yasam.maks_yas_tik == 10_000
    assert org.yasam.cocuk_siniri == 3


def test_dikkat_baslatilir():
    cfg = {}
    org = _MockOrganism(cfg, state_ticks=0, drives=_Drives())
    assert org.dikkat is not None
    assert len(org.dikkat.agirliklar) == 48
    assert all(w == 1.0 for w in org.dikkat.agirliklar)


def test_yas_kontrol_yas_siniri():
    cfg = {"yasam": {"maks_tik": 1000, "cocuk_siniri": 3}}
    org = _MockOrganism(cfg, state_ticks=0, drives=_Drives())
    devam, sebep = org.yas_kontrol(1100)
    assert devam is False
    assert sebep == "yas_siniri"
    assert org.yasam.olum_bilgisi is not None
    assert org.yasam.olum_bilgisi["sebep"] == "yas_siniri"


def test_yas_kontrol_devam_ediyor():
    cfg = {"yasam": {"maks_tik": 10000, "cocuk_siniri": 3}}
    org = _MockOrganism(cfg, state_ticks=0, drives=_Drives())
    devam, sebep = org.yas_kontrol(5000)
    assert devam is True
    assert sebep is None


def test_dikkat_tehlikede_enerji_agirligi():
    cfg = {}
    org = _MockOrganism(cfg, state_ticks=0, drives=_Drives())
    org.drives.in_danger = True
    org.drives.energy = 20.0
    stim = [0.5] * 48
    sonuc = org.dikkat_uygula(stim)
    from noral_beyn import IDX_ENERJI, IDX_ACI, IDX_TEHLIKE
    assert sonuc[IDX_ENERJI] > 0.5
    assert sonuc[IDX_ACI] > 0.5
    assert sonuc[IDX_TEHLIKE] > 0.5


def test_dikkat_rahatlama_surpriz_agirligi():
    cfg = {}
    org = _MockOrganism(cfg, state_ticks=0, drives=_Drives())
    org.drives.energy = 100.0
    org.drives.hunger = 10.0
    org.drives.in_danger = False
    stim = [0.5] * 48
    sonuc = org.dikkat_uygula(stim)
    from noral_beyn import IDX_SURPRIZ, IDX_GOREV
    assert sonuc[IDX_SURPRIZ] > 0.5
    assert sonuc[IDX_GOREV] > 0.5


def test_dikkat_toplam_agirlik_degismez_ortalama():
    """Dikkat ağırlıklarının ortalaması 1.0 civarında olmalı (sinyal bozulmasın)."""
    cfg = {}
    org = _MockOrganism(cfg, state_ticks=0, drives=_Drives())
    stim = [1.0] * 48
    sonuc = org.dikkat_uygula(stim)
    ortalama = sum(sonuc) / len(sonuc)
    assert abs(ortalama - 1.0) < 0.3, ortalama


if __name__ == "__main__":
    adlar = [n for n in dir() if n.startswith("test_")]
    for ad in sorted(adlar):
        globals()[ad]()
        print("ok", ad)
    print("organism yasam+dikkat entegrasyon testleri: ALL PASSED")