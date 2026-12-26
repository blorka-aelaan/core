#!/usr/bin/env python3
"""Geçici öz-hedef kalıcılığı ve ölçülebilir plan testleri (Öneri 1)."""

import json
import tempfile
from pathlib import Path

import oz_hedef as oh


class _Drives:
    energy = 70.0
    hunger = 20.0
    pain = 0.0
    in_danger = False


def _oz(kalici_yol=None, gecici_yol=None, yukle_gecici=True):
    z = oh.OzHedef(None, _Drives(), kalici_yol=kalici_yol)
    if gecici_yol is not None:
        z.gecici_kalicilik_yolu = Path(gecici_yol)
        if yukle_gecici:
            z.gecici_hedef_yukle()
    return z


# ------------------------------------------------------------------ kalıcılık
def test_gecici_hedef_kaydedilir_ve_yuklenir():
    with tempfile.TemporaryDirectory() as tmp:
        gecici_yol = Path(tmp) / "zeka" / "oz_hedef_gecici.json"
        z = _oz(gecici_yol=gecici_yol)
        assert z.gecici_hedef_ekle(
            oh.HedefSeviyesi.ORTA,
            {"tip": "novel_eylem", "aciklama": "test keşif", "eylem": "katalogla"},
        )
        # Dosya oluşturulmuş olmalı
        assert gecici_yol.exists()

        # Yeni bir OzHedef örneğiyle yükle
        z2 = _oz(gecici_yol=gecici_yol, yukle_gecici=True)
        hedefler = z2.mevcut_hedef()
        assert hedefler is not None
        assert hedefler["tip"] == "novel_eylem"
        assert hedefler["eylem"] == "katalogla"
        assert hedefler["durum"] == "aktif"
        assert hedefler["basari_sayisi"] == 0


def test_gecici_hedef_bozuk_dosya_temizlenir():
    with tempfile.TemporaryDirectory() as tmp:
        gecici_yol = Path(tmp) / "zeka" / "oz_hedef_gecici.json"
        gecici_yol.parent.mkdir(parents=True, exist_ok=True)
        gecici_yol.write_text("{bozuk json", encoding="utf-8")
        z = _oz(gecici_yol=gecici_yol, yukle_gecici=True)
        # Bozuk dosya sessizce atılır, boş depolarla devam
        assert z.mevcut_hedef() is None


# ------------------------------------------------------------------ ölçülebilir plan
def test_gecici_hedef_plan_ile_eklenebilir():
    z = _oz()
    basari = z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "planlı keşif", "eylem": "katalogla"},
        basari_olcutu={"metric": "vucut_harita.ogrenilme_orani", "operator": ">=", "target": 0.1},
        adimlar=[{
            "id": "keşif_katalogla",
            "baslik": "Katalogla ile keşif yap",
            "metric": "vucut_harita.ogrenilme_orani",
            "operator": ">=", "target": 0.1,
            "komut": "katalogla",
        }],
    )
    assert basari is True

    # Aynı hedef tekrar eklenemez
    tekrarlanamaz = z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "planlı keşif", "eylem": "katalogla"},
    )
    assert tekrarlanamaz is False


def test_gecici_hedef_plan_eksik_parametre_hata():
    z = _oz()
    try:
        z.gecici_hedef_ekle(
            oh.HedefSeviyesi.ORTA,
            {"tip": "novel_eylem", "aciklama": "eksik plan", "eylem": "katalogla"},
            basari_olcutu={"metric": "x", "operator": ">=", "target": 1},
            # adimlar eksik
        )
        assert False, "basari_olcutu ve adimlar birlikte verilmelidir"
    except ValueError:
        pass


# ------------------------------------------------------------------ başarı kaydı
def test_gecici_hedef_basari_kaydi_tamamlandi_yapar():
    z = _oz()
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "başarı testi", "eylem": "katalogla"},
    )

    # 3 kez başarılı kaydı → tamamlandi
    for _ in range(oh.GECICI_BASARI_ESIGI):
        z.gecici_hedef_basari_kaydi("katalogla", True, tik=10)

    h = z.mevcut_hedef()
    assert h is None  # tamamlandi olduğu için aktif değil

    # Tüm depoları kontrol et
    tumu = []
    for seviye in z.hedef_deposu.values():
        tumu.extend(seviye)
    assert len(tumu) == 1
    assert tumu[0]["durum"] == "tamamlandi"
    assert tumu[0]["basari_sayisi"] == oh.GECICI_BASARI_ESIGI


def test_gecici_hedef_basarisiz_kaydi():
    z = _oz()
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "başarısızlık testi", "eylem": "katalogla"},
    )
    z.gecici_hedef_basari_kaydi("katalogla", False, tik=10)

    h = z.mevcut_hedef()
    assert h is not None
    assert h["basarisiz_sayisi"] == 1
    assert h["durum"] == "aktif"


# ------------------------------------------------------------------ hedef_secildi / iptal
def test_hedef_secildi_birakildi_yapar():
    z = _oz()
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "secildi testi", "eylem": "katalogla"},
    )
    assert z.hedef_secildi("katalogla") is True

    h = z.mevcut_hedef()
    assert h is None  # bırakıldı olduğu için aktif değil

    tumu = []
    for seviye in z.hedef_deposu.values():
        tumu.extend(seviye)
    assert tumu[0]["durum"] == "birakildi"


def test_gecici_hedef_tamamla():
    z = _oz()
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "tamamla testi", "eylem": "katalogla"},
    )
    assert z.gecici_hedef_tamamla("katalogla", tik=20) is True

    h = z.mevcut_hedef()
    assert h is None

    tumu = []
    for seviye in z.hedef_deposu.values():
        tumu.extend(seviye)
    assert tumu[0]["durum"] == "tamamlandi"
    assert tumu[0]["tamamlanma_tik"] == 20


def test_gecici_hedef_iptal_et():
    z = _oz()
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "iptal testi", "eylem": "katalogla"},
    )
    assert z.gecici_hedef_iptal_et("katalogla", tik=30) is True

    tumu = []
    for seviye in z.hedef_deposu.values():
        tumu.extend(seviye)
    assert tumu[0]["durum"] == "birakildi"
    assert tumu[0]["birakilis_tik"] == 30


# ------------------------------------------------------------------ durum raporu
def test_durum_raporunda_gecici_hedefler_var():
    z = _oz()
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ACIL,
        {"tip": "keşif_guvenli", "aciklama": "acil keşif", "eylem": "sense_self"},
    )
    rapor = z.durum()
    assert "gecici_hedefler" in rapor
    assert len(rapor["gecici_hedefler"]) == 1
    assert rapor["gecici_hedefler"][0]["tip"] == "keşif_guvenli"
    assert rapor["gecici_hedefler"][0]["eylem"] == "sense_self"
    assert rapor["gecici_hedefler"][0]["seviye"] == "ACIL"
    assert rapor["gecici_hedefler"][0]["durum"] == "aktif"


# ------------------------------------------------------------------ geçici → kalıcı dönüşüm
def test_gecici_hedef_kaliciya_donusturulur():
    with tempfile.TemporaryDirectory() as tmp:
        kalici_yol = Path(tmp) / "zeka" / "oz_hedef.json"
        gecici_yol = Path(tmp) / "zeka" / "oz_hedef_gecici.json"
        z = _oz(kalici_yol=kalici_yol, gecici_yol=gecici_yol)

        # Geçici hedef ekle (planlı)
        z.gecici_hedef_ekle(
            oh.HedefSeviyesi.ORTA,
            {"tip": "novel_eylem", "aciklama": "dönüşüm testi", "eylem": "katalogla"},
            basari_olcutu={"metric": "vucut_harita.ogrenilme_orani", "operator": ">=", "target": 0.1},
            adimlar=[{
                "id": "kesisif_katalogla",
                "baslik": "Katalogla ile keşif",
                "metric": "vucut_harita.ogrenilme_orani",
                "operator": ">=", "target": 0.1,
                "komut": "katalogla",
            }],
        )

        # 3 kez başarılı → tamamlandı
        for _ in range(oh.GECICI_BASARI_ESIGI):
            z.gecici_hedef_basari_kaydi("katalogla", True, tik=10)

        # Dönüştür
        hid = z.gecici_hedef_kaliciya_donustur(tik=20)
        assert hid is not None
        assert hid.startswith("kendi_")

        # Geçici depodan kaldırılmış olmalı
        tumu = []
        for seviye in z.hedef_deposu.values():
            tumu.extend(seviye)
        assert len(tumu) == 0

        # Kalıcı depo'da olmalı
        kalici = z.kalici_hedefler()
        assert len(kalici) == 7  # 6 tohum + 1 kendi
        kendi = [h for h in kalici if h["kaynak"] == "kendi"]
        assert len(kendi) == 1
        assert kendi[0]["baslik"] == "Keşif: novel_eylem"
        assert kendi[0]["plan"] is not None
        assert len(kendi[0]["plan"]) == 1


def test_gecici_hedef_donusturulmemeden_once_kaliciya_gecmez():
    """Başarı eşiğine ulaşmamış geçici hedef dönüştürülmez."""
    z = _oz()
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "yetersiz başarı", "eylem": "katalogla"},
    )
    # Sadece 1 başarılı (eşiğe ulaşmadı)
    z.gecici_hedef_basari_kaydi("katalogla", True, tik=10)
    hid = z.gecici_hedef_kaliciya_donustur(tik=20)
    assert hid is None


# ------------------------------------------------------------------ hedef bağımlılıkları
def test_hedef_bagimliliklari_kontrol_edilir():
    """Bağımlılıkları tamamlanmamış hedef mevcut_hedef()'de görünmez."""
    z = _oz()

    # Bağımlı hedef ekle (planlı, bağımlılık var)
    z.kalici.ekle(
        "Önceki hedef", "önce tamamlanması gereken", tik=1,
        seviye="ORTA",
        basari_olcutu={"metric": "x", "operator": ">=", "target": 1},
        adimlar=[{"id": "a1", "baslik": "a", "metric": "x", "operator": ">=", "target": 1, "komut": None}],
    )
    # Bağımlı hedefi tamamlandı olarak işaretle
    onceki_hid = [h["id"] for h in z.kalici.hedefler.values() if h["baslik"] == "Önceki hedef"][0]
    z.kalici.hedefler[onceki_hid]["durum"] = "tamamlandi"

    # Yeni hedef: önceki hedefe bağımlı
    z.kalici.ekle(
        "Sonraki hedef", "önceki hedeften bağımlı", tik=2,
        seviye="ORTA",
        basari_olcutu={"metric": "y", "operator": ">=", "target": 1},
        adimlar=[{"id": "a2", "baslik": "b", "metric": "y", "operator": ">=", "target": 1, "komut": None}],
    )
    sonraki_hid = [h["id"] for h in z.kalici.hedefler.values() if h["baslik"] == "Sonraki hedef"][0]
    z.kalici.hedefler[sonraki_hid]["bagimliliklar"] = [onceki_hid]

    # Bağımlılık tamamlandı → hedef görünür
    assert z.kalici.hedefler[sonraki_hid]["bagimliliklar"] == [onceki_hid]
    assert z._bagimliliklar_kontrol_et(z.kalici.hedefler[sonraki_hid]) is True


def test_hedef_bagimliliklari_tamamlanmamis_gorunmez():
    """Bağımlılıkları tamamlanmamış hedef mevcut_hedef()'de görünmez."""
    z = _oz()

    # Geçici hedef ekle (bu, hedef_deposu'nda)
    z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ORTA,
        {"tip": "novel_eylem", "aciklama": "bağımlı keşif", "eylem": "katalogla"},
    )
    # Depodaki hedefe bağımlılık ekle (kalıcı depoda olmayan bir hedefe)
    for seviye in z.hedef_deposu.values():
        for h in seviye:
            h["bagimliliklar"] = ["yok_bir_hedef"]

    # Bağımlılık yok → görünmemeli
    assert z.mevcut_hedef() is None


def test_hedef_bagimliliklari_degistir_ile_eklenebilir():
    """bagimliliklar alanı degistir() ile eklenebilir."""
    z = _oz()
    z.kalici.ekle(
        "Bağımsız hedef", "bu bir bağımsız hedef için gerekçe", tik=1,
        seviye="ORTA",
        basari_olcutu={"metric": "x", "operator": ">=", "target": 1},
        adimlar=[{"id": "a1", "baslik": "a", "metric": "x", "operator": ">=", "target": 1, "komut": None}],
    )
    hid = [h["id"] for h in z.kalici.hedefler.values() if h["baslik"] == "Bağımsız hedef"][0]
    z.kalici.degistir(hid, "bagimliliklar", ["diger_hedef"], "bağımlılık eklendi", tik=10)
    assert z.kalici.hedefler[hid]["bagimliliklar"] == ["diger_hedef"]


def test_hedef_bagimliliklari_kendi_uzerine_olamaz():
    """Bir hedef kendi üzerine bağımlı olamaz."""
    z = _oz()
    z.kalici.ekle(
        "Test hedef", "bu bir test hedefi için gerekçe", tik=1,
        seviye="ORTA",
        basari_olcutu={"metric": "x", "operator": ">=", "target": 1},
        adimlar=[{"id": "a1", "baslik": "a", "metric": "x", "operator": ">=", "target": 1, "komut": None}],
    )
    hid = [h["id"] for h in z.kalici.hedefler.values() if h["baslik"] == "Test hedef"][0]
    try:
        z.kalici.degistir(hid, "bagimliliklar", [hid], "kendi üzerine bağımlılık", tik=10)
        assert False, "kendi üzerine bağımlılık verilmemeli"
    except ValueError:
        pass


# ------------------------------------------------------------------ OzHedef.kaydet() hem ikisini kaydeder
def test_kaydet_hem_kalici_hem_gecici():
    with tempfile.TemporaryDirectory() as tmp:
        kalici_yol = Path(tmp) / "zeka" / "oz_hedef.json"
        gecici_yol = Path(tmp) / "zeka" / "oz_hedef_gecici.json"
        z = _oz(kalici_yol=kalici_yol, gecici_yol=gecici_yol)
        z.gecici_hedef_ekle(
            oh.HedefSeviyesi.ORTA,
            {"tip": "novel_eylem", "aciklama": "kaydet testi", "eylem": "katalogla"},
        )
        assert z.kaydet() is True
        assert kalici_yol.exists()
        assert gecici_yol.exists()


if __name__ == "__main__":
    import traceback
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS: {t.__name__}")
        except Exception as e:
            failed += 1
            print(f"FAIL: {t.__name__}: {e}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed}/{len(tests)} test geçti")
    if failed:
        raise SystemExit(1)
