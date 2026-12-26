from pathlib import Path
from types import SimpleNamespace

import pytest

from dusunme import Dusunme
from organism import Organism
from noral_beyn import KOMUT_ACIL_DINLEN, KOMUT_AG_TARA, KOMUT_GUVENLI_MOD, \
    KOMUT_KAPAT_AG, KOMUT_INDEKSI, NöralUstBeyn
from teshis_egitim import journal_verisi, sentetik_veri


def _ust() -> NöralUstBeyn:
    ust = NöralUstBeyn.__new__(NöralUstBeyn)
    ust.teshis_oncelik = {}
    ust.son_teshis_sonucu = None
    ust.teshis_cozulen_engel = None
    ust.journal = SimpleNamespace(log=lambda *args, **kwargs: None)
    return ust


def test_teshis_ozellikleri_48_den_16_ya_eslenir():
    sinyal = [0.0] * 48
    sinyal[0:4] = [0.8, 0.2, 0.4, 0.3]
    sinyal[4:6] = [1.0, 0.0]
    sinyal[24] = 1.0
    sinyal[36], sinyal[45], sinyal[46] = 0.7, 0.9, 0.8
    sinyal[19], sinyal[23], sinyal[25] = 0.6, 0.5, 0.4
    onceki = [0.0] * 48
    onceki[0], onceki[46], onceki[25] = 0.9, 0.4, 0.1

    ozellik = Dusunme.teshis_ozellikleri(
        sinyal,
        onceki_sinyal_v=onceki,
        son_eylem_basari=1.0,
    )

    assert len(ozellik) == 16
    assert ozellik[:7] == [0.8, 0.2, 0.4, 0.3, 1.0, 0.0, 1.0]
    assert ozellik[7:12] == [0.7, 0.9, 0.8, 0.6, 0.5]
    assert ozellik[12:15] == pytest.approx([-0.1, 0.4, 0.3])
    assert ozellik[15] == 1.0


def test_donanim_teshisi_asm_cagirmaz_ve_dinlenme_onceligi_verir():
    ust = _ust()
    ust.asm_ornek_coz = lambda **kwargs: pytest.fail("DONANIM ASM çağırmamalı")

    sonuc = ust.teshis_isle({
        "ana_sinif": "DONANIM",
        "alt_sinif": "DONANIM_KAYNAK",
    })

    assert sonuc["islem"] == "donanim"
    assert ust.teshis_oncelik[KOMUT_INDEKSI[KOMUT_ACIL_DINLEN]] > 0
    assert ust.teshis_oncelik[KOMUT_INDEKSI[KOMUT_GUVENLI_MOD]] > 0


def test_yazilim_teshisi_asm_ornek_coz_u_cagirir():
    ust = _ust()
    cagrilar = []

    def asm_ornek_coz(*, egitim, dogrulama):
        cagrilar.append((egitim, dogrulama))
        return {"cozuldu": True, "program": ["mov rax, rbx"]}

    ust.asm_ornek_coz = asm_ornek_coz
    ust.eylem_ogren = lambda ad, odul: 1.0
    egitim = [{"input": {"rax": 1}, "output": {"rax": 2}}]
    dogrulama = [{"input": {"rax": 3}, "output": {"rax": 4}}]

    sonuc = ust.teshis_isle(
        {
            "ana_sinif": "YAZILIM",
            "alt_sinif": "YAZILIM_VERI_KILIT",
        },
        {"ornek_ciftler": {"egitim": egitim, "dogrulama": dogrulama}},
    )

    assert cagrilar == [(egitim, dogrulama)]
    assert sonuc["cozuldu"] is True
    assert sonuc["odul"] == 1.0
    assert sonuc["kanit_tukendi"] is True
    assert ust.teshis_cozulen_engel["program"] == ["mov rax, rbx"]


def test_yazilim_teshisi_engeli_cozup_sonra_odul_verir():
    ust = _ust()
    olaylar = []
    ust.asm_ornek_coz = lambda **kwargs: {
        "cozuldu": True,
        "program": ["mov rax, rbx"],
    }
    ust.teshis_engel_cozucu = lambda engel: olaylar.append(engel) or True
    ust.eylem_ogren = lambda ad, odul: olaylar.append((ad, odul)) or 1.0

    sonuc = ust.teshis_isle(
        {
            "ana_sinif": "YAZILIM",
            "alt_sinif": "YAZILIM_VERI_KILIT",
        },
        {
            "engel_anahtari": "besin_checksum",
            "ornek_ciftler": {
                "egitim": [{"input": {"rax": 1}, "output": {"rax": 2}}],
                "dogrulama": [{"input": {"rax": 3}, "output": {"rax": 4}}],
            },
        },
    )

    assert olaylar == ["besin_checksum", ("asm_ogren", 1.0)]
    assert sonuc["cozuldu"] is True
    assert sonuc["kanit_tukendi"] is True
    assert ust.teshis_cozulen_engel["uygulandi"] is True


def test_yazilim_teshisi_engel_cozulmezse_odul_vermez():
    ust = _ust()
    ust.asm_ornek_coz = lambda **kwargs: {
        "cozuldu": True,
        "program": ["mov rax, rbx"],
    }
    ust.teshis_engel_cozucu = lambda engel: False
    ust.eylem_ogren = lambda ad, odul: pytest.fail("engel çözülmeden ödül verilmemeli")

    sonuc = ust.teshis_isle(
        {
            "ana_sinif": "YAZILIM",
            "alt_sinif": "YAZILIM_VERI_KILIT",
        },
        {
            "engel_anahtari": "besin_checksum",
            "ornek_ciftler": {
                "egitim": [{"input": {"rax": 1}, "output": {"rax": 2}}],
                "dogrulama": [{"input": {"rax": 3}, "output": {"rax": 4}}],
            },
        },
    )

    assert sonuc["islem"] == "hata"
    assert sonuc["hata"] == "engel_cozulmedi"
    assert sonuc["kanit_tukendi"] is False
    assert ust.teshis_cozulen_engel is None


def test_ag_anomalisi_ag_tara_ve_kapat_ag_onceligi_verir():
    ust = _ust()
    sonuc = ust.teshis_isle({
        "ana_sinif": "YAZILIM",
        "alt_sinif": "YAZILIM_AG_ANOMALI",
    })

    assert sonuc["islem"] == "ag"
    assert ust.teshis_oncelik[KOMUT_INDEKSI[KOMUT_AG_TARA]] > 0
    assert ust.teshis_oncelik[KOMUT_INDEKSI[KOMUT_KAPAT_AG]] > 0


def test_donanim_teshisi_kanit_tuketmez():
    ust = _ust()
    sonuc = ust.teshis_isle(
        {
            "ana_sinif": "DONANIM",
            "alt_sinif": "DONANIM_KAYNAK",
        },
        {
            "ornek_ciftler": {
                "egitim": [{"input": {"rax": 1}, "output": {"rax": 2}}],
                "dogrulama": [{"input": {"rax": 3}, "output": {"rax": 4}}],
            },
        },
    )

    assert sonuc["islem"] == "donanim"
    assert "kanit_tukendi" not in sonuc


def test_sentetik_veri_ve_journal_zenginlestirme_sekli(tmp_path: Path):
    veri = sentetik_veri(300, seed=3)
    assert len(veri) == 300
    assert all(len(x) == 16 and len(y) == 9 for x, y in veri)

    journal = tmp_path / "journal.jsonl"
    journal.write_text(
        '{"kind":"hata"}\n'
        '{"kind":"kullan_duraklama"}\n'
        '{"kind":"uzuv_risk"}\n',
        encoding="utf-8",
    )
    zengin = journal_verisi(journal)
    assert len(zengin) == 3


def test_organism_tehis_sorun_kaniti_tek_kullanimlik_kaydedilir():
    organism = Organism.__new__(Organism)
    organism._teshis_sorun_kaniti = None
    organism._teshis_engeller = set()
    organism.jour = SimpleNamespace(log=lambda *args, **kwargs: None)
    egitim = [{"input": {"rax": 1}, "output": {"rax": 2}}]
    dogrulama = [{"input": {"rax": 3}, "output": {"rax": 4}}]

    organism.teshis_sorun_kaniti_ayarla({
        "ornek_ciftler": {
            "egitim": egitim,
            "dogrulama": dogrulama,
        },
        "engel_anahtari": "besin_checksum",
    })

    assert organism._teshis_sorun_kaniti == {
        "ornek_ciftler": {
            "egitim": egitim,
            "dogrulama": dogrulama,
        },
        "engel_anahtari": "besin_checksum",
    }
    assert organism._teshis_engeller == {"besin_checksum"}
    assert organism.teshis_engel_kilitli_mi("besin_checksum") is True
    assert organism.teshis_engel_coz("besin_checksum") is True
    assert organism.teshis_engel_coz("besin_checksum") is False
    assert organism.teshis_engel_kilitli_mi("besin_checksum") is False
    with pytest.raises(ValueError):
        organism.teshis_sorun_kaniti_ayarla({
            "ornek_ciftler": {"egitim": [], "dogrulama": []},
        })


def test_engel_coz_journal_hatasinda_kilidi_korur():
    organism = Organism.__new__(Organism)
    organism._teshis_engeller = {"besin_checksum"}

    def log_hatası(*args, **kwargs):
        raise OSError("journal yazma hatası")

    organism.jour = SimpleNamespace(log=log_hatası)

    with pytest.raises(OSError):
        organism.teshis_engel_coz("besin_checksum")
    assert organism.teshis_engel_kilitli_mi("besin_checksum") is True
