from arabeyn import AraBeyn, TARIHCE_TAVANI
from organism import Organism


class _SinyalBeyni:
    def __init__(self, sinyal=(75.0, 1)):
        self.sinyal = sinyal
        self.egitim = None
        self.sinyal_durumu = None

    def uretsaglik_sinyeli(self, durum):
        self.sinyal_durumu = durum
        return self.sinyal

    def ogren_saglik(self, durum, puan, sinif):
        self.egitim = (durum, puan, sinif)


def test_ilk_notr_sinyal_ust_beyne_iletilir():
    iletilen = []
    beyin = _SinyalBeyni()
    ara = AraBeyn(ust_callback=lambda *sinyal: iletilen.append(sinyal))
    ara.bagla("mind", beyin)

    assert ara.durum_raporu()["mind"] == {"puan": None, "sinif": None}
    assert ara.guncelle("mind", {}, 1)
    assert iletilen == [("mind", 75.0, 1, 1)]
    assert not ara.guncelle("mind", {}, 2)


def test_tik_gecmisi_sinirli_kalir():
    beyin = _SinyalBeyni()
    ara = AraBeyn()
    ara.bagla("mind", beyin)

    for tik in range(TARIHCE_TAVANI + 100):
        beyin.sinyal = (float(tik % 151), tik % 3)
        ara.guncelle("mind", {}, tik)

    assert len(ara.tarihce) == TARIHCE_TAVANI


def test_organism_saglik_sinyalini_ayri_kanaldan_iletir():
    beyin = _SinyalBeyni()
    iletilen = []
    organism = Organism.__new__(Organism)
    organism.mind = beyin
    organism.ara_beyn = AraBeyn(
        ust_callback=lambda *sinyal: iletilen.append(sinyal)
    )
    organism.ara_beyn.bagla("mind", beyin)

    organism._beyin_saglik_guncelle(10, "rest", 0.0, {"merak": 0.2})

    assert beyin.egitim == (
        {"komut": "rest", "dogru": True, "surpriz": 0.2},
        75.0,
        "Normal",
    )
    assert beyin.sinyal_durumu == {
        "komut": "rest", "dogru": True, "surpriz": 0.2
    }
    assert iletilen == [("mind", 75.0, 1, 10)]
