"""uyku - konsolidasyon (evrim) organi.

Yasarken biriken deneyim periyodik olarak modellere geri akar:
  * guvenlik : zeka/guvenlik_veri.jsonl (yasarken verilen sok kararlari)
  * paket    : dpkg durumu (ogretmen disaridan; canli ogrenme korunur)
  * dizin    : world/katalog/katalog.db (kendi tarama sonuclari)
  * uzuv     : uzuv_veri.jsonl (Faz 2 surec verisi, ESIKLI artis)
               + uzuv.jsonl (insan etiket defteri, aninda oncelik)
  * hatira   : journal learn kaydi (stim, action, R) -> beyin replay
               (Asama 4: surec ici deneyim tekrari, ESIKLI BAYT artisi)
  * konsolide: beyin agirlik budamasi (Asama 5: esik alti zayif
               baglantilar surec ici silinir, icguduler korunur)

Uyku karari objektiftir - kural degil, olcum:
  * guvenlik : veri satir sayisi son egitimden beri ARTTIYSA
  * paket    : /var/lib/dpkg/status degistiyse ya da model bayattiysa
  * dizin    : katalog.db son egitimden beri buyuduyse
  * uzuv     : veri UZUV_ESIK kadar buyuduyse / arsiv dondu ise /
               insan defteri degistiyse (damga)
  * hatira   : jurnal HATIRA_ESIK BAYT buyuduyse / dondu ise / bayattiysa
  * konsolide: damgasiz/verisiz -> yalnizca bayattiysa (periyodik, 6 saat)

Tek uyku = tek egitim (en acil olan). Egitim senkron calisir: organizma
bu sirada "nefesini tutar" (tikler durur) ve uyandiginda daha bilgili
olur. Evrim dongusu: YASA -> deneyim biriktir -> UYU -> model tazelenir.

Basarisiz egitim "yapildi" SAYILMAZ: son basarili zaman/veri/damga
korunur, hata kaydedilir ve ustel geri cekilme uygulanir (10dk, 20dk, ...
en fazla 6 saat). Boylece cokmus bir hat organizmayi surekli dondurmaz.

  python3 uyku.py           # gerekiyorsa tek uyku yap
  python3 uyku.py --zorla   # bayatlik/geri cekilmeyi atla, simdi uyut

Kaynak ASCII-only tutulur (dosya yazan araclar Unicode'u bozabiliyor).
"""

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any, Optional

import zeka

ROOT = Path(__file__).resolve().parent

# egitim hatlari: ad -> (komut, dayanik_saniye)
HATLAR = {
    "guvenlik": (["python3", "egit_guvenlik.py", "--ornek", "40000",
                  "--deneyim"], 120),
    "dizin": (["python3", "egit_dizin.py"], 300),
    "dizin_kaynak": (["python3", "egit_dizin.py", "--kaynak"], 300),
    "paket": (["python3", "egit_paket.py"], 300),
    "uzuv": (["python3", "egit_uzuv.py"], 600),
    # hatira (Asama 4): subprocess DEGIL surec-ici replay - komut yok;
    # uyu() beyni alip brain.hatira() ile learn kayitlarini oynar
    "hatira": (None, 0),
    # konsolide (Asama 5): surec-ici BUDAMA - komut yok; uyu() beyni
    # alip brain.konsolide() ile esik altindaki zayif baglantilari siler
    # (icguduler korunur). Damgasiz/verisiz: yalnizca bayatlikla tetiklenir.
    "konsolide": (None, 0),
    # ---------- Yeni: USB ve Ag beyni konsolidasyonu (Uyku) ----------
    # Uyku siradasi journal'den yeni USB cihaz ve ag trafigi kayitlarini
    # okuyarak zeka/usb.json ve zeka/ag_beyin.json'ye konsolide eder.
    "usb": (None, 0),
    "ag": (None, 0),
    # ---------- Yeni: Assembly (uzuv) beyni konsolidasyonu (Uyku) ----------
    # Uyku siradasi assembly ogrenme durumunu (zeka/asm_ogren.json) kaydeder,
    # guclenmis programlari onaylar ve zayif adaylari temizler.
    "asm_ogren": (None, 0),
    # ---------- Yeni: Ana nöral beyin rüya modu (Deneyim Tekrarı) ----------
    # Journal'deki learn/act kayıtlarını nn_ana'dan tekrar geçirir.
    # Organizma geçmiş deneyimlerinden öğrenerek daha akıllı kararlar alır.
    "rüya": (None, 0),
}

# Eski (Turkce karakterli) anahtar adlari -> yeni ASCII ad. Kaynak ASCII
# kalsin diye kacis dizisi kullanilir. uyku.json ve body.json bunlarla
# yazilmis olabilir; yuklenirken otomatik tasinir.
ESKI_AD = {"hat\u0131ra": "hatira"}

# uzuv verisi her 3 dakikada bir buyur -> egitim ESIKLI (her kontrolde
# donguye girmesin): sayi son egitimden beri UZUV_ESIK kadar arttiysa
# ya da arsiv donusu (yariya inme) varsa uyut.
UZUV_ESIK = 1000

# hatira (Asama 4): jurnal bu kadar BAYT buyudugunde uyanik ruya -
# learn satirlari (R ile) beyne yeniden oynanir (deneyim tekrari)
HATIRA_ESIK = 2000000

# basarisiz egitim sonrasi geri cekilme (saniye): ilk 10dk, sonra x2,
# tavan 6 saat. Basarili egitim sayaci sifirlar.
HATA_BEKLEME = 600
HATA_TAVAN = 6 * 3600


def _ad_duzelt(ad):
    return ESKI_AD.get(ad, ad)


def _rapor_satiri(cikti):
    """egit_* stdout'undan tek dogruluk satiri (Z2 - olcum kor noktasi):
    uyku egitiminin METRIGI journal'a girer; kod/sure degil, dogruluk
    tarihsel olur (dogru X/Y | top-1/top-3 | MAE). Bulunamazsa None.
    Mock/test stdout'u (str disi) guvenle ele alinir."""
    try:
        if not isinstance(cikti, str):
            return None
        anahtar = ("doğruluk", "dogruluk", "top-1", "top-3", "MAE",
                   "başarı", "basari")
        for satir in reversed(cikti.splitlines()):
            s = satir.strip()
            if "%" in s and any(a in s for a in anahtar):
                return s[:160]
    except Exception:
        pass
    return None


class Uyku:
    def __init__(self, cfg):
        u = cfg.get("uyku", {})
        self.periyot = int(u.get("periyot", 200))         # baz periyot (tik)
        self.periyot_min = int(u.get("periyot_min",
                                  max(10, self.periyot // 2)))
        self.periyot_max = int(u.get("periyot_max",
                                     self.periyot * 3))
        self.min_enerji = float(u.get("min_enerji", 50))  # tok & dinc
        self.max_ac = float(u.get("max_ac", 50))
        ham = u.get("tazele_saat", {"guvenlik": 1, "paket": 4,
                                    "dizin": 2,
                                    "dizin_kaynak": 2,
                                    "uzuv": 4,
                                    "hatira": 6,
                                    "konsolide": 6,
                                    "rüya": 8})
        self.tazele = {_ad_duzelt(k): float(v) for k, v in ham.items()}
        self._meta = None    # MetaOgrenme referansı (set_meta ile kurulur)
        self.son = {}    # ad -> {"t","veri","damga"} (+ hata_t/hata_say/...)
        self.load()
        # Journal okuma offset'i: her okumada son bayt konumu hatirlenir,
        # sonraki okumada sadece yeni baytlar islenir (performans).
        # USB ve AG icin ayrı offset tutulur (farkli kayit tipleri).
        self._journal_offset_usb: int = 0
        self._journal_offset_ag: int = 0

    def set_meta(self, meta):
        """MetaOgrenme nesnesini kaydet: uyku sırasında lr/epsilon override."""
        self._meta = meta

    def periyot_icin(self, drives=None):
        """Ic denge (homeostaz) ve deneyim aciligina duyarl dinamik uyku
        periyodu (tik cinsinden).

        Homeostaz dusukse organizm zayif/acik -> deneyim acil, konsolidasyon
        la onemli -> periyot kisalir (daha sik uyku). Homeostaz yüksekse
        organizm iyi -> periyot uzunalar (daha az uyku, daha fazla canli
        calisma). Sinirlar [periyot_min, periyot_max].
        """
        h = 0.5
        if drives is not None:
            hp = getattr(drives, "homeostaz_puani", None)
            try:
                h = float(hp()) if callable(hp) else float(
                    getattr(drives, "homeostaz", 0.5))
            except Exception:
                h = 0.5
            h = max(0.0, min(1.0, h))
        # h = 0 (kritik) -> periyot_min (cok sik uyku); h = 1 (mukemmel)
        # -> periyot_max (az uyku, daha fazla canli calisma)
        p = int(self.periyot_min + (self.periyot_max - self.periyot_min) * h)
        return max(self.periyot_min, min(self.periyot_max, p))

    # ---- bayatlik olcutleri (ucuz stat; ogrenci durmaz) ----
    def _damga(self, ad):
        """Kaynak degisiklik damgasi: veri kaynagi ne zaman oynadi."""
        if ad == "paket":
            y = Path("/var/lib/dpkg/status")
        elif ad == "guvenlik":
            y = zeka.yol("guvenlik_veri.jsonl")
        elif ad == "uzuv":
            # dikkat: uzuv_veri.jsonl her 3 dakikada bir oynar -> damga
            # OLARAK yalnizca insan etiket defteri sayilir (aninda egitim)
            y = ROOT / "uzuv.jsonl"
        elif ad == "hatira":
            # damgasiz: olcut jurnal bayt buyumesi (veri_artti)
            return 0.0
        elif ad == "konsolide":
            # damgasiz: olcum beyin agirlik tablosu (brain.json) degil,
            # agirligin kendisi -> yalnizca periyodik bayatlikla tetiklenir
            return 0.0
        elif ad in ("usb", "ag", "asm_ogren", "rüya"):
            # journal degisikligi icin dosya damgasi
            return self._journal_damga()
        else:  # dizin / dizin_kaynak
            y = ROOT / "world" / "katalog" / "katalog.db"
        try:
            return float(y.stat().st_mtime)
        except OSError:
            return 0.0

    def _journal_damga(self):
        """journal.jsonl degisiklik damgasi (bayt boyu)."""
        try:
            return float((ROOT / "journal.jsonl").stat().st_size)
        except OSError:
            return 0.0

    def _model_mtime(self, ad):
        """Model dosyasının gerçek mtime'ını döndür."""
        yollar = {
            "guvenlik": zeka.yol("guvenlik.json"),
            "dizin": zeka.yol("dizin_boyut.json"),
            "dizin_kaynak": zeka.yol("dizin_kaynak.json"),
            "paket": zeka.yol("paket.json"),
            "uzuv": zeka.yol("uzuv.json"),
            "hatira": zeka.yol("brain.json"),
            "konsolide": zeka.yol("brain.json"),
            "usb": zeka.yol("usb.json"),
            "ag": zeka.yol("ag_beyin.json"),
            "asm_ogren": ROOT / "uzuv" / "asm_ogren.json",
            "rüya": zeka.yol("nn_ana.json"),
        }
        yol = yollar.get(ad)
        if yol is None:
            return None
        try:
            return float(yol.stat().st_mtime)
        except OSError:
            return None

    def _model_tazeligini_normalize_et(self):
        """Uyku kayıtlarının t alanını gerçek model mtime'ı yap."""
        degisti = False
        for ad, kayit in self.son.items():
            if not isinstance(kayit, dict):
                continue
            mtime = self._model_mtime(ad)
            if mtime is None:
                continue
            eski = float(kayit.get("t", 0) or 0)
            if abs(eski - mtime) > 1e-6:
                kayit["t"] = mtime
                degisti = True
        return degisti

    @staticmethod
    def _veri_sayisi(ad):
        """Deneyim birikimi (artis = ogrenme).

        guvenlik/uzuv: satir sayisi. hatira: jurnal BAYT boyu (stat,
        ucuz; 20MB'lik dosyayi her kontrolde satir satir saymaz).
        usb/ag: journal satir sayisi (usb_yeni_cihaz / ag_yeni_trafigi).
        """
        if ad == "hatira":
            try:
                return (ROOT / "journal.jsonl").stat().st_size
            except OSError:
                return 0
        if ad == "guvenlik":
            y = zeka.yol("guvenlik_veri.jsonl")
        elif ad == "uzuv":
            y = ROOT / "uzuv_veri.jsonl"
        elif ad in ("usb", "ag", "asm_ogren", "rüya"):
            # journal'da bu tur kac satir var -> deneyim birikimi
            try:
                with open(ROOT / "journal.jsonl", encoding="utf-8") as f:
                    return sum(1 for s in f if s.strip())
            except OSError:
                return 0
        else:
            return 0
        try:
            with open(y, encoding="utf-8") as f:
                return sum(1 for s in f if s.strip())
        except OSError:
            return 0

    def karar(self, now=None, zorla=False):
        """Siradaki uyku - en acil olan. None = su an gerekmez."""
        now = now or time.time()
        aday = []
        for ad in HATLAR:
            kayit = self.son.get(ad, {})
            # basarisiz egitim sonrasi geri cekilme (zorla atlar)
            if not zorla and kayit.get("hata_t") is not None:
                bekle = float(kayit.get("hata_bekle", HATA_BEKLEME))
                if now - float(kayit["hata_t"]) < bekle:
                    continue
            damga = self._damga(ad)
            veri = self._veri_sayisi(ad)
            t = float(kayit.get("t", 0))
            onceki = int(kayit.get("veri", -1))
            if ad == "uzuv":
                # veri dosyasi her 3 dakikada bir oynar -> gunluk artis
                # tetiklemez; ESIKLI: sayi UZUV_ESIK kadar buyudugunde
                # ya da arsiv donusu (yariya inme) tek seferlik egitim.
                # Insan defteri damgasi her zaman aninda tetikler.
                veri_artti = (onceki < 0 or veri > onceki + UZUV_ESIK
                              or (onceki > 0 and veri < onceki // 2))
            elif ad == "hatira":
                # jurnal BUYUMESI (bayt): deneyim yeterince biriktiyse
                # ya da jurnal arsivlenip dondu ise (geriye taze learn
                # satiri kalmadiysa) uyanik ruya
                veri_artti = (onceki < 0 or veri > onceki + HATIRA_ESIK
                              or (onceki > 0 and veri < onceki // 2))
            else:
                veri_artti = (ad == "guvenlik" and veri > onceki)
            kaynak_degisti = damga > float(kayit.get("damga", 0)) + 1
            bayatti = (now - t) > self.tazele.get(ad, 4) * 3600
            if zorla or veri_artti or kaynak_degisti or bayatti:
                # oncelik: deneyim artisi (0) bayatliktan (1) degerlidir;
                # ayni grupta EN ESKI egitilen (hic egitilmemis t=0 dahil)
                # once gelir: -(yas) kucuk = yas buyuk
                oncelik = (0 if veri_artti else 1, -(now - t))
                aday.append((oncelik, ad, damga, veri))
        if not aday:
            return None
        aday.sort(key=lambda x: x[0])
        _p, ad, damga, veri = aday[0]
        return {"ad": ad, "damga": damga, "veri": veri}

    def uyu(self, karar, beyn=None, usb_beyn=None, ag_beyin=None,
            nn_usb=None, nn_ag=None, nn_ana=None, asm_ogren=None):
        """Tek uykuda tek egitim (senkron; tikler durur - nefes tutma).

        hatira ve konsolide hatlari surec-icidir: beyin bellekte yasar;
        hatira journal learn kayitlarini (stim, action, R) guncel
        agirliklarla yeniden oynar (Asama 4 - deneyim tekrari), konsolide
        ise esik altindaki zayif baglantilari budar (Asama 5). Diger
        hatlar subprocess'tir.

        Donus: {"ad","kod","sure"[, "ornek"]}. kod==0 basari; -1 hata/
        zaman asimi; -2 atlandi (hatira/konsolide icin beyin verilmedi).
        Basari disinda son basarili durum KORUNUR ve geri cekilme baslar.
        """
        ad = karar["ad"]
        komut, azami = HATLAR[ad]
        # Meta-öğrenmeye uyku başlıyor
        if self._meta is not None:
            self._meta.uyku_basla()
        t0 = time.time()
        ornek = None
        if komut is None:
            if (
                (ad == "rüya" and nn_ana is None)
                or (
                    ad not in ("usb", "ag", "asm_ogren", "rüya")
                    and beyn is None
                )
            ):
                kod = -2        # surec-ici hat icin beyin yok: yapilmadi
            else:
                try:
                    if ad == "konsolide":
                        assert beyn is not None
                        ornek = beyn.konsolide()  # esik tabanli budama; canli konsolidasyon main.py'de koru_ust=300 ile
                        # Faz 6: uyku-temelli soyutlama - benzer stimul kovalari
                        # gruplanip genel kural cikarilir
                        try:
                            assert beyn is not None
                            soyut_sayi = beyn.grupla_ve_ozet(
                                grup_esik=3, odul_esik=0.5,
                                kritik_odul=3.0, lr_carpan=0.4
                            )
                            if soyut_sayi:
                                self.jour_soyutlasma = soyut_sayi
                        except Exception:
                            pass
                    elif ad == "hatira":
                        assert beyn is not None
                        ornek = beyn.hatira(ROOT / "journal.jsonl")
                    elif ad == "usb":
                        # USB beyni konsolidasyonu: journal'dan yeni cihazlari
                        # okuyup zeka/usb'ye yaz
                        ornek = self._usb_konsolide(usb_beyn)
                        # ---------- Nöral rüya: USB deneyimlerini nn'den tekrar geçir ----------
                        if nn_usb is not None:
                            ornek += self._nn_usb_rüya(nn_usb)
                    elif ad == "ag":
                        # Ag beyni konsolidasyonu: journal'dan yeni trafigi
                        # okuyup komut/port prosedurlerini uyku sirasinda egit
                        ornek = self._ag_konsolide(ag_beyin)
                        # ---------- Nöral rüya: Ag trafik deneyimlerini nn'den tekrar geçir ----------
                        if nn_ag is not None:
                            ornek += self._nn_ag_rüya(nn_ag)
                    elif ad == "asm_ogren":
                        # Assembly (uzuv) beyni konsolidasyonu: LearningState'i
                        # diske yaz ve ogrenme istatistiklerini kaydet.
                        ornek = self._asm_ogren_konsolide(asm_ogren)
                    elif ad == "rüya":
                        # ---------- Nöral rüya: Ana beyin deneyim tekrarı ----------
                        # Journal'deki learn/act kayıtlarını nn_ana'dan tekrar geçirir.
                        # Organizma geçmiş deneyimlerinden öğrenir, daha akıllı olur.
                        if nn_ana is not None:
                            ornek = self._nn_ana_rüya(nn_ana)
                    else:
                        assert beyn is not None
                        ornek = beyn.hatira(ROOT / "journal.jsonl")
                    kod = 0
                except Exception:
                    kod = -1
        else:
            try:
                p = subprocess.run(komut, cwd=str(ROOT),
                                   capture_output=True,
                                   text=True, timeout=azami)
                kod = p.returncode
                if kod == 0:
                    # Z2: egitim METRIGI journal'a (kod/sure + dogruluk
                    # satiri) — stdout kaybolmaz, tarihsel olur
                    _r = _rapor_satiri(getattr(p, "stdout", ""))
                    if _r:
                        self._rapor = _r
            except (OSError, subprocess.TimeoutExpired):
                kod = -1
        sure = round(time.time() - t0, 1)
        if kod == 0:
            # egitim bitiminde damgayi YENIDEN oku: egitim sirasinda da
            # kaynak oynamis olabilir (tazelik siniri sonraki uyku icin)
            self.son[ad] = {"t": time.time(),
                            "veri": max(karar["veri"],
                                        self._veri_sayisi(ad)),
                            "damga": self._damga(ad)}
        else:
            kayit = dict(self.son.get(ad, {}))
            say = int(kayit.get("hata_say", 0)) + 1
            kayit["hata_say"] = say
            kayit["hata_t"] = time.time()
            kayit["hata_kod"] = kod
            kayit["hata_bekle"] = min(HATA_BEKLEME * 2 ** (say - 1),
                                      HATA_TAVAN)
            self.son[ad] = kayit
        self.save()
        # Meta-öğrenmeye uyku bitti
        if self._meta is not None:
            self._meta.uyku_bitir()
        sonuc = {"ad": ad, "kod": kod, "sure": sure}
        if ornek is not None:
            sonuc["ornek"] = ornek
        soyut = getattr(self, "jour_soyutlasma", None)
        if soyut:
            sonuc["soyutlasma"] = soyut
        # Z2: egitim dogrulugu da journal'a (tarihsel metrik kanali)
        rapor = getattr(self, "_rapor", None)
        if rapor:
            sonuc["rapor"] = rapor
            self._rapor = None
        return sonuc

    # ---------- Yeni: USB ve Ag beyni konsolidasyon yardimcilari ----------
    def _usb_konsolide(self, usb_beyn):
        """Journal'deki usb_yeni_cihaz kayitlarini okuyup usb_beyn'e kaydeder.

        Gununden gunune artik kayitli cihazlari atlar, sadece yeni gelenleri
        isler. Uyku sirasinda calistigi icin beyn zaten bellekte yasar.

        Offset ile sadece journal'in son okumadan itibaren yeni baytlar
        islenir (performans: 20 MB'ye yakin dosyada her uyku seferinde
        bastan okunmamis olur).
        """
        if usb_beyn is None:
            return 0
        kayitli = 0
        try:
            yol = ROOT / "journal.jsonl"
            boyut = yol.stat().st_size
            if boyut <= self._journal_offset_usb:
                return 0
            with open(yol, encoding="utf-8") as f:
                f.seek(self._journal_offset_usb)
                for satir in f:
                    if not satir.strip():
                        continue
                    try:
                        kayit = json.loads(satir)
                    except ValueError:
                        continue
                    if kayit.get("kind") != "usb_yeni_cihaz":
                        continue
                    # Ayni adres zaten kayitliysa atla
                    adres = kayit.get("adres", "")
                    if adres in usb_beyn.cihazlar:
                        continue
                    cihaz_bilgi = {
                        "adres": adres,
                        "vendor": kayit.get("vendor", "?"),
                        "product": kayit.get("product", "?"),
                        "manufacturer": kayit.get("manufacturer", ""),
                        "product_name": kayit.get("product_name", ""),
                        "interfaces": kayit.get("interfaces", "?"),
                    }
                    sonuc = usb_beyn.learn(cihaz_bilgi)
                    if sonuc["yeni_mi"]:
                        kayitli += 1
            self._journal_offset_usb = boyut
        except OSError:
            pass
        return kayitli

    def _ag_konsolide(self, ag_beyin):
        """Journal'deki ag_yeni_trafigi kayitlarini okuyup ag_beyin'e kaydeder.

        Gununden gunune artik kayitli trafikleri atlar, sadece yeni gelenleri
        isler. Uyku sirasinda calistigi icin beyn zaten bellekte yasar.

        Offset ile sadece journal'in son okumadan itibaren yeni baytlar
        islenir (performans: 20 MB'ye yakin dosyada her uyku seferinde
        bastan okunmamis olur).
        """
        if ag_beyin is None:
            return 0
        kayitli = 0
        try:
            yol = ROOT / "journal.jsonl"
            boyut = yol.stat().st_size
            if boyut <= self._journal_offset_ag:
                return 0
            with open(yol, encoding="utf-8") as f:
                f.seek(self._journal_offset_ag)
                for satir in f:
                    if not satir.strip():
                        continue
                    try:
                        kayit = json.loads(satir)
                    except ValueError:
                        continue
                    if kayit.get("kind") == "kullan":
                        target = kayit.get("hedef")
                        command = kayit.get("komut")
                        success = kayit.get("dogru")
                        verified = kayit.get("dogrulanmis")
                        reward = kayit.get("odul")
                        if (
                            target in ("AG_TARA", "BENI_TARA")
                            and isinstance(command, str)
                            and type(success) is bool
                            and verified is True
                            and kayit.get("calisti") is True
                            and isinstance(reward, (int, float))
                            and not isinstance(reward, bool)
                        ):
                            ag_beyin.learn_command_outcome(
                                target=target,
                                command=command,
                                success=success,
                                verified=True,
                                reward=float(reward),
                                observed_at=kayit.get("t", time.time()),
                                event_id=ag_beyin.command_event_id(kayit),
                            )
                        continue
                    if kayit.get("kind") != "ag_yeni_trafigi":
                        continue
                    key = kayit.get("key", "")
                    if key in ag_beyin.data.get("devices", {}):
                        continue
                    conn_info = {
                        "local_port": kayit.get("local_port", "?"),
                        "remote_port": kayit.get("remote_port", "?"),
                        "protocol": kayit.get("protocol", "tcp"),
                    }
                    sonuc = ag_beyin.learn_traffic(conn_info)
                    if sonuc["yeni_mi"]:
                        kayitli += 1
            self._journal_offset_ag = boyut
        except OSError:
            pass
        egitim = ag_beyin.sleep_train_procedures()
        return kayitli + int(egitim["examples_seen"])

    def _asm_ogren_konsolide(self, asm_ogren: Any = None) -> int:
        """Assembly (uzuv) beyni konsolidasyonu.

        zeka/asm_ogren.json'da saklanan LearningState'i diske yazar ve
        ogrenme istatistiklerini kaydeder. AssemblyLearner zaten her
        guncellemede state'i kaydeder; uyku sirasinda ek guvenlik icin
        forzeli save yapilir ve istatistikler journal'e yazilir.

        Var olan veri asla silinmez: bozuk/okunamayan dosya durumunda
        veri = {} ile devam edilir ama dosya yazilmaz. Hata durumunda
        -1 dondurulur (uyku logunda ayrintilendirilebilsin).
        """
        if asm_ogren is not None:
            try:
                asm_ogren.state.save()
            except Exception:
                pass
        # AssemblyLearner state saved at uzuv/asm_ogren.json (see ust_beyn.py)
        yol = ROOT / "uzuv" / "asm_ogren.json"
        try:
            import json as _json
            try:
                ham = yol.read_text(encoding="utf-8")
            except OSError:
                # Dosya yok: veri bos, isleme devam et (dosya yazilmaz)
                ham = None
            if ham is None:
                veri = {}
            else:
                try:
                    veri = _json.loads(ham)
                except ValueError:
                    # JSON bozuk: var olan dosyaya dokunma, veri bos
                    veri = {}
            if not isinstance(veri, dict):
                veri = {}
            toplam_program = sum(
                len(v) for v in veri.get("programs", {}).values()
            )
            toplam_agirlik = len(veri.get("bagil", {}))
            toplam_gorev = veri.get("total_tasks", 0)
            if getattr(self, "jour", None) is not None:
                self.jour.log(
                    "asm_ogren_konsolide",
                    program_sayisi=toplam_program,
                    agirlik_sayisi=toplam_agirlik,
                    toplam_gorev=toplam_gorev,
                )
            # Forzeli save: state zaten bellekteyse, diske yaz
            return toplam_program
        except Exception:
            return -1

    # ---------- Nöral rüya: Uyku sırasında deneyim tekrarı ----------
    def _nn_usb_rüya(self, nn_usb) -> int:
        """Journal'deki usb_yeni_cihaz kayıtlarını nn_usb'dan tekrar geçirir.

        Uyku sırasında deneyim tekrarı (experience replay) ile nöral
        ağırlıkları pekiştirir.
        """
        tekrar = 0
        try:
            with open(ROOT / "journal.jsonl", encoding="utf-8") as f:
                for satir in f:
                    if not satir.strip():
                        continue
                    try:
                        kayit = json.loads(satir)
                    except ValueError:
                        continue
                    if kayit.get("kind") != "usb_yeni_cihaz":
                        continue
                    _v = int(kayit.get("vendor", "0"), 16) if all(c in "0123456789abcdefABCDEF" for c in str(kayit.get("vendor", "0"))) else 0
                    _p = int(kayit.get("product", "0"), 16) if all(c in "0123456789abcdefABCDEF" for c in str(kayit.get("product", "0"))) else 0
                    _nn_giriş = [_v / 65535.0, _p / 65535.0, 0.5,
                                 1.0 if kayit.get("manufacturer") else 0.0,
                                 1.0 if kayit.get("product_name") else 0.0,
                                 1.0]
                    nn_usb.öğren(_nn_giriş, [1.0, 0.0, 0.0], diske_yaz=False)
                    tekrar += 1
        except OSError:
            pass
        nn_usb.kaydet()
        return tekrar

    def _nn_ag_rüya(self, nn_ag) -> int:
        """Journal'deki ag_yeni_trafigi kayıtlarını nn_ag'dan tekrar geçirir.

        Uyku sırasında deneyim tekrarı ile nöral ağırlıkları pekiştirir.
        """
        tekrar = 0
        try:
            with open(ROOT / "journal.jsonl", encoding="utf-8") as f:
                for satir in f:
                    if not satir.strip():
                        continue
                    try:
                        kayit = json.loads(satir)
                    except ValueError:
                        continue
                    if kayit.get("kind") != "ag_yeni_trafigi":
                        continue
                    _lp = float(kayit.get("local_port", 0)) / 65535.0
                    _rp = float(kayit.get("remote_port", 0)) / 65535.0
                    _proto = 1.0 if str(kayit.get("protocol", "")).lower() == "tcp" else 0.0
                    _nn_giriş = [_lp, _rp, _proto, 0.5, 0.5, 0.5]
                    nn_ag.öğren(_nn_giriş, [1.0, 0.0, 0.0], diske_yaz=False)
                    tekrar += 1
        except OSError:
            pass
        nn_ag.kaydet()
        return tekrar

    # ---------- Yeni: Ana nöral beyin rüya modu ----------

    def _stim_to_vektor(self, stim: str, boyut: int) -> list[float]:
        """Sinyal stringini sabit boyutlu sayısal vektöre çevirir.

        Her karakterin ASCII değeri ve kelime frekansları kullanılarak
        deterministik bir vektor üretilir. Aynı stim her zaman aynı
        vektörü verir (nöral beyin için tutarlılık).
        """
        vektor = [0.0] * boyut
        if not stim:
            return vektor

        parcalar = stim.split("|")
        for i, parca in enumerate(parcalar):
            if i >= boyut:
                break
            # Her parcanın ilk karakterinin ASCII değeri normalize edilmiş
            val = ord(parca[0]) / 255.0 if parca else 0.0
            # Parca uzunluğu da etki eder (daha uzun = daha önemli sinyal)
            uzunluk_etki = min(1.0, len(parca) / 20.0)
            vektor[i] = (val + uzunluk_etki) / 2.0

        # Kalan boş slots'u stim'in hash'i ile doldur (tutarlı random)
        # Her slot için farklı bir hash değeri kullan (stim_hash'i bölerek
        # sifirlamamak icin her seferinde yeni bir hash hesaplanir)
        stim_hash_base = sum(ord(c) for c in stim)
        for i in range(len(parcalar), boyut):
            slot_hash = (stim_hash_base + i * 31) % 1000
            vektor[i] = (slot_hash % 100) / 100.0

        return vektor

    def _action_to_idx(self, action: str) -> Optional[int]:
        """Eylem stringini nn_ana'nın 5 çıkış nöronuna map eder."""
        # Ana eylem kategorileri (nn_ana çıkış katmanı = 5 nöron)
        eylem_harita = {
            "rest": 0,
            "eat": 1,
            "wander": 2,
            "nest": 3,
            "console": 4,
        }
        # Önce tam eşleşme dene
        if action in eylem_harita:
            return eylem_harita[action]
        # Önek eşleştirmesi (cmd:..., sense:..., explore:... vb.)
        if action.startswith("cmd:"):
            return 2  # wander kategorisine yaklaştır
        if action.startswith("sense_"):
            return 2
        if action.startswith("explore:"):
            return 2
        if action == "katalogla":
            return 3
        if action == "atolye":
            return 4
        return None  # Eşleşmediğinde hiçe dön, çağıran karar versin

    def _nn_ana_rüya(self, nn_ana) -> int:
        """Journal'deki learn/act kayıtlarını nn_ana'dan tekrar geçirir.

        Uyku sırasında deneyim tekrarı (experience replay) ile ana nöral
        beyin ağırlıklarını pekiştirir. Önceki deneyimlerden öğrenerek
        daha akıllı kararlar almasını sağlar.

        Dönüş: İşlenen kayıt sayısı.
        """
        tekrar = 0
        try:
            with open(ROOT / "journal.jsonl", encoding="utf-8") as f:
                satırlar = [s for s in f if s.strip()]
        except OSError:
            nn_ana.kaydet()
            return 0

        # Son 300 kaydı al (bellek koruması, çok eski deneyimler az ağırlıklı)
        son_kayıtlar = satırlar[-300:] if len(satırlar) > 300 else satırlar

        for satir in son_kayıtlar:
            try:
                kayıt = json.loads(satir)
            except ValueError:
                continue

            if kayıt.get("kind") not in ("learn", "act"):
                continue

            stim = kayıt.get("stim", "")
            action = kayıt.get("action", "")
            reward = float(kayıt.get("R", 0.0))

            if not stim or not action:
                continue

            # Sinyal stringini sayısal vektöre çevir (48 boyutlu)
            giriş = self._stim_to_vektor(stim, 48)

            # Eylem hedef vektörü (5 çıkışlı nn_ana için)
            hedef = [0.0] * 5
            action_idx = self._action_to_idx(action)
            if action_idx is None:
                continue

            # Pozitif ödül → eylemi pekiştir, negatif → zayıflat
            hedef[action_idx] = 1.0 if reward > 0 else 0.1

            nn_ana.öğren(giriş, hedef, diske_yaz=False)   # sayaç + kilit; yazma döngü sonunda
            tekrar += 1

        nn_ana.kaydet()
        return tekrar

    def save(self):
        self._model_tazeligini_normalize_et()
        yol = zeka.kayit("uyku.json")
        tmp = yol.with_name("%s.%d.tmp" % (yol.name, os.getpid()))
        tmp.write_text(json.dumps({"son": self.son}, ensure_ascii=False),
                       encoding="utf-8")
        os.replace(str(tmp), str(yol))

    def load(self):
        try:
            veri = json.loads(zeka.yol("uyku.json").read_text(
                encoding="utf-8"))
        except (OSError, ValueError):
            return False
        self.son = {_ad_duzelt(k): v for k, v in veri.get("son", {}).items()}
        if self._model_tazeligini_normalize_et():
            self.save()
        return True


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="konsolidasyon (uyku) tek basina")
    ap.add_argument("--zorla", action="store_true")
    args = ap.parse_args()
    cfg = json.loads((ROOT / "body.json").read_text(encoding="utf-8"))
    u = Uyku(cfg)
    k = u.karar(zorla=args.zorla)
    if not k:
        print("uyku gerekmiyor (deneyim taze, modeller genc)")
    else:
        print("uyku: %s" % k["ad"])
        print(u.uyu(k))


