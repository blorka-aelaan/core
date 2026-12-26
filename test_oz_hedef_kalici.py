#!/usr/bin/env python3
"""Kalıcı öz-hedef deposu + bayat ag_tara bayrağı düzeltmesi testleri."""

import json
import tempfile
from pathlib import Path

import oz_hedef as oh
import noral_beyn as ub
from decision import DecisionEngine


class _Drives:
    energy = 70.0
    hunger = 20.0
    pain = 0.0
    in_danger = False


def _oz(yol=None):
    return oh.OzHedef(None, _Drives(), kalici_yol=yol)


# ------------------------------------------------------------------ tohumlar
def test_tohumlar_gerekceli_ve_miras():
    z = _oz()
    h = z.kalici_hedefler()
    assert len(h) == 6
    for g in h:
        assert g["kaynak"] == "tohum" and g["miras"] is True
        assert len(g["gerekce"]) >= oh.MIN_GEREKCE and g["durum"] == "aktif"
    assert z.durum()["kalici"] == {"tohum": 6, "kendi": 0, "aktif": 6}


def test_tohum_degisikligi_bekleme_ve_gerekce():
    z = _oz()
    hid = "tohum_cevre"
    try:
        z.hedef_degistir(hid, "baslik", "Yeni başlık", "yeterince uzun gerekçe", tik=100)
        assert False, "bekleme süresi dolmadan değişmemeliydi"
    except PermissionError:
        pass
    try:
        z.hedef_degistir(hid, "baslik", "Yeni", "kısa", tik=oh.TOHUM_BEKLEME_TIK)
        assert False, "gerekçesiz değişmemeliydi"
    except ValueError:
        pass
    t = oh.TOHUM_BEKLEME_TIK + 10
    z.hedef_degistir(hid, "baslik", "Çevreni ve komşularını anla", "komşu kavramı eklendi", tik=t)
    g = next(x for x in z.kalici_hedefler() if x["id"] == hid)
    assert g["baslik"] == "Çevreni ve komşularını anla"
    assert g["degisiklikler"][-1]["eski"] == "Çevreni anla"
    # değişiklikten sonra bekleme süresi yeniden başlar
    try:
        z.hedef_degistir(hid, "durum", "beklemede", "tekrar değiştirme denemesi", tik=t + 1)
        assert False
    except PermissionError:
        pass


# ------------------------------------------------------------------ kendi hedefler
def test_kendi_hedef_kurallari():
    z = _oz()
    try:
        z.hedef_ekle("Komutları öğren", "", tik=1)
        assert False
    except ValueError:
        pass
    a = z.hedef_ekle("Debian komutlarını öğren", "bedenini tanımak için gerekli", tik=1, seviye="orta")
    b = z.hedef_ekle("debian komutlarını öğren", "aynı hedef tekrar eklenmemeli", tik=2)
    assert a == b and z.durum()["kalici"]["kendi"] == 1
    # kendi hedefte bekleme yok
    z.hedef_degistir(a, "seviye", "UZUN", "uzun vadeli olduğunu fark ettim", tik=3)
    for i in range(oh.MAX_KENDI_HEDEF - 1):
        z.hedef_ekle("hedef %d" % i, "sınır testi için gerekçe", tik=10 + i)
    try:
        z.hedef_ekle("fazla", "sınırı aşan hedef denemesi", tik=999)
        assert False
    except ValueError:
        pass


# ------------------------------------------------------------------ kalıcılık
def test_kalicilik_atomik_ve_tohum_korunur():
    with tempfile.TemporaryDirectory() as tmp:
        yol = Path(tmp) / "zeka" / "oz_hedef.json"
        z = _oz(yol)
        z.hedef_ekle("Ağı tanı", "komşuları ve cihazları ayırt etmek için", tik=5)
        t = oh.zaman_tiki() + oh.TOHUM_BEKLEME_TIK + 1
        z.hedef_degistir("tohum_beden", "gerekce", "değiştirilmiş gerekçe metni", "deneme için gerekçe", tik=t)
        assert z.kaydet() and yol.exists() and not list(yol.parent.glob("*.tmp"))
        z2 = _oz(yol)
        ids = {g["id"] for g in z2.kalici_hedefler()}
        assert "tohum_beden" in ids and any(i.startswith("kendi_") for i in ids)
        g = next(x for x in z2.kalici_hedefler() if x["id"] == "tohum_beden")
        assert g["gerekce"] == "değiştirilmiş gerekçe metni"  # tohum üzerine yazılmadı
        # koda sonradan eklenen tohum eksikse tamamlanır, mevcutlar korunur
        ham = json.loads(yol.read_text(encoding="utf-8"))
        ham["hedefler"] = [h for h in ham["hedefler"] if h["id"] != "tohum_cevre"]
        yol.write_text(json.dumps(ham), encoding="utf-8")
        z3 = _oz(yol)
        assert any(x["id"] == "tohum_cevre" for x in z3.kalici_hedefler())


def test_bozuk_dosya_yedeklenir_ve_cokmez():
    with tempfile.TemporaryDirectory() as tmp:
        yol = Path(tmp) / "oz_hedef.json"
        yol.write_text("{bozuk json", encoding="utf-8")
        z = _oz(yol)
        assert len(z.kalici_hedefler()) == 6
        assert list(Path(tmp).glob("oz_hedef.json.bozuk.*")), "bozuk dosya kanıt olarak saklanmalı"


# ------------------------------------------------------------------ yansıma
def test_yansima_sadece_oneri_uretir():
    z = _oz()
    assert z.yansima(10) is None  # vakti gelmedi
    hid = z.hedef_ekle("Deneme hedefi", "yansıma testi için gerekçe", tik=0)
    for t in (1, 2, 3):
        z.hedef_degerlendir(hid, -0.9, t, "kötü gitti")
    r = z.yansima(oh.YANSIMA_ARALIGI_TIK + 1)
    assert r is not None
    oneriler = {(o["hedef"], o["oneri"]) for o in r["oneriler"]}
    assert (hid, "gozden_gecir") in oneriler
    assert ("tohum_butunluk", "kanit_yok") in oneriler
    # öneri hiçbir şeyi değiştirmez
    assert next(x for x in z.kalici_hedefler() if x["id"] == hid)["durum"] == "aktif"
    assert z.yansima(oh.YANSIMA_ARALIGI_TIK + 2) is None  # aynı aralıkta tekrar yok


# ------------------------------------------------------------------ geriye uyum
def test_eski_arayuz_calisir():
    z = _oz()
    assert z.mevcut_hedef() is None
    # organism.py hedef_deposu'na doğrudan ekler
    z.hedef_deposu[oh.HedefSeviyesi.ACIL].append(
        {"tip": "acil_yem", "aciklama": "x", "eylem": "eat"})
    assert z.mevcut_hedef()["eylem"] == "eat"
    assert z.hedef_secildi("eat") is True and z.mevcut_hedef() is None
    d = z.durum()
    for k in ("keşif_skoru", "baglam", "trend", "hedef_sayisi", "hedef_toplam", "odul_ortalamasi"):
        assert k in d


# ------------------------------------------------------------------ otomatik kendi hedefler
def test_otonom_kendi_hedef_uretimi():
    z = _oz()
    z.son_baglam = "rahatlama"
    hid = z.otonom_kendi_hedef_uret(100, {"asm": {"hazır": True, "maks_seviye": 2}})
    assert hid is not None
    hedef = next(h for h in z.kalici_hedefler() if h["id"] == hid)
    assert hedef["kaynak"] == "kendi"
    assert hedef["baslik"] == oh.GUCLENME_BASLIGI
    assert z.otonom_kendi_hedef_uret(150, {"asm": {"hazır": True, "maks_seviye": 2}}) is None


def test_otonom_hedef_tehlikede_hayatta_kalma_odakli():
    z = _oz()
    z.son_baglam = "tehlike"
    hid = z.otonom_kendi_hedef_uret(100, {"asm": {"hazır": True, "maks_seviye": 4}})
    assert hid is not None
    hedef = next(h for h in z.kalici_hedefler() if h["id"] == hid)
    assert hedef["seviye"] == "ACIL"
    assert "Yaşama" in hedef["baslik"]


def test_oz_hedef_plani_kanıtla_ilerler_ve_tamamlanir():
    z = _oz()
    hid = z.otonom_kendi_hedef_uret(
        100, {"asm": {"hazır": True, "maks_seviye": 2}}
    )
    hedef = z.kalici.hedefler[hid]
    assert hedef["baslik"] == oh.GUCLENME_BASLIGI
    assert len(hedef["plan"]) == 2  # komut öğrenme + asm seviye, cevre yok

    try:
        z.hedef_degistir(
            hid, "durum", "tamamlandi", "erken bitirme denemesi", tik=101
        )
        assert False, "kanıtlanmamış hedef tamamlanmamalı"
    except PermissionError:
        pass

    olaylar = z.kalici.ilerlemeyi_guncelle(
        {"asm": {"maks_seviye": 2}}, tik=102
    )
    assert hedef["durum"] == "aktif"

    # ASM seviye 3'e çıkarsa ve komut_bilinen 15'e ulaştığında tamamlanır
    olaylar = z.kalici.ilerlemeyi_guncelle(
        {"asm": {"maks_seviye": 3}, "beden": {"komut_bilinen": 15, "seviye": 0.5}},
        tik=103,
    )
    assert any(o.get("durum") == "tamamlandi" for o in olaylar)
    assert hedef["durum"] == "tamamlandi"
    assert z.durum()["planlar"][0]["ilerleme"] == 100.0


def test_oz_hedef_plani_bozuk_metric_yolu_reddedilir():
    z = _oz()
    hid = z.hedef_ekle("Ölçülebilir hedef", "sınırları doğrulamak için gerekçe", 10)
    try:
        z.kalici.planla(
            hid,
            {"metric": "x..y", "operator": ">=", "target": 1},
            [{"id": "step_1", "baslik": "Bir adım", "metric": "x",
              "operator": ">=", "target": 1}],
            11,
        )
        assert False, "bozuk metric yolu kabul edilmemeli"
    except ValueError:
        pass
    assert not z.kalici.hedefler[hid]["plan"]


def test_tamamlanan_otonom_hedefden_sonra_yeni_hedef_uretilebilir():
    now = 1_800_000_000.0
    z = _oz()
    bilgi = {"asm": {
        "hazır": True,
        "maks_seviye": 3,
        "primtik": 10,
        "durum": {
            "toplam_gorev": 50,
            "bilgilendirici_ornek_sayisi": 4,
        },
    }}
    hid = z.otonom_kendi_hedef_uret(100, bilgi, now=now)
    hedef = z.kalici.hedefler[hid]
    assert hedef["baslik"] == oh.GUCLENME_BASLIGI
    assert len(hedef["plan"]) == 2  # komut öğrenme + asm seviye
    z.kalici.ilerlemeyi_guncelle({
        "asm": {
            "primtik": 15,
            "durum": {
                "toplam_gorev": 55,
                "bilgilendirici_ornek_sayisi": 4,
            },
        }
    }, tik=101)
    assert hedef["durum"] == "aktif"
    z.kalici.ilerlemeyi_guncelle({
        "asm": {
            "maks_seviye": 3,
            "primtik": 15,
            "durum": {
                "toplam_gorev": 55,
                "bilgilendirici_ornek_sayisi": 5,
            },
        },
        "beden": {"komut_bilinen": 15, "seviye": 0.5},
    }, tik=102)
    assert hedef["durum"] == "tamamlandi"

    yeni_hid = z.otonom_kendi_hedef_uret(
        200, bilgi, now=now + oh.OTONOM_HEDEF_ARALIGI_TIK * oh.ZAMAN_TIKI_SN
    )
    assert yeni_hid != hid
    assert z.kalici.hedefler[yeni_hid]["baslik"] == oh.GUCLENME_BASLIGI


def test_eski_asm_istatistigi_ile_hedef_plani_uyumlu_kalir():
    z = _oz()
    hid = z.otonom_kendi_hedef_uret(
        100, {"asm": {"hazır": True, "maks_seviye": 3, "primtik": 10}}
    )
    hedef = z.kalici.hedefler[hid]

    assert len(hedef["plan"]) == 2  # komut öğrenme + asm seviye (cevre yok)
    assert all(
        not adim["metric"].startswith("asm.durum.")
        for adim in hedef["plan"]
    )


def test_hayatta_kalma_hedefi_ardisik_rahatlama_kaniti_ister():
    z = _oz()
    z.drives.in_danger = True
    z.son_baglam = "tehlike"
    hid = z.otonom_kendi_hedef_uret(
        100, {"asm": {"hazır": True, "maks_seviye": 3}}
    )
    z.drives.in_danger = False

    for tik in range(101, 110):
        z.guncelle(0, tik, {"asm": {"hazır": True, "maks_seviye": 3}})
    assert z.kalici.hedefler[hid]["durum"] == "aktif"

    z.drives.in_danger = True
    z.guncelle(0, 110, {"asm": {"hazır": True, "maks_seviye": 3}})
    z.drives.in_danger = False
    for tik in range(111, 121):
        olaylar = z.guncelle(0, tik, {"asm": {"hazır": True, "maks_seviye": 3}})
    assert z.kalici.hedefler[hid]["durum"] == "tamamlandi"
    assert any(o.get("durum") == "tamamlandi" for o in olaylar)


def test_asm_basari_acigi_yeni_olculebilir_hedef_uretir():
    z = _oz()
    bilgi = {"asm": {
        "hazır": True,
        "maks_seviye": 3,
        "durum": {
            "bilgilendirici_ornek_sayisi": 10,
            "bilgilendirici_basari_orani": 0.4,
        },
    }}

    hid = z.otonom_kendi_hedef_uret(1, bilgi, now=1_800_000_000.0)

    hedef = z.kalici.hedefler[hid]
    assert hedef["baslik"] == oh.GUCLENME_BASLIGI
    # Güçlenme planı: komut öğrenme ve ASM seviye adımları içerir
    assert len(hedef["plan"]) == 2
    z.kalici.ilerlemeyi_guncelle({
        "asm": {"durum": {"bilgilendirici_basari_orani": 0.50}}
    }, tik=oh.zaman_tiki(1_800_000_030.0))
    assert hedef["ilerleme"]["tamamlanan_adim"] == 0  # beden metrik yok, asm step de 3'e ulaşmadı
    z.kalici.ilerlemeyi_guncelle({
        "asm": {"maks_seviye": 3}, "beden": {"komut_bilinen": 15, "seviye": 0.5}
    }, tik=oh.zaman_tiki(1_800_000_060.0))
    assert hedef["durum"] == "tamamlandi"


def test_asm_basari_acigi_yetersiz_kanitta_genel_beceri_hedefinde_kalir():
    z = _oz()
    bilgi = {"asm": {
        "hazır": True,
        "maks_seviye": 3,
        "durum": {
            "bilgilendirici_ornek_sayisi": 4,
            "bilgilendirici_basari_orani": 0.0,
        },
    }}

    hid = z.otonom_kendi_hedef_uret(1, bilgi, now=1_800_000_000.0)

    assert z.kalici.hedefler[hid]["baslik"] == oh.GUCLENME_BASLIGI


def test_guncelleme_kalici_zaman_kullanir_ve_yansima_yeni_hedefi_bayat_saymaz():
    z = _oz()
    now = 1_800_000_000.0
    z.guncelle(
        0,
        1,
        {"asm": {"hazır": True, "maks_seviye": 2}},
        now=now,
    )
    hedef = next(
        hedef for hedef in z.kalici.hedefler.values()
        if hedef["kaynak"] == "kendi"
    )

    assert hedef["olusturma_tik"] == oh.zaman_tiki(now)
    yansima = z.yansima(oh.zaman_tiki(now))
    assert not any(
        oneri["hedef"] == hedef["id"] and oneri["oneri"] == "kanit_yok"
        for oneri in yansima["oneriler"]
    )


def test_otonom_hedef_uretme_araligi_yeniden_baslatmada_korunur():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "oz_hedef.json"
        now = 1_800_000_000.0
        info = {"asm": {"hazır": True, "maks_seviye": 2}}
        first = _oz(path)
        first_id = first.otonom_kendi_hedef_uret(1, info, now=now)
        assert first_id is not None and first.kaydet()

        restarted = _oz(path)
        assert restarted.otonom_kendi_hedef_uret(
            1, info, now=now + 50 * oh.ZAMAN_TIKI_SN
        ) is None
        next_id = restarted.otonom_kendi_hedef_uret(
            1, info, now=now + oh.OTONOM_HEDEF_ARALIGI_TIK * oh.ZAMAN_TIKI_SN
        )
        assert next_id == first_id


def test_gecici_hedef_kuyrugu_sinirli_ve_oncelikli():
    z = _oz()
    for i in range(oh.MAX_GECICI_HEDEF):
        assert z.gecici_hedef_ekle(
            oh.HedefSeviyesi.UZUN,
            {"tip": "uzun", "aciklama": "hedef %d" % i},
        )
    assert not z.gecici_hedef_ekle(
        oh.HedefSeviyesi.UZUN, {"tip": "uzun", "aciklama": "başka hedef"}
    )
    assert z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ACIL, {"tip": "acil", "aciklama": "acil hedef"}
    )
    assert z.durum()["hedef_toplam"] == oh.MAX_GECICI_HEDEF
    assert not z.gecici_hedef_ekle(
        oh.HedefSeviyesi.ACIL, {"tip": "acil", "aciklama": "acil hedef"}
    )
    assert z.mevcut_hedef()["tip"] == "acil"


# ------------------------------------------------------------------ bayat bayrak
class _Ust:
    def __init__(self, komutlar):
        self.komutlar = list(komutlar)
        self.beslenen = []

    def sec(self, sinyal, epsilon=0.0):
        k = self.komutlar.pop(0)
        return k, ub.KOMUT_INDEKSI[k], 1.0, "model"

    def komut_uygulanabilir_mi(self, idx, guven, kaynak):
        return True

    def komut_ayarla(self, komut, idx, sure=3):
        pass


class _Ag:
    def __init__(self):
        self.cagri = 0

    def scan_next_step(self, now):
        self.cagri += 1
        return {"ok": True, "step": 1, "probe": "nmap_tcp_ports",
                "hosts": 3, "ports": 0, "probe_reward": 1.0}


class _Jour:
    def __init__(self):
        self.kayit = []

    def log(self, kind, **kw):
        self.kayit.append((kind, kw))


def test_bayat_ag_tara_bayragi_sifirlanir():
    ust = _Ust([ub.KOMUT_AG_TARA, ub.KOMUT_YOK, ub.KOMUT_YOK, ub.KOMUT_AG_TARA])
    ag = _Ag()
    de = DecisionEngine(ust, None, None, None, None, {}, _Jour(), None, ag)
    de.sec_override([0.0], 0.0)
    assert de.ag_tara_calisti and de.ag_tara_sonuc is not None
    de.sec_override([0.0], 0.0)          # başka komut: eski sonuç GEÇERSİZ olmalı
    assert not de.ag_tara_calisti and de.ag_tara_sonuc is None
    de.sec_override([0.0], 0.0)
    assert not de.ag_tara_calisti
    de.sec_override([0.0], 0.0)          # yeniden tarama
    assert de.ag_tara_calisti and ag.cagri == 2


def test_benlik_recall_asm_hedefi():
    z = _oz()
    hid = z.otonom_kendi_hedef_uret(100, {"asm": {"hazır": True, "maks_seviye": 2}})
    assert hid is not None
    h = next(g for g in z.kalici_hedefler() if g["id"] == hid)
    assert h["baslik"] == oh.GUCLENME_BASLIGI
    assert z.otonom_kendi_hedef_uret(150, {"asm": {"hazır": True, "maks_seviye": 2}}) is None


# ---------------------------------------------------------------- yeni hedef türleri

def test_otonom_hedef_enerji_koruma_odakli():
    """Düşük enerji / yüksek açlık → ENERJI_KORUMA_BASLIGI."""
    z = _oz()
    z.drives.energy = 30.0
    z.drives.hunger = 80.0
    z.son_baglam = "rahatlama"
    hid = z.otonom_kendi_hedef_uret(100, {"asm": {"hazır": True, "maks_seviye": 2}})
    assert hid is not None
    hedef = next(h for h in z.kalici_hedefler() if h["id"] == hid)
    assert hedef["baslik"] == oh.ENERJI_KORUMA_BASLIGI
    assert hedef["seviye"] == "KISA"


def test_otonom_hedef_odelim_iyilestirme():
    """Negatif ödül trendi → ODELIM_IYILESTIRME_BASLIGI."""
    z = _oz()
    z.son_baglam = "rahatlama"
    z.drives.energy = 70.0
    z.drives.hunger = 20.0
    z.odul_gecmisi.clear()
    z.odul_gecmisi.extend([-0.5, -0.5, -0.5])
    bilgi = {
        "asm": {"hazır": True, "maks_seviye": 3},
        "beden": {"komut_kapsam": 0.8, "seviye": 0.5},
        "cevre": {"derin_tarama_orani": 0.9},
    }
    hid = z.otonom_kendi_hedef_uret(100, bilgi)
    assert hid is not None
    hedef = next(h for h in z.kalici_hedefler() if h["id"] == hid)
    assert hedef["baslik"] == oh.ODELIM_IYILESTIRME_BASLIGI
    assert hedef["seviye"] == "ORTA"


def test_otonom_hedef_kecef_merak():
    """Yüksek keşif skoru + rahatlama → KESEF_MERAK_BASLIGI."""
    z = _oz()
    z.son_baglam = "rahatlama"
    z.drives.energy = 70.0
    z.drives.hunger = 20.0
    z.odul_gecmisi.clear()
    z.odul_gecmisi.extend([0.1, 0.1, 0.1])
    z.keşif_skoru = 0.8
    bilgi = {
        "asm": {"hazır": True, "maks_seviye": 3},
        "beden": {"komut_kapsam": 0.8, "komut_bilinen": 3},
        "cevre": {"derin_tarama_orani": 0.9},
    }
    hid = z.otonom_kendi_hedef_uret(100, bilgi)
    assert hid is not None
    hedef = next(h for h in z.kalici_hedefler() if h["id"] == hid)
    assert hedef["baslik"] == oh.KESEF_MERAK_BASLIGI
    assert hedef["seviye"] == "ORTA"


def test_otonom_hedef_sosyal_iletisim():
    """Rahatlama + yeterli yetkinlik → SOSYAL_ILETISIM_BASLIGI."""
    z = _oz()
    z.son_baglam = "rahatlama"
    z.drives.energy = 70.0
    z.drives.hunger = 20.0
    z.odul_gecmisi.clear()
    z.odul_gecmisi.extend([0.1, 0.1, 0.1])
    z.keşif_skoru = 0.3
    bilgi = {
        "asm": {"hazır": True, "maks_seviye": 3},
        "beden": {"komut_kapsam": 0.8, "seviye": 0.8},
        "cevre": {"derin_tarama_orani": 0.9},
    }
    hid = z.otonom_kendi_hedef_uret(100, bilgi)
    assert hid is not None
    hedef = next(h for h in z.kalici_hedefler() if h["id"] == hid)
    assert hedef["baslik"] == oh.SOSYAL_ILETISIM_BASLIGI
    assert hedef["seviye"] == "ORTA"


def test_enerji_koruma_plani_kanıtla_ilerler_ve_tamamlanir():
    """ENERJI_KORUMA_BASLIGI planı 5 stabil ölçümle tamamlanır."""
    z = _oz()
    z.drives.energy = 30.0
    z.drives.hunger = 80.0
    z.son_baglam = "rahatlama"
    hid = z.otonom_kendi_hedef_uret(100, {"asm": {"hazır": True, "maks_seviye": 2}})
    hedef = z.kalici.hedefler[hid]
    assert hedef["baslik"] == oh.ENERJI_KORUMA_BASLIGI
    assert len(hedef["plan"]) == 1
    assert hedef["plan"][0]["komut"] == "guvenli_mod"
    assert hedef["plan"][0]["target"] == 5

    # 5 stabil ölçüm
    olaylar = z.kalici.ilerlemeyi_guncelle(
        {"beden": {"stabil_gozlem": 5}}, tik=101
    )
    assert hedef["durum"] == "tamamlandi"
    assert any(o.get("durum") == "tamamlandi" for o in olaylar)


def test_odelim_iyilestirme_plani_kanıtla_ilerler():
    """ODELIM_IYILESTIRME_BASLIGI planı beden seviyesi artışıyla tamamlanır."""
    z = _oz()
    z.son_baglam = "rahatlama"
    z.drives.energy = 70.0
    z.drives.hunger = 20.0
    z.odul_gecmisi.clear()
    z.odul_gecmisi.extend([-0.5, -0.5, -0.5])
    bilgi = {
        "asm": {"hazır": True, "maks_seviye": 3},
        "beden": {"komut_kapsam": 0.8, "seviye": 0.5},
        "cevre": {"derin_tarama_orani": 0.9},
    }
    hid = z.otonom_kendi_hedef_uret(100, bilgi)
    hedef = z.kalici.hedefler[hid]
    assert hedef["baslik"] == oh.ODELIM_IYILESTIRME_BASLIGI
    assert len(hedef["plan"]) == 1

    hedef_seviye = hedef["plan"][0]["target"]
    olaylar = z.kalici.ilerlemeyi_guncelle(
        {"beden": {"seviye": hedef_seviye}}, tik=101
    )
    assert hedef["durum"] == "tamamlandi"


def test_kecef_merak_plani_kanıtla_ilerler():
    """KESEF_MERAK_BASLIGI planı komut sayısı artışıyla tamamlanır."""
    z = _oz()
    z.son_baglam = "rahatlama"
    z.drives.energy = 70.0
    z.drives.hunger = 20.0
    z.odul_gecmisi.clear()
    z.odul_gecmisi.extend([0.1, 0.1, 0.1])
    z.keşif_skoru = 0.8
    bilgi = {
        "asm": {"hazır": True, "maks_seviye": 3},
        "beden": {"komut_kapsam": 0.8, "komut_bilinen": 3},
        "cevre": {"derin_tarama_orani": 0.9},
    }
    hid = z.otonom_kendi_hedef_uret(100, bilgi)
    hedef = z.kalici.hedefler[hid]
    assert hedef["baslik"] == oh.KESEF_MERAK_BASLIGI
    assert len(hedef["plan"]) == 1
    assert hedef["plan"][0]["target"] == 8  # 3 + 5

    olaylar = z.kalici.ilerlemeyi_guncelle(
        {"beden": {"komut_bilinen": 8}}, tik=101
    )
    assert hedef["durum"] == "tamamlandi"


def test_sosyal_iletisim_plani_kanıtla_ilerler():
    """SOSYAL_ILETISIM_BASLIGI planı derin tarama oranıyla tamamlanır."""
    z = _oz()
    z.son_baglam = "rahatlama"
    z.drives.energy = 70.0
    z.drives.hunger = 20.0
    z.odul_gecmisi.clear()
    z.odul_gecmisi.extend([0.1, 0.1, 0.1])
    z.keşif_skoru = 0.3
    bilgi = {
        "asm": {"hazır": True, "maks_seviye": 3},
        "beden": {"komut_kapsam": 0.8, "seviye": 0.8},
        "cevre": {"derin_tarama_orani": 0.6},
    }
    hid = z.otonom_kendi_hedef_uret(100, bilgi)
    hedef = z.kalici.hedefler[hid]
    assert hedef["baslik"] == oh.SOSYAL_ILETISIM_BASLIGI
    assert len(hedef["plan"]) == 1
    assert hedef["plan"][0]["komut"] == "ag_tara"
    assert hedef["plan"][0]["target"] == 0.40

    olaylar = z.kalici.ilerlemeyi_guncelle(
        {"cevre": {"derin_tarama_orani": 0.6}}, tik=101
    )
    assert hedef["durum"] == "tamamlandi"


if __name__ == "__main__":
    for ad, fn in sorted(globals().items()):
        if ad.startswith("test_") and callable(fn):
            fn()
    print("öz-hedef kalıcı depo + bayat bayrak testleri: ALL PASSED")
