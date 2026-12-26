#!/usr/bin/env python3
"""test_organism_kopru_entegre.py — Organizm-kopru veto entegrasyon testleri.

cocuk_olustur eylemi seçildiğinde hedef köprüsü (hedef_kopru.HedefKopru)
vetosu gerçekten eylemi engelliyor mu? Bu test mock nesnelerle
Organism.tik_at() içindeki kopru veto mantığını doğrular.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

import zeka  # noqa: E402
import hedef_kopru as hk  # noqa: E402
import noral_beyn as nb  # noqa: E402
import oz_hedef as oh  # noqa: E402


class _Drives:
    energy = 90.0
    hunger = 10.0
    pain = 0.0
    in_danger = False
    alive = True
    energy_cap = 150.0
    sleep = 0.0


class _Ust:
    """Üst beyin mock'u: hedef_kopru referansı içerir."""

    def __init__(self, kopru):
        self.hedef_kopru = kopru
        self.last_hedef_kopru = {}


class _Jour:
    def __init__(self):
        self.kayit = []

    def log(self, kind, **kw):
        self.kayit.append((kind, kw))

    def tur(self, kind):
        return [kw for k, kw in self.kayit if k == kind]


class _OrganismStub:
    """
    Organism.tik_at() içindeki cocuk_olustur bloğunun kopru veto kısmını
    izole eden stub. Gerçek Organism sınıfının import'ını (numpy gerektirir)
    atmak için sadece kopru veto mantığını burada tekrarlıyoruz.
    """

    def __init__(self, ust, drives, tik, jour):
        self.ust = ust
        self.drives = drives
        self.tik = tik
        self.jour = jour
        self.yasam = oh.OzHedef(None, _Drives(), kalici_yol=None).yasam if hasattr(
            oh.OzHedef(None, _Drives(), kalici_yol=None), "yasam"
        ) else None
        # YasamDongusu yoksa direkt kur
        import yasam as ym
        self.yasam = ym.YasamDongusu(maks_yas_tik=10000, dogum_tik=0)

    def cocuk_olustur_dene(self):
        """
        Organism.tik_at()'taki cocuk_olustur bloğunun kopru veto mantığını
        aynen kopyalar. Döndürür: (uygulandi_mu, engel_sebebi|None)
        """
        kopru = getattr(self.ust, "hedef_kopru", None)
        kopru_veto = False
        if kopru is not None:
            try:
                bias_sonuc = kopru.komut_bias("cocuk_olustur")
                if bias_sonuc["bias"] < 0.0:
                    kopru_veto = True
                    self.jour.log("ureme_kopru_veto",
                                  bias=bias_sonuc["bias"],
                                  etkenler=bias_sonuc["etkenler"],
                                  tik=self.tik)
            except Exception:
                pass

        if kopru_veto:
            return False, "kopru_veto"
        if self.yasam.ureme_mumkun_mu(self.drives, self.tik):
            return True, None
        return False, "yonetsel_red"


# ---------------------------------------------------------------- testler

def test_kopru_veto_cocuk_olusturu_engeller():
    """
    tohum_ureme seviyesi düşük (0.1) ve tohum_beden de düşük (0.3) olduğunda:
    - Üreme eşiği veto'su tetiklenir (tohum_beden < 0.50)
    - cocuk_olustur engellenir
    """
    z = oh.OzHedef(None, _Drives())
    for hid, sev in {"tohum_ureme": 0.1, "tohum_beden": 0.3}.items():
        z.kalici.hedefler[hid]["son_olcum"] = {
            "tik": 1, "zaman": 1_800_000_000.0, "seviye": sev,
            "puan": None, "metrikler": {}, "not": ""}
    k = z.kopru_olustur(list(nb.KOMUTLAR))

    ust = _Ust(k)
    jour = _Jour()
    stub = _OrganismStub(ust, _Drives(), tik=2000, jour=jour)

    uygulandi, sebep = stub.cocuk_olustur_dene()
    assert uygulandi is False
    assert sebep == "kopru_veto", sebep
    assert len(jour.tur("ureme_kopru_veto")) == 1


def test_kopru_veto_yoksa_ureme_uygulanabilir():
    """
    tohum_ureme yüksek (0.8) ve tohum_beden yüksek (0.8) olduğunda:
    - Üreme eşiği veto'su yok
    - cocuk_olustur uygulanabilir
    """
    z = oh.OzHedef(None, _Drives())
    for hid, sev in {"tohum_ureme": 0.8, "tohum_beden": 0.8}.items():
        z.kalici.hedefler[hid]["son_olcum"] = {
            "tik": 1, "zaman": 1_800_000_000.0, "seviye": sev,
            "puan": None, "metrikler": {}, "not": ""}
    k = z.kopru_olustur(list(nb.KOMUTLAR))

    ust = _Ust(k)
    jour = _Jour()
    stub = _OrganismStub(ust, _Drives(), tik=2000, jour=jour)

    uygulandi, sebep = stub.cocuk_olustur_dene()
    assert uygulandi is True
    assert sebep is None
    assert len(jour.tur("ureme_kopru_veto")) == 0


def test_kopru_olmadan_ureme_uygulanabilir():
    """
    Üst beynin hedef_kopru None ise kopru veto atlanır,
    sadece yasam koşulları kontrol edilir.
    """
    ust = _Ust(None)
    jour = _Jour()
    stub = _OrganismStub(ust, _Drives(), tik=2000, jour=jour)

    uygulandi, sebep = stub.cocuk_olustur_dene()
    assert uygulandi is True
    assert sebep is None


def test_kopru_hata_karari_bozmaz():
    """
    Kopru hata verirse karar akışı sürer, cocuk_olustur engellenmez.
    """
    class BozukKopru:
        def komut_bias(self, komut):
            raise RuntimeError("beklenmedik kopru hatasi")

    z = oh.OzHedef(None, _Drives())
    for hid, sev in {"tohum_ureme": 0.8, "tohum_beden": 0.8}.items():
        z.kalici.hedefler[hid]["son_olcum"] = {
            "tik": 1, "zaman": 1_800_000_000.0, "seviye": sev,
            "puan": None, "metrikler": {}, "not": ""}
    k = z.kopru_olustur(list(nb.KOMUTLAR))
    kopru_hata = BozukKopru()

    ust = _Ust(kopru_hata)
    jour = _Jour()
    stub = _OrganismStub(ust, _Drives(), tik=2000, jour=jour)

    uygulandi, sebep = stub.cocuk_olustur_dene()
    assert uygulandi is True
    assert sebep is None
    assert len(jour.tur("ureme_kopru_veto")) == 0


if __name__ == "__main__":
    adlar = [n for n in dir() if n.startswith("test_")]
    for ad in sorted(adlar):
        globals()[ad]()
        print("ok", ad)
    print("organism-kopru entegrasyon testleri: ALL PASSED")