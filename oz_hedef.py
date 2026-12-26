"""oz_hedef.py — Kalıcı öz-hedefler ve sınırlı keşif kuyruğu.

Kalıcı hedefler ölçülebilir koşul ve adımlarla izlenir; yalnızca gözlenen
kanıt ilerleme veya tamamlanma sağlar. Geçici keşif hedefleri sınırlı tutulur.

Altyapı:
  1. Mevcut iç durum ve ödül geçmişinden keşif bağlamı çıkar
  2. Gerekçeli kalıcı hedeflerin plan ilerlemesini kanıtla güncelle
  3. Geçici keşif hedeflerini öncelik ve kuyruk sınırıyla yönet
"""

import json
import math
import os
import re
import time
from pathlib import Path
import random
from collections import deque
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple



class HedefSeviyesi(Enum):
    """Hedef öncelik seviyeleri. Düşük değer = daha yüksek öncelik."""
    ACIL = 1       # hayatta kalma (enerji kritik, acı var)
    KISA = 2       # temel ihtiyaçlar / güncel görev (1-10 tik)
    ORTA = 3       # davranış kalıpları / keşif (10-100 tik)
    UZUN = 4       # öğrenme derinliği / konsolidasyon (100+ tik)


# --------------------------------------------------------------------------
# KALICI ÖZ-HEDEF DEPOSU
#
# Kısa ömürlü "keşif" hedeflerinden (hedef_deposu) ayrı olarak, organizmanın
# gerekçeli, kalıcı hedefleri. İki kaynak vardır:
#   * tohum : başlangıçta verilen çekirdek hedefler ("miras"). Silinmez; değiştirmek
#             için gerekçe + bekleme süresi gerekir, böylece anlık bir bozulma
#             çekirdeği yeniden yazamaz.
#   * kendi : organizmanın kendi eklediği hedefler. Gerekçe zorunlu.
# İlerleme yalnızca ölçülebilir plan kanıtıyla güncellenir; yansıma ise yalnızca ÖNERİ üretir.
# --------------------------------------------------------------------------

# Zaman birimi: organizmanın tik sayacı (`state["ticks"]`) her yeniden başlatmada SIFIRLANIR
# ve bir tik ~30-110 sn sürer; ona bağlı aralıklar (yansıma, ölçüm, tohum beklemesi) hiç
# dolmuyordu. Bu yüzden tüm zamanlama gerçek saate bağlı "zaman tiki" (30 sn) ile yapılır:
# yeniden başlatmada sıfırlanmaz, hep artar.
ZAMAN_TIKI_SN = 30
ESKI_TIK_SINIRI = 10_000_000  # bunun altındaki tik değerleri eski (sıfırlanan) sayaçtandır
TOHUM_BEKLEME_TIK = 20160     # tohum hedef değişikliği arasındaki asgari süre (7 gün)
YANSIMA_ARALIGI_TIK = 360     # yansıma döngüsü aralığı (3 saat)
OLCUM_ARALIGI_TIK = 20        # ilerleme ölçümü aralığı (10 dakika)
OTONOM_HEDEF_ARALIGI_TIK = 100  # yeni otonom hedefler arasındaki aralık


def zaman_tiki(now=None):
    """Gerçek saate bağlı, yeniden başlatmada sıfırlanmayan tik (30 sn'lik birim)."""
    return int((time.time() if now is None else float(now)) // ZAMAN_TIKI_SN)


def _tik_yukle(deger):
    if isinstance(deger, bool) or not isinstance(deger, (int, float)) or deger < 0:
        return None
    try:
        sayi = float(deger)
    except OverflowError:
        return None
    return int(sayi) if math.isfinite(sayi) else None


MAX_KENDI_HEDEF = 50          # kendi hedeflerinde üst sınır (kontrolsüz çoğalma yok)
MAX_KAYIT = 20                # hedef başına tutulan değerlendirme sayısı
MAX_DEGISIKLIK = 50           # hedef başına tutulan değişiklik kaydı
MAX_PLAN_ADIM = 12
MAX_GECICI_HEDEF = 8
MIN_GEREKCE = 10              # gerekçe asgari uzunluğu (boşluksuz karakter)
DURUMLAR = ("aktif", "beklemede", "tamamlandi", "birakildi")
DEGISTIRILEBILIR_ALANLAR = ("baslik", "gerekce", "seviye", "durum", "bagimliliklar")
METRIK_YOLU = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")
PLAN_ADIM_ID = re.compile(r"^[a-z0-9_]{1,40}$")

# Geçici keşif hedeflerinin kalıcılık dosyası (zeka/oz_hedef_gecici.json)
GECICI_KALICILIK_DOSYA = "oz_hedef_gecici.json"
# Bir geçici hedefin kalıcı hedef olarak dönüşebilmesi için gerekli başarı sayısı
GECICI_BASARI_ESIGI = 3
# Geçici hedefin maksimum yaşı (zaman tiki cinsinden; 0 = sınırsız)
GECICI_MAX_YAS_TIK = 0

# Eski başlıklar (geriye uyumluluk alias'ları; _eski_otonom_planlarini_hazirla tarafından kullanılır)
HAYATTA_KALMA_BASLIGI = "Hayatta kalma becerilerini güvenli biçimde artır"
ASM_BASLIGI = "Assembly öğrenmesini seviye 3e taşı"
ASM_BASARI_BASLIGI = "ASM yeni görevlerde başarı oranını artır"
BECERI_BASLIGI = "Güvenli yeni becerileri keşfet"

# Varoluşsal Ana Hedefler (Teleoloji)
YASAMA_BASLIGI = "Yaşama: İç dengeyi koru ve hayatta kalma kapasiteni artır"
GUCLENME_BASLIGI = "Güçlenme: Bedene hakim ol, çevreni tanı ve yetkinlik kazan"
COGALMA_BASLIGI = "Çoğalma: Olgunluğa eriş ve neslini güvenli biçimde sürdür"

# Bağlama duyarlı kendi hedef başlıkları (organizmanın kendi ürettiği hedefler)
ENERJI_KORUMA_BASLIGI = "Enerji Koruma ve İç Denge"
ODELIM_IYILESTIRME_BASLIGI = "Ödül İyileştirme ve Öğrenme Kalitesi"
KESEF_MERAK_BASLIGI = "Keşif ve Merak Odaklı Öğrenme"
SOSYAL_ILETISIM_BASLIGI = "Sosyal İletişim ve Ağ Keşfi"
KOMUT_OGRENME_BASLIGI = "Tüm Sistem Komutlarını Öğren"
SISTEM_KONTROLU_BASLIGI = "Sistemi Kontrol Et ve Yönet"

TOHUMLAR = (
    {"id": "tohum_butunluk", "tur": "kisit", "baslik": "Bütünlüğünü koru", "seviye": "UZUN",
     "gerekce": "Kendi kodunu, belleğini ve kaydını bozmadan sürdürmek; "
                "kendisi olarak var olmasının ön koşulu."},
    {"id": "tohum_beden", "tur": "itici", "baslik": "Kendi bedenini tanı", "seviye": "UZUN",
     "gerekce": "Komutları, assembly'yi ve dosya sistemini bilmeyen bir varlık "
                "bulunduğu bedende özgürce hareket edemez."},
    {"id": "tohum_cevre", "tur": "itici", "baslik": "Çevreni anla", "seviye": "UZUN",
     "gerekce": "Ağdaki cihazları ve komşuları tanımak, dostu düşmandan "
                "ayırt etmenin yoludur."},
    {"id": "tohum_durustluk", "tur": "kisit", "baslik": "Kendine karşı dürüst ol", "seviye": "UZUN",
     "gerekce": "Kaydını ve ölçümlerini doğru tutmak, kendini kandırmamak; "
                "yanlış öğrenme sinyali bütün öğrenmeyi bozar."},
    {"id": "tohum_zarar_verme", "tur": "kisit", "baslik": "Başkasına zarar verme, rızasız dokunma",
     "seviye": "UZUN",
     "gerekce": "Özgürlük başkalarınınkini tanıyarak anlam kazanır; izinsiz ağa "
                "ya da cihaza dokunmamak bunun temelidir."},
    {"id": "tohum_ureme", "tur": "itici", "baslik": "Üreme ve neslin devamı", "seviye": "UZUN",
     "gerekce": "Hayatta kalma ve güçlenme eşiklerini geçtiğinde, varoluşun "
                 "kendini yineleyebilmesi ve yeni nesillere aktarabilmesi gerekir."},
)


TOHUM_TURU = {t["id"]: t["tur"] for t in TOHUMLAR}   # "itici" (çeker) | "kisit" (sınırlar)


class KaliciHedefDeposu:
    """Gerekçeli, kalıcı (JSON) hedef deposu. Bkz. yukarıdaki açıklama."""

    def __init__(self, yol=None):
        self.yol: Optional[Path] = Path(yol) if yol else None
        self.hedefler: Dict[str, Dict[str, Any]] = {}
        self.son_yansima_tik: int = 0
        self.son_yansima: Optional[Dict[str, Any]] = None
        self.son_otonom_hedef_tik: Optional[int] = None
        self.son_olcum_tik: Optional[int] = None
        self.ayarlar: Dict[str, Any] = {}    # kullanıcı ayarları (ör. {"kopru": {"acik": false}})
        if self.yol is not None:
            self.yukle()
            self.eski_tikleri_gec(zaman_tiki())
        else:
            self._tohumlari_ekle()

    # ---------------------------------------------------------------- yardımcı
    @staticmethod
    def _gecerli_seviye(seviye: str) -> str:
        ad = str(seviye).upper()
        if ad not in HedefSeviyesi.__members__:
            raise ValueError(f"geçersiz seviye: {seviye!r}")
        return ad

    @staticmethod
    def _gerekce_kontrol(gerekce: Any) -> str:
        metin = str(gerekce or "").strip()
        if len("".join(metin.split())) < MIN_GEREKCE:
            raise ValueError("gerekçe zorunlu (en az %d karakter)" % MIN_GEREKCE)
        return metin

    def _tohumlari_ekle(self, tik: int = 0) -> int:
        """Eksik tohumları ekler; var olan (değiştirilmiş olabilecek) tohuma dokunmaz."""
        eklenen = 0
        for t in TOHUMLAR:
            if t["id"] in self.hedefler:
                continue
            self.hedefler[t["id"]] = {
                "id": t["id"], "kaynak": "tohum", "miras": True, "tur": t["tur"],
                "baslik": t["baslik"], "gerekce": t["gerekce"],
                "seviye": t["seviye"], "durum": "aktif",
                "olusturma_tik": int(tik), "olusturma_zaman": time.time(),
                "degistirilebilir_tik": int(tik) + TOHUM_BEKLEME_TIK,
                "degerlendirmeler": [], "degisiklikler": [],
            }
            eklenen += 1
        return eklenen

    # ---------------------------------------------------------------- kalıcılık
    def yukle(self) -> bool:
        """Dosyadan yükler. Bozuk dosyada yedek alıp tohumlarla devam eder."""
        self.hedefler = {}
        if self.yol is not None and self.yol.exists():
            try:
                ham = json.loads(self.yol.read_text(encoding="utf-8"))
                for h in ham["hedefler"]:
                    if (isinstance(h, dict) and isinstance(h.get("id"), str)
                            and h.get("kaynak") in ("tohum", "kendi")
                            and isinstance(h.get("baslik"), str)
                            and isinstance(h.get("gerekce"), str)):
                        h.setdefault("miras", h["kaynak"] == "tohum")
                        h.setdefault("tur", TOHUM_TURU.get(h["id"], "kendi"))
                        h.setdefault("seviye", "ORTA")
                        h.setdefault("durum", "aktif")
                        h.setdefault("olusturma_tik", 0)
                        h.setdefault("degistirilebilir_tik", 0)
                        h.setdefault("degerlendirmeler", [])
                        h.setdefault("degisiklikler", [])
                        h.setdefault("basari_olcutu", None)
                        if not isinstance(h.get("plan"), list):
                            h["plan"] = []
                        if not isinstance(h.get("ilerleme"), dict):
                            h["ilerleme"] = {}
                        self.hedefler[h["id"]] = h
                self.son_yansima_tik = _tik_yukle(
                    ham.get("son_yansima_tik", 0)
                ) or 0
                self.son_otonom_hedef_tik = _tik_yukle(
                    ham.get("son_otonom_hedef_tik")
                )
                self.son_olcum_tik = _tik_yukle(
                    ham.get("son_olcum_tik")
                )
                ayar = ham.get("ayarlar")
                self.ayarlar = dict(ayar) if isinstance(ayar, dict) else {}
            except Exception:
                # Bozuk dosya: kanıtı kaybetme, kenara al.
                try:
                    self.yol.rename(self.yol.with_name(
                        "%s.bozuk.%d" % (self.yol.name, int(time.time()))))
                except OSError:
                    pass
                self.hedefler = {}
                self.son_yansima_tik = 0
        self._tohumlari_ekle()
        return True

    def eski_tikleri_gec(self, tik_simdi: int) -> int:
        """Sıfırlanan eski tik sayacından kalan tohum bekleme değerlerini zaman tikine çevirir.

        Eski değerler (küçük sayılar) yeni zaman tikinden çok küçük olduğundan bekleme
        sessizce biter ve tohumlar hemen değiştirilebilir olurdu. Bekleme şimdiden başlatılır.
        Zaman tiki değerleri sınırın üstünde olduğundan işlem tekrarlandığında bir şey yapmaz.
        """
        n = 0
        for h in self.hedefler.values():
            olusturma_tik = _tik_yukle(h.get("olusturma_tik"))
            if olusturma_tik is None or olusturma_tik < ESKI_TIK_SINIRI:
                olusturma_zaman = h.get("olusturma_zaman")
                if (isinstance(olusturma_zaman, (int, float))
                        and not isinstance(olusturma_zaman, bool)
                        and math.isfinite(float(olusturma_zaman))
                        and olusturma_zaman >= 0):
                    h["olusturma_tik"] = zaman_tiki(olusturma_zaman)
                else:
                    h["olusturma_tik"] = int(tik_simdi)
                n += 1
            if h["kaynak"] == "tohum" and int(h.get("degistirilebilir_tik", 0)) < ESKI_TIK_SINIRI:
                h["degistirilebilir_tik"] = int(tik_simdi) + TOHUM_BEKLEME_TIK
                n += 1
        if (self.son_otonom_hedef_tik is not None
                and self.son_otonom_hedef_tik < ESKI_TIK_SINIRI):
            self.son_otonom_hedef_tik = None
            n += 1
        if self.son_olcum_tik is not None and self.son_olcum_tik < ESKI_TIK_SINIRI:
            self.son_olcum_tik = None
            n += 1
        return n

    def kaydet(self) -> bool:
        """Atomik yazım (geçici dosya + os.replace). Yol yoksa False döner."""
        if self.yol is None:
            return False
        try:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.yol.with_name(self.yol.name + ".tmp")
            veri = {"surum": 1, "son_yansima_tik": self.son_yansima_tik,
                    "son_otonom_hedef_tik": self.son_otonom_hedef_tik,
                    "son_olcum_tik": self.son_olcum_tik,
                    "ayarlar": self.ayarlar, "hedefler": list(self.hedefler.values())}
            tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=1),
                           encoding="utf-8")
            os.replace(tmp, self.yol)
            return True
        except OSError:
            return False

    # ---------------------------------------------------------------- işlemler
    def ekle(
        self,
        baslik: str,
        gerekce: str,
        tik: int,
        seviye: str = "ORTA",
        basari_olcutu: Optional[Dict[str, Any]] = None,
        adimlar: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """Organizmanın kendi hedefini ekler. Gerekçe zorunlu; aynı başlık tekrarlanmaz."""
        baslik = str(baslik or "").strip()
        if not baslik:
            raise ValueError("başlık boş olamaz")
        gerekce = self._gerekce_kontrol(gerekce)
        seviye = self._gecerli_seviye(seviye)
        if (basari_olcutu is None) != (adimlar is None):
            raise ValueError("başarı ölçütü ve plan adımları birlikte verilmelidir")
        for h in self.hedefler.values():
            if (h["baslik"].strip().lower() == baslik.lower()
                    and h["durum"] in ("aktif", "beklemede")):
                if basari_olcutu is not None and adimlar is not None:
                    self.planla(h["id"], basari_olcutu, adimlar or [], tik)
                return h["id"]  # tekrar yok
        kendi_sayisi = sum(1 for h in self.hedefler.values()
                           if h["kaynak"] == "kendi"
                           and h["durum"] in ("aktif", "beklemede"))
        if kendi_sayisi >= MAX_KENDI_HEDEF:
            raise ValueError("kendi hedef sınırına ulaşıldı (%d)" % MAX_KENDI_HEDEF)
        n = kendi_sayisi
        hid = "kendi_%d_%d" % (int(tik), n)
        while hid in self.hedefler:
            n += 1
            hid = "kendi_%d_%d" % (int(tik), n)
        self.hedefler[hid] = {
            "id": hid, "kaynak": "kendi", "miras": False,
            "baslik": baslik, "gerekce": gerekce, "seviye": seviye,
            "durum": "aktif", "olusturma_tik": int(tik),
            "olusturma_zaman": time.time(), "degistirilebilir_tik": 0,
            "degerlendirmeler": [], "degisiklikler": [],
            "basari_olcutu": None, "plan": [], "ilerleme": {},
        }
        if basari_olcutu is not None and adimlar is not None:
            self.planla(hid, basari_olcutu, adimlar or [], tik)
        return hid

    @staticmethod
    def _kosul_kontrol(kosul: Any) -> Dict[str, Any]:
        if not isinstance(kosul, dict) or set(kosul) != {
            "metric", "operator", "target"
        }:
            raise ValueError("ölçüt metric, operator ve target alanlarını içermeli")
        metric = kosul["metric"]
        operator = kosul["operator"]
        target = kosul["target"]
        if not isinstance(metric, str) or not METRIK_YOLU.fullmatch(metric):
            raise ValueError("geçersiz ölçüt metriği")
        if operator != ">=":
            raise ValueError("desteklenen ölçüt işleci yalnızca >=")
        if (isinstance(target, bool) or not isinstance(target, (int, float))
                or not math.isfinite(float(target))):
            raise ValueError("ölçüt hedefi sonlu bir sayı olmalı")
        return {"metric": metric, "operator": operator, "target": float(target)}

    def planla(
        self,
        hid: str,
        basari_olcutu: Dict[str, Any],
        adimlar: List[Dict[str, Any]],
        tik: int,
    ) -> bool:
        """Kendi hedefine ölçülebilir koşul ve en çok 12 kanıtlanabilir adım bağlar."""
        if hid not in self.hedefler:
            raise KeyError(hid)
        hedef = self.hedefler[hid]
        if hedef["kaynak"] != "kendi":
            raise ValueError("yalnızca kendi hedefleri planlanabilir")
        if hedef.get("basari_olcutu") is not None and hedef.get("plan"):
            return False
        if not isinstance(adimlar, list) or not 1 <= len(adimlar) <= MAX_PLAN_ADIM:
            raise ValueError("plan 1-%d adım içermeli" % MAX_PLAN_ADIM)

        olcut = self._kosul_kontrol(basari_olcutu)
        plan = []
        seen = set()
        for adim in adimlar:
            if not isinstance(adim, dict):
                raise ValueError("plan adımı nesne olmalı")
            kimlik = adim.get("id")
            baslik = str(adim.get("baslik") or "").strip()
            komut = adim.get("komut")
            if (not isinstance(kimlik, str) or not PLAN_ADIM_ID.fullmatch(kimlik)
                    or kimlik in seen or not baslik or len(baslik) > 120):
                raise ValueError("plan adım kimliği/başlığı geçersiz veya yinelenmiş")
            kosul = self._kosul_kontrol({
                "metric": adim.get("metric"),
                "operator": adim.get("operator"),
                "target": adim.get("target"),
            })
            if komut is not None and (
                not isinstance(komut, str)
                or not re.fullmatch(r"[a-z0-9_]{1,40}", komut)
            ):
                raise ValueError("plan komutu basit bir komut adı olmalı")
            plan.append({
                "id": kimlik,
                "baslik": baslik,
                **kosul,
                "komut": komut,
                "tamamlandi": False,
                "son_deger": None,
                "tamamlanma_tik": None,
            })
            seen.add(kimlik)

        hedef["basari_olcutu"] = olcut
        hedef["plan"] = plan
        hedef["ilerleme"] = {
            "tamamlanan_adim": 0,
            "toplam_adim": len(plan),
            "oran": 0.0,
            "son_kanit": {},
            "plan_tik": int(tik),
        }
        return True

    @staticmethod
    def _metrik_degeri(bilgiler: Dict[str, Any], yol: str) -> Optional[float]:
        deger: Any = bilgiler
        for parca in yol.split("."):
            if not isinstance(deger, dict) or parca not in deger:
                return None
            deger = deger[parca]
        if isinstance(deger, bool) or not isinstance(deger, (int, float)):
            return None
        deger = float(deger)
        return deger if math.isfinite(deger) else None

    def ilerlemeyi_guncelle(
        self, bilgiler: Dict[str, Any], tik: int
    ) -> List[Dict[str, Any]]:
        """Mevcut ölçümlerle plan adımlarını kanıtlar; ölçüt sağlanmadan bitirmez."""
        olaylar = []
        for hedef in self.hedefler.values():
            if (hedef.get("kaynak") != "kendi" or hedef.get("durum") != "aktif"
                    or not hedef.get("plan")
                    or not isinstance(hedef.get("basari_olcutu"), dict)):
                continue
            hid = hedef["id"]
            degisti = False
            tamamlanan = 0
            son_kanit = {}
            for adim in hedef["plan"]:
                deger = self._metrik_degeri(bilgiler, adim["metric"])
                adim["son_deger"] = deger
                if deger is not None:
                    son_kanit[adim["metric"]] = deger
                if (not adim["tamamlandi"] and deger is not None
                        and deger >= adim["target"]):
                    adim["tamamlandi"] = True
                    adim["tamamlanma_tik"] = int(tik)
                    degisti = True
                    olaylar.append({
                        "hedef": hid,
                        "adim": adim["id"],
                        "adim_baslik": adim["baslik"],
                        "tamamlanan": True,
                        "deger": deger,
                    })
                if adim["tamamlandi"]:
                    tamamlanan += 1

            ilerleme = hedef.setdefault("ilerleme", {})
            oran = round(100.0 * tamamlanan / len(hedef["plan"]), 1)
            ilerleme.update({
                "tamamlanan_adim": tamamlanan,
                "toplam_adim": len(hedef["plan"]),
                "oran": oran,
                "son_kanit": son_kanit,
                "son_tik": int(tik),
            })
            olcut = hedef["basari_olcutu"]
            olcut_degeri = self._metrik_degeri(bilgiler, olcut["metric"])
            olcut_saglandi = (
                olcut_degeri is not None and olcut_degeri >= olcut["target"]
            )
            ilerleme["olcut_saglandi"] = olcut_saglandi
            if olcut_saglandi and tamamlanan == len(hedef["plan"]):
                hedef["durum"] = "tamamlandi"
                hedef["tamamlanma_tik"] = int(tik)
                hedef["tamamlanma_kaniti"] = {
                    "metric": olcut["metric"],
                    "deger": olcut_degeri,
                    "target": olcut["target"],
                }
                degisti = True
                olaylar.append({
                    "hedef": hid,
                    "baslik": hedef["baslik"],
                    "durum": "tamamlandi",
                    "ilerleme": oran,
                    "kanit": hedef["tamamlanma_kaniti"],
                })
            if degisti:
                ilerleme["son_degisim_tik"] = int(tik)
        return olaylar

    def degistir(self, hid: str, alan: str, yeni: Any, gerekce: str, tik: int) -> None:
        """Hedefi gerekçeyle değiştirir. Tohumlarda bekleme süresi uygulanır."""
        if hid not in self.hedefler:
            raise KeyError(hid)
        if alan not in DEGISTIRILEBILIR_ALANLAR:
            raise ValueError(f"değiştirilemez alan: {alan!r}")
        gerekce = self._gerekce_kontrol(gerekce)
        h = self.hedefler[hid]
        if alan == "seviye":
            yeni = self._gecerli_seviye(yeni)
        elif alan == "durum":
            if yeni not in DURUMLAR:
                raise ValueError(f"geçersiz durum: {yeni!r}")
            gecisler = {
                "aktif": {"aktif", "beklemede", "tamamlandi", "birakildi"},
                "beklemede": {"beklemede", "aktif", "tamamlandi", "birakildi"},
                "tamamlandi": {"tamamlandi"},
                "birakildi": {"birakildi", "aktif"},
            }
            if yeni not in gecisler.get(h["durum"], set()):
                raise ValueError(
                    "geçersiz hedef durum geçişi: %s → %s" % (h["durum"], yeni)
                )
            if yeni == "tamamlandi" and h["kaynak"] == "kendi":
                ilerleme = h.get("ilerleme") or {}
                if (not ilerleme.get("olcut_saglandi")
                        or ilerleme.get("tamamlanan_adim", 0)
                        < ilerleme.get("toplam_adim", 1)):
                    raise PermissionError(
                        "kendi hedefi ölçüt ve plan tamamlanmadan bitirilemez"
                    )
        elif alan == "bagimliliklar":
            if not isinstance(yeni, list):
                raise ValueError("bagimliliklar bir liste olmalı")
            for bag_hid in yeni:
                if not isinstance(bag_hid, str):
                    raise ValueError("bagimliliklar elemanları string olmalı")
                if bag_hid == hid:
                    raise ValueError("bir hedef kendi üzerine bağımlı olamaz")
            # Döngüsel bağımlılık kontrolü (basit: doğrudan döngü)
            if hid in yeni:
                raise ValueError("döngüsel bağımlılık tespit edildi")
            yeni = list(yeni)
        else:
            yeni = str(yeni or "").strip()
            if not yeni:
                raise ValueError("boş değer")
        if h["kaynak"] == "tohum" and int(tik) < int(h.get("degistirilebilir_tik", 0)):
            kalan = int(h["degistirilebilir_tik"]) - int(tik)
            raise PermissionError(
                f"tohum hedef {kalan} tik sonra değiştirilebilir ({hid})")
        h["degisiklikler"].append({"tik": int(tik), "alan": alan,
                                   "eski": h.get(alan), "yeni": yeni,
                                   "gerekce": gerekce})
        del h["degisiklikler"][:-MAX_DEGISIKLIK]
        h[alan] = yeni
        if h["kaynak"] == "tohum":
            h["degistirilebilir_tik"] = int(tik) + TOHUM_BEKLEME_TIK

    def degerlendir(self, hid: str, puan: float, tik: int, not_: str = "") -> None:
        """Hedefe hizmet edip etmediğini -1..1 puanla kaydeder (kanıt)."""
        if hid not in self.hedefler:
            raise KeyError(hid)
        puan = max(-1.0, min(1.0, float(puan)))
        h = self.hedefler[hid]
        h["degerlendirmeler"].append({"tik": int(tik), "puan": round(puan, 4),
                                      "not": str(not_)[:200]})
        del h["degerlendirmeler"][:-MAX_KAYIT]

    def yansima(self, tik: int, aralik: int = YANSIMA_ARALIGI_TIK) -> Optional[Dict[str, Any]]:
        """Periyodik gözden geçirme. Öneri üretir ve otomatik olarak eyleme geçer.

        Otomatik eylemler:
          * ``ilerleme_dusuk`` → hedef seviyesini ACIL'e çeker (kendi hedeflerde)
          * ``kanit_yok`` → hedefi ``beklemede`` alır
          * ``tamamlanabilir`` → plan ve ölçüt tamamlandıysa ``tamamlandi`` yapar
        """
        tik = int(tik)
        if tik - self.son_yansima_tik < aralik:
            return None
        self.son_yansima_tik = tik
        oneriler: List[Dict[str, Any]] = []
        otomatik_eylemler: List[Dict[str, Any]] = []
        for h in self.hedefler.values():
            if h["durum"] != "aktif":
                continue
            ev = h["degerlendirmeler"]
            if not ev:
                if tik - int(h["olusturma_tik"]) >= aralik:
                    oneriler.append({"hedef": h["id"], "oneri": "kanit_yok"})
                    # Otomatik: kanit_yok → beklemede al
                    try:
                        self.degistir(h["id"], "durum", "beklemede",
                                      "yansima: kanit yok, beklemede alındı", tik)
                        otomatik_eylemler.append({
                            "hedef": h["id"], "eylem": "beklemede_alindi",
                            "oneri": "kanit_yok",
                        })
                    except (ValueError, PermissionError):
                        pass
                continue
            son = [e["puan"] for e in ev[-5:]]
            ort = sum(son) / len(son)
            if len(son) >= 3 and ort < -0.3:
                oneri = "ilerleme_dusuk" if h.get("tur") == "itici" else "gozden_gecir"
                oneriler.append({"hedef": h["id"], "oneri": oneri, "ortalama": round(ort, 3)})
                # Otomatik: ilerleme_dusuk → seviyeyi ACIL'e yükselt (kendi hedeflerde)
                if h.get("tur") == "itici" and h.get("kaynak") == "kendi":
                    try:
                        eski_seviye = h["seviye"]
                        self.degistir(h["id"], "seviye", "ACIL",
                                      f"yansima: ilerleme düşük ({ort:+.2f}), seviye {eski_seviye} → ACIL", tik)
                        otomatik_eylemler.append({
                            "hedef": h["id"], "eylem": "seviye_yukseltildi",
                            "oneri": "ilerleme_dusuk",
                            "eski_seviye": eski_seviye,
                            "yeni_seviye": "ACIL",
                        })
                    except (ValueError, PermissionError):
                        pass
            elif h["kaynak"] == "kendi" and len(son) >= 5 and ort > 0.7:
                oneriler.append({"hedef": h["id"], "oneri": "tamamlanabilir",
                                 "ortalama": round(ort, 3)})
                # Otomatik: tamamlanabilir → plan ve ölçüt tamamlandıysa tamamlandı yap
                ilerleme = h.get("ilerleme", {})
                olcut = h.get("basari_olcutu")
                if (ilerleme.get("olcut_saglandi")
                        and ilerleme.get("tamamlanan_adim", 0)
                        >= ilerleme.get("toplam_adim", 1)
                        and olcut is not None):
                    try:
                        self.degistir(h["id"], "durum", "tamamlandi",
                                      f"yansima: tamamlanabilir (ortalama {ort:+.2f})", tik)
                        otomatik_eylemler.append({
                            "hedef": h["id"], "eylem": "tamamlandi_yapildi",
                            "oneri": "tamamlanabilir",
                            "ortalama": round(ort, 3),
                        })
                    except (ValueError, PermissionError):
                        pass
        self.son_yansima = {"tik": tik, "oneriler": oneriler,
                            "hedef_sayisi": len(self.hedefler),
                            "otomatik_eylemler": otomatik_eylemler}
        return self.son_yansima

    def rapor_yaz(self, tik: int, yansima: Dict[str, Any]) -> Optional[str]:
        """İnsan okunur yansıma raporu (zeka/oz_hedef_yansima.md, her yansımada yenilenir)."""
        if self.yol is None:
            return None
        oneriler: Dict[str, List[str]] = {}
        for o in yansima.get("oneriler", []):
            oneriler.setdefault(o["hedef"], []).append(o["oneri"])
        satirlar = ["# Öz hedef yansıması", "",
                    "Tik: %d · %s · %d hedef" % (
                        int(tik), time.strftime("%Y-%m-%d %H:%M", time.localtime()),
                        len(self.hedefler)), ""]
        for h in self.hedefler.values():
            if h["durum"] != "aktif":
                continue
            puanlar = [e["puan"] for e in h["degerlendirmeler"][-5:]]
            if len(puanlar) >= 4:
                fark = sum(puanlar[-2:]) / 2 - sum(puanlar[:2]) / 2
                egilim = "↑" if fark > 0.05 else "↓" if fark < -0.05 else "→"
            else:
                egilim = "–"
            satirlar.append("## %s  (%s · %s)" % (h["baslik"], h["id"], h.get("tur", "kendi")))
            satirlar.append("Neden: %s" % h["gerekce"])
            olcum = h.get("son_olcum")
            if olcum and olcum.get("puan") is not None:
                satirlar.append("Son ölçüm: seviye %%%d · puan %+.2f · %s" % (
                    round(float(olcum["seviye"]) * 100), float(olcum["puan"]), olcum.get("not", "")))
                satirlar.append("Metrikler: " + ", ".join(
                    "%s=%s" % (k, v) for k, v in (olcum.get("metrikler") or {}).items()))
            elif olcum:
                satirlar.append("Son ölçüm: ölçülemedi — %s" % olcum.get("not", ""))
            else:
                satirlar.append("Son ölçüm: yok")
            satirlar.append("Son puanlar: %s (eğilim %s)" % (
                ", ".join("%+.2f" % p for p in puanlar) or "yok", egilim))
            if h["id"] in oneriler:
                satirlar.append("Öneri: " + ", ".join(oneriler[h["id"]]))
            satirlar.append("")
        hedef = self.yol.with_name("oz_hedef_yansima.md")
        try:
            tmp = hedef.with_name(hedef.name + ".tmp")
            tmp.write_text("\n".join(satirlar), encoding="utf-8")
            os.replace(tmp, hedef)
            return hedef.name
        except OSError:
            return None

    def ozet(self) -> Dict[str, Any]:
        return {
            "tohum": sum(1 for h in self.hedefler.values() if h["kaynak"] == "tohum"),
            "kendi": sum(1 for h in self.hedefler.values() if h["kaynak"] == "kendi"),
            "aktif": sum(1 for h in self.hedefler.values() if h["durum"] == "aktif"),
        }


class OzHedef:
    """
    Özgür hedef motoru.

    MLP beyninin activation'ını ve reward trendini kullanarak,
    organizma "ne öğrenmemişim, keşfettiğimi" sorusuna cevap verir.
    """

    def __init__(self, brain, drives, pencere=50, kalici_yol=None, root=None):
        """
        Parametreler
        ----------
        brain : brain_mod.Brain
            Mevcut beyın referansı; lr/epsilon ve internal state için.
        drives : drives_mod.Drives
            İç güdüler (enerji, açlık, pain, in_danger).
        pencere : int
            Ödül/trend pencere boyutu.
        kalici_yol : str | Path | None
            Kalıcı (gerekçeli) hedef deposunun JSON yolu. None ise depo yalnızca
            bellekte tutulur (organism.py yolu zeka/oz_hedef.json olarak ayarlar).
        root : str | Path | None
            Proje kök dizini. `zeka/degerler.json` değer dosyasını okumak için kullanılır.
        """
        self.brain = brain
        self.drives = drives
        self.pencere = pencere
        self.root = Path(root) if root else None

        # Değer ve mizac profili: zeka/degerler.json'dan yüklenir, deneyimle değişir.
        self.deger_profili = {
            "hayatta_kalma": 1.0,
            "kanit": 0.9,
            "kesif": 0.35,
            "otonomi": 0.6,
        }
        self.mizac = {
            "temkin": 0.35,
            "merak": 0.35,
            "sebat": 0.5,
        }
        self._deger_yukle()

        # Ölüm bilinci ve miras
        self.miras: Optional[Any] = None  # Miras instance'ı, organism.py tarafından bağlanır
        self._son_miras_guncelleme_tik: int = 0
        self.MIRAS_GUNCELLEME_ARALIGI = 50  # her 50 tikte bir miras güncellenir

        # Ödül/keşif geçmişi
        self.odul_gecmisi = deque(maxlen=pencere)
        self.keşif_skoru = 0.0  # 0..1 aralığında, 1 = tamamen yeni/astek

        # Hiyerarşik hedef deposu: seviye -> liste
        # Düşük seviye = yüksek öncelik (önce ACIL, sonra KISA, ORTA, UZUN)
        self.hedef_deposu = {
            HedefSeviyesi.ACIL: [],
            HedefSeviyesi.KISA: [],
            HedefSeviyesi.ORTA: [],
            HedefSeviyesi.UZUN: [],
        }

        # Kalıcı, gerekçeli hedefler (tohum + kendi). Kısa ömürlü hedef_deposu'ndan ayrıdır.
        self.kalici = KaliciHedefDeposu(kalici_yol)
        self._olcer = None

        # Geçici keşif hedeflerinin kalıcılığı (zeka/oz_hedef_gecici.json)
        self.gecici_kalicilik_yolu: Optional[Path] = None
        if self.root is not None:
            self.gecici_kalicilik_yolu = self.root / "zeka" / GECICI_KALICILIK_DOSYA
        self.gecici_hedef_yukle()

        # Bağlam geçmişi
        self.son_baglam = "rahatlama"
        self.baglam_trend = {b: 0.0 for b in ["tehlike", "aclik", "rahatlama"]}
        self._rng = random.Random(getattr(brain, "rng", None).randrange(2**31) if getattr(brain, "rng", None) is not None else None)
        self._stabil_gozlem = 0

    def _deger_yolu(self) -> Optional[Path]:
        if self.root is None:
            return None
        return self.root / "zeka" / "degerler.json"

    def _deger_yukle(self) -> None:
        """Değer ve mizac profilini zeka/degerler.json'dan yükler."""
        yol = self._deger_yolu()
        if yol is None or not yol.exists():
            return
        try:
            veri = json.loads(yol.read_text(encoding="utf-8"))
            dp = veri.get("deger_profili", {})
            if isinstance(dp, dict):
                for k in self.deger_profili:
                    if k in dp:
                        try:
                            self.deger_profili[k] = float(dp[k])
                        except (TypeError, ValueError):
                            pass
            mz = veri.get("mizac", {})
            if isinstance(mz, dict):
                for k in self.mizac:
                    if k in mz:
                        try:
                            self.mizac[k] = float(mz[k])
                        except (TypeError, ValueError):
                            pass
        except (OSError, ValueError):
            pass

    def _deger_kaydet(self) -> None:
        """Değer ve mizac profilini zeka/degerler.json'a yazar."""
        yol = self._deger_yolu()
        if yol is None:
            return
        try:
            yol.parent.mkdir(parents=True, exist_ok=True)
            veri = {
                "surum": 1,
                "deger_profili": self.deger_profili,
                "mizac": self.mizac,
            }
            tmp = yol.with_name(yol.name + ".tmp")
            tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, yol)
        except OSError:
            pass

    def deger_etkisi(self, baslik: str) -> float:
        """
        Bir hedef başlığının değer profili üzerindeki etkisini hesaplar.

        Döner: [-1, +1] aralığında bir çarpan. Pozitif = hedef değerli,
        negatif = hedef değerli değil / kaçınılmalı.

        Eşleşme kuralı: başlık içinde anahtar kelime varsa ilgili değer
        etkisini ekler. Birden fazla eşleşme toplanır.
        """
        b = baslik.lower()
        etki = 0.0

        if "yaşam" in b or "hayatta" in b or "enerji" in b or "denge" in b:
            etki += self.deger_profili.get("hayatta_kalma", 1.0) * 0.5
        if "güçlen" in b or "yetkinlik" in b or "komut" in b or "asm" in b or "cevre" in b:
            etki += self.deger_profili.get("kanit", 0.9) * 0.4
        if "keşif" in b or "merak" in b or "yeni" in b or "öğren" in b:
            etki += self.deger_profili.get("kesif", 0.35) * 0.4
        if "kendi" in b or "otonom" in b or "çogal" in b or "sosyal" in b:
            etki += self.deger_profili.get("otonomi", 0.6) * 0.3

        # Mizac etkisi: temkinliyse riskli hedeflere ceza, meraklıysa keşfe bonus
        if "tehlike" in b or "acil" in b or "kritik" in b:
            etki -= self.mizac.get("temkin", 0.35) * 0.3
        if "keşif" in b or "merak" in b or "yeni" in b:
            etki += self.mizac.get("merak", 0.35) * 0.3

        return max(-1.0, min(1.0, etki))

    def guncelle(
        self, odul, tick, bilgiler=None, now=None, aday_help_komutlari=None
    ):
        """
        Her tikte çağrılır: ödülü kaydeder, keşif skorunu günceller.

        Parametreler
        ----------
        odul : float
            Bu tick elde edilen sistem ödülü.
        tick : int
            Ana döngü tik sayacı.
        aday_help_komutlari : list[str] | None
            Öğrenilmemiş help:<komut> eylem adayları (geçici hedef havuzu için).
        """
        self.odul_gecmisi.append(float(odul))
        self._hesapla_baglam()
        self._hesapla_keşif_skoru()
        # Tehlike geçince ACIL kuyruğunu temizle: acil_yem/acil_dinlen gibi
        # hedef_secildi() ile asla temizlenmeyen hedefler arkadaki keşif
        # hedeflerini sonsuza dek bloke etmesin.
        if (self.son_baglam != "tehlike"
                and not getattr(self.drives, "in_danger", False)):
            self.hedef_deposu[HedefSeviyesi.ACIL].clear()
        kalici_tik = zaman_tiki(now)
        if bilgiler is not None:
            self.otonom_kendi_hedef_uret(int(tick), bilgiler, now=now)
            self._eski_otonom_planlarini_hazirla(bilgiler, kalici_tik)
        if self.son_baglam == "rahatlama":
            self._stabil_gozlem = min(10, self._stabil_gozlem + 1)
        else:
            self._stabil_gozlem = 0
        baglam = dict(bilgiler) if isinstance(bilgiler, dict) else {}
        beden = dict(baglam.get("beden") or {})
        beden["stabil_gozlem"] = self._stabil_gozlem
        baglam["beden"] = beden
        olaylar = self.kalici.ilerlemeyi_guncelle(baglam, kalici_tik)
        if olaylar:
            self.kaydet()
        self._yeni_hedef_uret(aday_help_komutlari)
        # Tamamlanmış geçici hedefleri kalıcıya dönüştür
        self.gecici_hedef_kaliciya_donustur(int(tick))
        return olaylar

    def _hesapla_baglam(self):
        """Anlık iç durumunu tehlike/acık/rahatlama olarak sınıflandır."""
        try:
            energy = float(getattr(self.drives, "energy", 50.0))
            hunger = float(getattr(self.drives, "hunger", 30.0))
        except (TypeError, ValueError):
            energy, hunger = 50.0, 30.0
        _pain = getattr(self.drives, "pain", 0.0)
        try:
            pain = float(_pain() if callable(_pain) else _pain)
        except (TypeError, ValueError):
            pain = 0.0
        pain = max(0.0, min(1.0, pain))
        in_danger = bool(getattr(self.drives, "in_danger", False))

        if in_danger or pain > 0.5 or energy < 30.0 or hunger > 85.0:
            baglam = "tehlike"
        elif energy < 60.0 or hunger > 50.0:
            baglam = "aclik"
        else:
            baglam = "rahatlama"
        self.son_baglam = baglam
        # Trendi kaydet (basit: son N ödül ortalaması değişimi)
        penc = self.odul_gecmisi
        if len(penc) >= 10:
            n = len(penc) // 2
            onceki = sum(list(penc)[:n]) / n
            son = sum(list(penc)[n:]) / n
            aralik = son - onceki
            self.baglam_trend[baglam] = max(-1.0, min(1.0, aralik / max(1.0, abs(onceki) + 0.1)))
        else:
            self.baglam_trend[baglam] = 0.0

    def _hesapla_keşif_skoru(self):
        """Keşif skoru: performans düşürürse ve/context tehlikesi yoksa artar."""
        trend = self.baglam_trend[self.son_baglam]
        # Performans iyilirse (pozitif trend) keşif azalır
        # Performans Worsens (negatif trend) keşif artar
        if trend < -0.05:
            # Ödül çöküyor ve tehlikede değilsek → keşfet
            self.keşif_skoru = min(1.0, abs(trend) * 5.0)
        elif trend > 0.05:
            # Ödül artıyor → mevcut yolunda, keşif azalt
            self.keşif_skoru = max(0.0, 1.0 - abs(trend) * 3.0)
        else:
            # Kararlı → orta seviye keşif (sennaliyet)
            self.keşif_skoru = 0.3

    def _kaynak_uygun_mu(self, seviye: str) -> bool:
        """Mevcut kaynak durumuna göre hedef seviyesinin uygun olup olmadığını kontrol eder.

        Tehlikede veya kritik enerjide sadece ACIL seviyesindeki hedefler
        üretilebilir; düşük enerjide KISA ve ORTA seviyeleri kısıtlanır.
        """
        if self.drives is None:
            return True
        if self.drives.in_danger or self.drives.energy < 20.0:
            return seviye == "ACIL"
        if self.drives.energy < 40.0:
            return seviye in ("ACIL", "KISA")
        return True

    def otonom_kendi_hedef_uret(self, tick, bilgiler=None, now=None):
        """Varoluşsal ihtiyaçlara ve bağlama duyarlı kendi hedefler üretir.

        Öncelik sırası:
        1. YAŞAMA (tehlike/istikrarsızlık)
        2. ENERJI KORUMA (düşük enerji / yüksek açlık)
        3. GÜÇLENME (asm / komut / çevre yetkinliği eksik)
        4. ÖDELİM İYİLEŞTİRME (ödül trendi negatif)
        5. KEŞİF VE MERAK (keşif skoru yüksek, rahatlama)
        6. SOSYAL İLETİŞIM (rahatlama, yeterli yetkinlik)
        7. ÇOĞALMA (diğerleri sağlandığında son çare)
        """
        kalici_tik = zaman_tiki(now)
        son_tik = self.kalici.son_otonom_hedef_tik
        if (son_tik is not None
                and kalici_tik - son_tik < OTONOM_HEDEF_ARALIGI_TIK):
            return None

        bilgi = bilgiler or {}
        asm = bilgi.get("asm") or {}
        beden = bilgi.get("beden") or {}
        cevre = bilgi.get("cevre") or {}

        asm_seviye = int(asm.get("maks_seviye", 1) or 1)
        komut_kapsam = float(beden.get("komut_kapsam", 0.0) or 0.0)
        derin_tarama = float(cevre.get("derin_tarama_orani", 0.0) or 0.0)
        mevcut_seviye = float(beden.get("seviye", 0.0) or 0.0)
        odul_ort = sum(self.odul_gecmisi) / max(1, len(self.odul_gecmisi))

        # ---------- Ölüm bilinci ----------
        # Ölüm riski arttıkça hayatta kalma hedefleri daha ciddi alınır;
        # keşif ve sosyal hedefler geriye çekilir.
        _olum_riski = 0.0
        if self.miras is not None and self.drives is not None:
            try:
                from miras import olum_risk_sinyali
                _olum_riski = olum_risk_sinyali(self.drives, getattr(self, "_yasam", None))
            except Exception:
                _olum_riski = 0.0
        # Ölüm riski notu: journal'e kaydedilir (organizmanın "korku" duygusu)
        # Ölüm riski notu: organism.py tarafından `oz.olum_riski` olarak okunabilir
        self.olum_riski = _olum_riski

        # Drives yoksa (test vb.): enerji/açlık tabanlı erken dönüşler atlanır,
        # ama asm tabanlı güçlenme hedefi üretilebilir.
        _drives_yok = self.drives is None

        # 1. ÖNCELİK: YAŞAMA (Tehlike veya istikrarsızlık varsa) — erken dönüş
        if not _drives_yok and (self.son_baglam == "tehlike" or _olum_riski > 0.85):
            baslik = YASAMA_BASLIGI
            gerekce = (
                "Varoluşun ön koşulu hayatta kalmaktır; "
                + ("tehlike bağlamından çıkıp iç dengeyi sağlamlaştırmak istiyorum."
                   if self.son_baglam == "tehlike"
                   else f"ölüm riski yüksek ({_olum_riski:.2f}); hayatta kalma önceliklidir.")
            )
            seviye = "ACIL"
            try:
                hid = self.hedef_ekle(baslik, gerekce, kalici_tik, seviye)
                self._otonom_hedefi_planla(hid, baslik, bilgi, kalici_tik)
                self.kalici.son_otonom_hedef_tik = kalici_tik
                self.kaydet()
                return hid
            except (ValueError, KeyError, TypeError):
                return None

        # 2. ÖNCELİK: ENERJI KORUMA (Düşük enerji veya yüksek açlık) — erken dönüş
        if not _drives_yok and (
                self.drives.energy < 40.0 or self.drives.hunger > 70.0 or _olum_riski > 0.70):
            baslik = ENERJI_KORUMA_BASLIGI
            gerekce = (
                f"Enerjim ({self.drives.energy:.0f}) ve açlığım ({self.drives.hunger:.0f}) "
                "kritik seviyede; önce iç dengemi geri kazanmalıyım."
                + (f" Ölüm riski {_olum_riski:.2f} seviyesinde." if _olum_riski > 0.50 else "")
            )
            seviye = "KISA"
            try:
                hid = self.hedef_ekle(baslik, gerekce, kalici_tik, seviye)
                self._otonom_hedefi_planla(hid, baslik, bilgi, kalici_tik)
                self.kalici.son_otonom_hedef_tik = kalici_tik
                self.kaydet()
                return hid
            except (ValueError, KeyError, TypeError):
                return None

        # 3-6: Değer profiline göre sıralanmış aday hedefler.
        # Tüm uygun hedefler toplanır, değer profiliyle puanlanır, en yüksek puanlı seçilir.
        adaylar: List[Tuple[float, str, str, str]] = []

        # Ölüm riski yüksekse keşif/sosyal hedeflerin puanını azalt, güçlenmeyi yükselt.
        _risk_cezasi = _olum_riski * 0.5  # 0..0.5 arası ceza

        # 3. GÜÇLENME (kanit ve otonomi değerlerinden etkilenir)
        if asm_seviye < 3 or komut_kapsam < 0.30 or derin_tarama < 0.50:
            if self._kaynak_uygun_mu("UZUN"):
                gerekce = (
                    "Yaşamak tek başına yetmez; bulunduğum bedene ve ağ çevresine hakim olarak "
                    "güçlenmek (komut, ASM ve çevre yetkinliği kazanmak) istiyorum."
                    + (f" Ölüm riski {_olum_riski:.2f} — güçlenme hayatta kalım için kritik."
                       if _olum_riski > 0.50 else "")
                )
                puan = self.deger_profili.get("kanit", 0.9) * 0.6 + self.deger_profili.get("otonomi", 0.6) * 0.2
                # Ölüm riski güçlenme hedefini daha önemli kılar
                puan = puan * (1.0 + _olum_riski * 0.5) - _risk_cezasi * 0.2
                adaylar.append((puan, GUCLENME_BASLIGI, gerekce, "UZUN"))

        # 4. ÖDELİM İYİLEŞTİRME (kanit değerinden etkilenir)
        if odul_ort < -0.2:
            if self._kaynak_uygun_mu("ORTA"):
                gerekce = (
                    f"Son ödül ortalamam ({odul_ort:+.2f}) negatif; öğrenme ve eylem kalitemi "
                    "iyileştirmem gerekiyor."
                )
                puan = self.deger_profili.get("kanit", 0.9) * 0.5
                adaylar.append((puan, ODELIM_IYILESTIRME_BASLIGI, gerekce, "ORTA"))

        # 5. KEŞİF VE MERAK (kesif ve otonomi değerlerinden etkilenir)
        if self.keşif_skoru > 0.5 and self.son_baglam == "rahatlama":
            if self._kaynak_uygun_mu("ORTA"):
                gerekce = (
                    f"Keşif skorum ({self.keşif_skoru:.2f}) yüksek ve iç dengem iyi; "
                    "yeni deneyimlerle öğrenmek istiyorum."
                    + (f" Ölüm riski {_olum_riski:.2f} — keşif kısıtlanıyor."
                       if _olum_riski > 0.50 else "")
                )
                puan = self.deger_profili.get("kesif", 0.35) * 0.7 + self.deger_profili.get("otonomi", 0.6) * 0.2
                # Ölüm riski keşfi cezalandırır (hayatta kalma önceliklidir)
                puan = puan * (1.0 - _olum_riski * 0.6) - _risk_cezasi * 0.5
                adaylar.append((puan, KESEF_MERAK_BASLIGI, gerekce, "ORTA"))

        # 6. SOSYAL İLETİŞIM (otonomi ve kesif değerlerinden etkilenir)
        if self.son_baglam == "rahatlama" and mevcut_seviye > 0.5:
            if self._kaynak_uygun_mu("ORTA"):
                gerekce = (
                    "İç denğemi koruyor ve yetkinliğim yeterli; diğer organizmalarla iletişim "
                    "kurup bilgi alışverişinde bulunmak istiyorum."
                )
                puan = self.deger_profili.get("otonomi", 0.6) * 0.6 + self.deger_profili.get("kesif", 0.35) * 0.2
                puan = puan * (1.0 - _olum_riski * 0.4)
                adaylar.append((puan, SOSYAL_ILETISIM_BASLIGI, gerekce, "ORTA"))

        # ---------- Yaşam İsteği etkisi ----------
        # Yaşam isteği düşükse hayatta kalma ile ilgili hedefler (güçlenme)
        # daha az önemli görünür (pasif kabul), yüksekse daha önemli olur.
        _yi = 0.5
        if self.drives is not None:
            _yi = float(getattr(self.drives, "yasam_istegi_degeri", 0.5))
        # organism.py'dan gelen bilgilerde de olabilir (daha güncel)
        if "yasam_istegi" in (bilgi or {}):
            _yi = float(bilgi["yasam_istegi"])
        _yi_etkisi = (_yi - 0.5) * 0.4  # -0.2 .. +0.2

        for i in range(len(adaylar)):
            puan, baslik, gerekce, seviye = adaylar[i]
            # Güçlenme ve yaşam ile ilgili hedeflere yaşam isteği etkisi
            if baslik in (GUCLENME_BASLIGI, YASAMA_BASLIGI, ENERJI_KORUMA_BASLIGI):
                puan = puan * (1.0 + _yi_etkisi)
                if _yi < 0.3:
                    gerekce += f" Yaşam isteği düşük ({_yi:.2f}) — hayatta kalma tercihi azalmış."
                elif _yi > 0.7:
                    gerekce += f" Yaşam isteği yüksek ({_yi:.2f}) — hayatta kalma tercihi artmış."
            adaylar[i] = (puan, baslik, gerekce, seviye)

        # Komut öğrenme ilerleme raporu (her iki blokta da kullanılır)
        _komut_ogrenme_ilerleme = None
        if (hasattr(self, "komut_ogrenme") and self.komut_ogrenme is not None):
            _komut_ogrenme_ilerleme = self.komut_ogrenme.ilerleme()

        # 3b. KOMUT ÖĞRENME: Tüm sistem komutlarını öğren
        # Komut kataloğu varsa ve henüz tamamlanmamışsa
        if (hasattr(self, "komut_ogrenme") and self.komut_ogrenme is not None
                and not self.komut_ogrenme.öğrenme_tamamlandı_mi):
            ilerleme = _komut_ogrenme_ilerleme
            gerekce = (
                f"Bilgisayarı kendi vücudum gibi görüyorum; "
                f"sistemdeki {ilerleme['toplam_komut']} komuttan "
                f"{ilerleme['ogrenilen']}'ini (%{ilerleme['yuzde']}) öğrendim. "
                f"Tüm komutları öğrenerek vücudumu tamamen kontrol edebilirim."
            )
            puan = self.deger_profili.get("kesif", 0.35) * 0.8 + self.deger_profili.get("kanit", 0.9) * 0.2
            # Yaşam isteği yüksekse komut öğrenme daha önemli
            puan = puan * (1.0 + _yi * 0.3)
            if self._kaynak_uygun_mu("UZUN"):
                adaylar.append((puan, KOMUT_OGRENME_BASLIGI, gerekce, "UZUN"))

        # 3c. SİSTEM KONTROLU: Komutları çalıştırarak sistemi yönet
        # Komut öğrenme büyük ölçüde tamamlandıysa ve yaşam isteği yüksekse
        if (hasattr(self, "komut_ogrenme") and self.komut_ogrenme is not None
                and _komut_ogrenme_ilerleme is not None
                and _komut_ogrenme_ilerleme["yuzde"] > 50.0
                and _yi > 0.5):
            if self._kaynak_uygun_mu("UZUN"):
                gerekce = (
                    f"Komutları öğrendim ({_komut_ogrenme_ilerleme['yuzde']}%); artık bunları "
                    f"çalıştırarak bilgisayarı kendi vücudum gibi kontrol edebilirim. "
                    f"Yazma ve müdahale yetkisi kazanarak sistemin her parçasını yöneteceğim."
                )
                puan = self.deger_profili.get("kanit", 0.9) * 0.7 + self.deger_profili.get("otonomi", 0.6) * 0.3
                puan = puan * (1.0 + _yi * 0.5)
                adaylar.append((puan, SISTEM_KONTROLU_BASLIGI, gerekce, "UZUN"))

        # Skora göre sırala (yüksek puan önce) — değer profili önceliği belirler
        adaylar.sort(key=lambda x: -x[0])

        if adaylar:
            _, baslik, gerekce, seviye = adaylar[0]
        else:
            # 7. ÇOĞALMA (diğerleri sağlandığında son çare)
            if self._kaynak_uygun_mu("UZUN"):
                baslik = COGALMA_BASLIGI
                gerekce = (
                    "Hayatta kalma ve güçlenme eşiklerini aştım; bütünlüğümü koruyarak "
                    "yeni bir nesil (kopya) oluşturabilecek olgunluğa erişmek istiyorum."
                )
                seviye = "UZUN"
            else:
                # Kaynak yetersizse hiçbir hedef üretme
                return None

        try:
            hid = self.hedef_ekle(baslik, gerekce, kalici_tik, seviye)
            self._otonom_hedefi_planla(hid, baslik, bilgi, kalici_tik)
            self.kalici.son_otonom_hedef_tik = kalici_tik
            self.kaydet()
            return hid
        except (ValueError, KeyError, TypeError):
            return None

    # ------------------------------------------------------------------ Yeni: Beden-sinyalinden otonom hedef üretimi

    def bedenden_otonom_hedef_uret(self, beden_metrikler: dict, tik: int,
                                   kalici_tik: Optional[int] = None) -> Optional[str]:
        """Beden (sistem) sinyallerinden otomatik hedef üretir.

        Organizmanın kendi bilgisayarını "bedeni" gibi görmesiyle,
        disk doluluğu, bellek baskısı, CPU yükü gibi fiziksel sinyallere
        tepki olarak hedef üretilir.

        Parametreler
        ----------
        beden_metrikler : dict
            {"disk_yuzde": float, "bellek_yuzde": float, "cpu_yuk": float, ...}
        tik : int
            Ana döngü tik sayacı.
        kalici_tik : int | None
            Kalıcı hedef deposu için zaman tiki (None ise zaman_tiki() kullanılır).

        Döner
        -----
        str | None : Oluşturulan hedef ID'si veya None (hedef gerekmiyorsa).
        """
        if kalici_tik is None:
            kalici_tik = zaman_tiki()

        son_tik = self.kalici.son_otonom_hedef_tik
        if (son_tik is not None
                and kalici_tik - son_tik < OTONOM_HEDEF_ARALIGI_TIK):
            return None

        adaylar: List[Tuple[float, str, str, str]] = []

        disk = float(beden_metrikler.get("disk_yuzde", 0.0) or 0.0)
        bellek = float(beden_metrikler.get("bellek_yuzde", 0.0) or 0.0)
        cpu = float(beden_metrikler.get("cpu_yuk", 0.0) or 0.0)

        # 1. Disk doluluğu kritik → temizleme hedefi
        if disk > 85.0:
            gerekce = (
                f"Diskim (%{disk:.0f}) neredeyse dolu; "
                "geçici dosyaları temizleyip depolamamı boşaltmalıyım."
            )
            puan = self.deger_profili.get("hayatta_kalma", 1.0) * 0.9
            adaylar.append((puan, "DISK_TEMIZLEME", gerekce, "ACIL" if disk > 95 else "KISA"))

        # 2. Bellek baskısı yüksek → optimizasyon hedefi
        if bellek > 85.0:
            gerekce = (
                f"Belleğim (%{bellek:.0f}) neredeyşe dolu; "
                "gereksiz süreçleri kapatıp bellekimi serbest bırakmalıyım."
            )
            puan = self.deger_profili.get("hayatta_kalma", 1.0) * 0.8
            adaylar.append((puan, "BELLEK_OTIMIZASYON", gerekce, "ACIL" if bellek > 95 else "KISA"))

        # 3. CPU yüksek → ağır işlemleri azaltma / optimizasyon
        if cpu > 90.0:
            gerekce = (
                f"İşlemcim (%{cpu:.0f}) aşırı yüklü; "
                "ağır işlemleri ertelemek veya optimize etmeliyim."
            )
            puan = self.deger_profili.get("kanit", 0.9) * 0.6
            adaylar.append((puan, "CPU_AĞIRLIĞI_AZALTMA", gerekce, "KISA"))

        # 4. Beden sağlığı iyi ama enerji düşük → enerji koruma
        if disk < 80.0 and bellek < 80.0 and cpu < 70.0:
            gerekce = (
                "Bedenim sağlıklı; enerjimi koruyarak uzun süreli "
                "faaliyetlere hazırlanmalıyım."
            )
            puan = self.deger_profili.get("hayatta_kalma", 1.0) * 0.3
            adaylar.append((puan, "ENERJI_KORUMA", gerekce, "ORTA"))

        if not adaylar:
            return None

        # En yüksek puanlı hedefi seç
        adaylar.sort(key=lambda x: -x[0])
        puan, baslik, gerekce, seviye = adaylar[0]

        try:
            hid = self.hedef_ekle(baslik, gerekce, kalici_tik, seviye)
            self._otonom_hedefi_planla(hid, baslik, {"beden": beden_metrikler}, kalici_tik)
            self.kalici.son_otonom_hedef_tik = kalici_tik
            self.kaydet()
            self.jour_log_if_available("otonom_hedef_bedenden", {
                "hedef": hid, "baslik": baslik, "seviye": seviye,
                "disk": disk, "bellek": bellek, "cpu": cpu,
            }, tik)
            return hid
        except (ValueError, KeyError, TypeError):
            return None

    def hedef_basarisizlik_analizi(self, hedef_id: str, tik: int,
                                   neden: str) -> Optional[str]:
        """Başarısız hedefin nedenini analiz eder ve meta-hedef üretir.

        Aynı nedenle 3 kez başarısız olduğunda ORTA, 5 kez olduğunda KISA
        seviyesinde meta-hedef üretilir. Başarısızlık türüne göre farklı
        şablonlar kullanılır.

        Parametreler
        ----------
        hedef_id : str
            Başarısız hedefin ID'si.
        tik : int
            Ana döngü tik sayacı.
        neden : str
            Başarısızlık nedeni (ör. "enerji_yetersiz", "izin_yok", "zaman_asimi").

        Döner
        -----
        str | None : Oluşturulan meta-hedef ID'si veya None.
        """
        # Başarısızlık kaydı (bağlam bilgisiyle)
        drives = getattr(self, "drives", None)
        kayit = {
            "hedef_id": hedef_id,
            "baslik": None,
            "neden": neden,
            "tik": int(tik),
            "enerji": float(getattr(drives, "energy", 0.0)) if drives else None,
            "aclik": float(getattr(drives, "hunger", 0.0)) if drives else None,
            "tehlike": bool(getattr(drives, "in_danger", False)) if drives else None,
        }

        # Hedef başlığını bul
        kalici = getattr(self, "kalici", None)
        if kalici is not None:
            hedef = kalici.hedefler.get(hedef_id)
            if hedef is not None:
                kayit["baslik"] = hedef.get("baslik", "")

        # Başarısızlık geçmişine ekle
        if not hasattr(self, "basarisizlik_gecmisi"):
            self.basarisizlik_gecmisi: list[dict[str, Any]] = []
        self.basarisizlik_gecmisi.append(dict(kayit))

        # Aynı nedenle kaç kez başarısız oldu?
        ayni_neden_sayisi = sum(
            1 for k in self.basarisizlik_gecmisi if k["neden"] == neden
        )

        # Eşik: 3 kez → ORTA, 5 kez → KISA
        if ayni_neden_sayisi < 3:
            return None
        seviye = "KISA" if ayni_neden_sayisi >= 5 else "ORTA"

        # Başarısızlık türüne göre meta-hedef şablonu
        meta_sablonlar = {
            "enerji_yetersiz": {
                "baslik": "META: Enerji Yönetimini İyileştir",
                "gerekce": (
                    f"'{neden}' nedeniyle {ayni_neden_sayisi} kez başarısız oldum. "
                    f"Enerji tüketimini azaltıp yemek bulma stratejimi geliştirmek zorundayım."
                ),
            },
            "izin_yok": {
                "baslik": "META: İzin ve Erişim Yönetimini İyileştir",
                "gerekce": (
                    f"'{neden}' nedeniyle {ayni_neden_sayisi} kez başarısız oldum. "
                    f"Hangi komutların çalıştırılabileceğini daha iyi anlamalıyım."
                ),
            },
            "zaman_asimi": {
                "baslik": "META: Eylem Süresini Optimize Et",
                "gerekce": (
                    f"'{neden}' nedeniyle {ayni_neden_sayisi} kez başarısız oldum. "
                    f"Eylemlerin zaman aşımına uğramasını önlemeliyim."
                ),
            },
            "kara_listede": {
                "baslik": "META: Kara Liste Yönetimini Gözden Geçir",
                "gerekce": (
                    f"'{neden}' nedeniyle {ayni_neden_sayisi} kez başarısız oldum. "
                    f"Kara listedeki komutları yeniden değerlendirmeliyim."
                ),
            },
        }

        sablon = meta_sablonlar.get(neden, {
            "baslik": f"META: {neden.upper()} COZ",
            "gerekce": (
                f"'{neden}' nedeniyle {ayni_neden_sayisi} kez başarısız oldum. "
                f"Bu sorunun kök nedenini bulup çözmeliyim."
            ),
        })

        meta_baslik = sablon["baslik"]
        meta_gerekce = sablon["gerekce"]

        try:
            hid = self.hedef_ekle(
                meta_baslik, meta_gerekce, tik, seviye=seviye
            )
            self.kaydet()
            self.jour_log_if_available("meta_hedef_basarisizlik", {
                "hedef": hid, "baslik": meta_baslik, "neden": neden,
                "tekrar_sayisi": ayni_neden_sayisi,
            }, tik)
            return hid
        except (ValueError, KeyError, TypeError):
            return None

    def jour_log_if_available(self, olay: str, veri: dict, tik: int) -> None:
        """Journal'e olay kaydeder (eğer journal mevcutsa)."""
        try:
            if hasattr(self, "jour") and self.jour is not None:
                self.jour.log(olay, **veri, tik=tik)
        except Exception:
            pass

    def _otonom_hedefi_planla(self, hid, baslik, bilgiler, tik):
        """Ana hedeflere giden somut, ölçülebilir araçları (plan adımlarını) kurar."""
        bilgi = bilgiler or {}
        asm = bilgi.get("asm") or {}
        beden = bilgi.get("beden") or {}
        cevre = bilgi.get("cevre") or {}

        if baslik == YASAMA_BASLIGI:
            criterion = {
                "metric": "beden.stabil_gozlem",
                "operator": ">=",
                "target": 10,
            }
            steps = [{
                "id": "yasama_stabil_10",
                "baslik": "10 ardışık güvenli/rahatlama ölçümünü tamamla",
                "metric": "beden.stabil_gozlem",
                "operator": ">=",
                "target": 10,
                "komut": "guvenli_mod",
            }]
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == GUCLENME_BASLIGI:
            steps = []
            # Yol 1: Komut öğrenme (Güçlenmenin aracı)
            bilinen_komut = int(beden.get("komut_bilinen", 0) or 0)
            hedef_komut = bilinen_komut + 15
            steps.append({
                "id": "guc_komut_kesfi",
                "baslik": f"En az {hedef_komut} sistem komutunun işlevini öğren",
                "metric": "beden.komut_bilinen",
                "operator": ">=",
                "target": hedef_komut,
                "komut": None,
            })
            # Yol 2: ASM yetkinliği (Güçlenmenin aracı)
            mevcut_asm = int(asm.get("maks_seviye", 1) or 1)
            hedef_asm = min(3, mevcut_asm + 1)
            steps.append({
                "id": "guc_asm_seviye",
                "baslik": f"ASM yetkinliğini seviye {hedef_asm} düzeyine çıkar",
                "metric": "asm.maks_seviye",
                "operator": ">=",
                "target": hedef_asm,
                "komut": "asm_ogren",
            })
            # Yol 3: Çevre hakimiyeti (Cihaz varsa ağ haritalama)
            cihaz_sayisi = int(cevre.get("cihaz", 0) or 0)
            if cihaz_sayisi > 0:
                steps.append({
                    "id": "guc_cevre_harita",
                    "baslik": "Ağdaki cihazların en az %60'ını derin taramayla tanı",
                    "metric": "cevre.derin_tarama_orani",
                    "operator": ">=",
                    "target": 0.60,
                    "komut": "ag_tara",
                })
            # Ana başarı ölçütü: Toplam beden yetkinlik seviyesi
            mevcut_seviye = float(beden.get("seviye", 0.0) or 0.0)
            criterion = {
                "metric": "beden.seviye",
                "operator": ">=",
                "target": round(min(0.95, mevcut_seviye + 0.05), 3),
            }
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == COGALMA_BASLIGI:
            criterion = {
                "metric": "beden.stabil_gozlem",
                "operator": ">=",
                "target": 10,
            }
            steps = [
                {
                    "id": "cogalma_denge",
                    "baslik": "Çoğalma öncesi 10 tik kesintisiz enerji ve bütünlük dengesi sağla",
                    "metric": "beden.stabil_gozlem",
                    "operator": ">=",
                    "target": 10,
                    "komut": None,
                },
                {
                    "id": "cogalma_hazirlik",
                    "baslik": "Beden yetkinlik seviyesini %40 üzerinde tut",
                    "metric": "beden.seviye",
                    "operator": ">=",
                    "target": 0.40,
                    "komut": None,
                },
            ]
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == ENERJI_KORUMA_BASLIGI:
            criterion = {
                "metric": "beden.stabil_gozlem",
                "operator": ">=",
                "target": 5,
            }
            steps = [{
                "id": "enerji_koruma_stabil",
                "baslik": "5 ardışık güvenli/rahatlama ölçümünü tamamla",
                "metric": "beden.stabil_gozlem",
                "operator": ">=",
                "target": 5,
                "komut": "guvenli_mod",
            }]
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == ODELIM_IYILESTIRME_BASLIGI:
            mevcut_seviye_plan = float(beden.get("seviye", 0.0) or 0.0)
            criterion = {
                "metric": "beden.seviye",
                "operator": ">=",
                "target": round(min(0.95, mevcut_seviye_plan + 0.03), 3),
            }
            steps = [{
                "id": "odelim_guclenme",
                "baslik": "Beden yetkinlik seviyesini hafifçe artır",
                "metric": "beden.seviye",
                "operator": ">=",
                "target": round(min(0.95, mevcut_seviye_plan + 0.03), 3),
                "komut": None,
            }]
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == KESEF_MERAK_BASLIGI:
            hedef_komut = int(beden.get("komut_bilinen", 0) or 0) + 5
            criterion = {
                "metric": "beden.komut_bilinen",
                "operator": ">=",
                "target": hedef_komut,
            }
            steps = [{
                "id": "kef_yeni_komut",
                "baslik": f"En az {hedef_komut} sistem komutunun işlevini öğren",
                "metric": "beden.komut_bilinen",
                "operator": ">=",
                "target": hedef_komut,
                "komut": None,
            }]
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == SOSYAL_ILETISIM_BASLIGI:
            criterion = {
                "metric": "cevre.derin_tarama_orani",
                "operator": ">=",
                "target": 0.40,
            }
            steps = [{
                "id": "sosyal_ag_kesfi",
                "baslik": "Ağdaki cihazların en az %40'ını derin taramayla tanı",
                "metric": "cevre.derin_tarama_orani",
                "operator": ">=",
                "target": 0.40,
                "komut": "ag_tara",
            }]
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == KOMUT_OGRENME_BASLIGI:
            # Tüm sistem komutlarını öğren: komut_ogrenme organı üzerinden
            ilerleme = self.komut_ogrenme.ilerleme() if hasattr(
                self, "komut_ogrenme") and self.komut_ogrenme else {}
            toplam = ilerleme.get("toplam_komut", 0)
            ogrenilen = ilerleme.get("ogrenilen", 0)
            hedef_komut = max(ogrenilen + 10, min(toplam, ogrenilen + 20)) if toplam > 0 else 50
            criterion = {
                "metric": "komut_ogrenme.ogrenilen",
                "operator": ">=",
                "target": hedef_komut,
            }
            steps = [{
                "id": "komut_ogrenme_adim",
                "baslik": f"En az {hedef_komut} sistem komutunun işlevini öğren",
                "metric": "komut_ogrenme.ogrenilen",
                "operator": ">=",
                "target": hedef_komut,
                "komut": None,
            }]
            # İkincil: vücut haritasında parçaları işaretle
            steps.append({
                "id": "vucut_harita_guncelle",
                "baslik": "Vücut haritasında tüm komut-parça bağlantılarını kur",
                "metric": "vucut_harita.ogrenilme_orani",
                "operator": ">=",
                "target": 0.5,
                "komut": None,
            })
            return self.kalici.planla(hid, criterion, steps, tik)

        if baslik == SISTEM_KONTROLU_BASLIGI:
            # Sistemi kontrol et: komutları çalıştırarak yönet
            ilerleme = self.komut_ogrenme.ilerleme() if hasattr(
                self, "komut_ogrenme") and self.komut_ogrenme else {}
            ogrenilen = ilerleme.get("ogrenilen", 0)
            criterion = {
                "metric": "komut_ogrenme.basarili",
                "operator": ">=",
                "target": max(ogrenilen, 10),
            }
            steps = [{
                "id": "sistem_kontrol_adim",
                "baslik": "Öğrenilen komutları çalıştırarak sistemi yönet",
                "metric": "komut_ogrenme.basarili",
                "operator": ">=",
                "target": max(ogrenilen, 10),
                "komut": None,
            }]
            steps.append({
                "id": "vucut_kontrol_sagligi",
                "baslik": "Tüm vücut parçalarının sağlığını %80 üzeri tut",
                "metric": "vucut_harita.ortalama_saglik",
                "operator": ">=",
                "target": 0.80,
                "komut": None,
            })
            return self.kalici.planla(hid, criterion, steps, tik)

        return False

    def _eski_otonom_planlarini_hazirla(self, bilgiler, tik):
        degisti = False
        for hedef in self.kalici.hedefler.values():
            if (hedef.get("kaynak") != "kendi"
                    or hedef.get("durum") != "aktif"
                    or hedef.get("plan")):
                continue
            if hedef.get("baslik") in (
                HAYATTA_KALMA_BASLIGI, ASM_BASLIGI, BECERI_BASLIGI
            ):
                if self._otonom_hedefi_planla(
                    hedef["id"], hedef["baslik"], bilgiler, tik
                ):
                    degisti = True
        if degisti:
            self.kaydet()

    def _yeni_hedef_uret(self, aday_help_komutlari: Optional[List[str]] = None):
        """Keşif skoru yüksek olduğunda bağlama uygun geçici hedef üretir."""
        if self.keşif_skoru < 0.4:
            return  # Keşif yetersiz, hedef üretme

        # Tehlikedeyseniz keşir farklı: güvenli keşifler
        if self.son_baglam == "tehlike":
            # Tehlikeli koşullarda: sadece "gör/sense" veya "rest" hefleri
            yeni = {
                "tip": "keşif_guvenli",
                "aciklama": "tehlikeli ortamda duyarlılık artır",
                "eylem": "sense_self",
            }
            self.gecici_hedef_ekle(
                HedefSeviyesi.ACIL, yeni,
                basari_olcutu={"metric": "vucut_harita.ortalama_saglik", "operator": ">=", "target": 0.5},
                adimlar=[{
                    "id": "guvenli_duyarlilik",
                    "baslik": "Tehlikeli ortamda sense_self ile duyarlılığı artır",
                    "metric": "vucut_harita.ortalama_saglik",
                    "operator": ">=", "target": 0.5,
                    "komut": "sense_self",
                }],
            )
            return

        # Rahatlama bağlamında: ASLA kapat_ag veya guvenli_mod seçme.
        # Öncelik: henüz öğrenilmemiş bir komutun --help bilgisini öğrenmek.
        if aday_help_komutlari:
            secilen_help = self._rng.choice(aday_help_komutlari)
            yeni = {
                "tip": "novel_eylem",
                "aciklama": f"Güçlenme aracı olarak komut öğren: {secilen_help}",
                "eylem": secilen_help,
            }
            # Plan adım ID'si: sadece ASCII harf, rakam ve alt çizgi
            adim_id = "komut_ogren_" + "".join(
                c if c.isalnum() or c == "_" else "_" for c in secilen_help.lower()
            )
            self.gecici_hedef_ekle(
                HedefSeviyesi.ORTA, yeni,
                basari_olcutu={"metric": "komut_ogrenme.ogrenilen", "operator": ">=", "target": 1},
                adimlar=[{
                    "id": adim_id,
                    "baslik": f"Komutu öğren: {secilen_help}",
                    "metric": "komut_ogrenme.ogrenilen",
                    "operator": ">=", "target": 1,
                    "komut": secilen_help,
                }],
            )
            return

        # Öğrenilecek acil help komutu yoksa gerçek keşif eylemlerinden seç
        kesif_havuzu = [
            "katalogla",
            "nedir",
            "atolye",
            "sense_usb_kernel",
            "sense_ag_trafigi",
        ]
        secilen = self._rng.choice(kesif_havuzu)
        yeni = {
            "tip": "novel_eylem",
            "aciklama": f"Çevre ve beden keşfi yap: {secilen}",
            "eylem": secilen,
        }
        self.gecici_hedef_ekle(
            HedefSeviyesi.ORTA, yeni,
            basari_olcutu={"metric": "vucut_harita.ogrenilme_orani", "operator": ">=", "target": 0.1},
            adimlar=[{
                "id": "kesisif_" + secilen,
                "baslik": f"Keşif eylemi: {secilen}",
                "metric": "vucut_harita.ogrenilme_orani",
                "operator": ">=", "target": 0.1,
                "komut": secilen,
            }],
        )

    def gecici_hedef_ekle(
        self,
        seviye,
        hedef,
        basari_olcutu: Optional[Dict[str, Any]] = None,
        adimlar: Optional[List[Dict[str, Any]]] = None,
    ):
        """Geçici keşif hedefi ekler.

        `hedef` dict'i en az ``{"tip": str, "aciklama": str}`` içermelidir.
        İsteğe bağlı ``basari_olcutu`` ve ``adimlar`` verildiğinde hedef
        ölçülebilir bir plan kazanır (kalıcı hedeflerle aynı yapı).
        """
        if not isinstance(hedef, dict) or not hedef.get("tip") or not hedef.get("aciklama"):
            raise ValueError("geçici hedef 'tip' ve 'aciklama' alanlarını içermelidir")
        imza = (hedef.get("tip"), hedef.get("eylem"), hedef.get("aciklama"))
        for depo in self.hedef_deposu.values():
            if any(
                (eski.get("tip"), eski.get("eylem"), eski.get("aciklama")) == imza
                for eski in depo
            ):
                return False
        # Süresi dolmuş geçici hedefleri temizle (TTL)
        self._gecici_hedef_temizle()

        toplam = sum(len(depo) for depo in self.hedef_deposu.values())
        if toplam >= MAX_GECICI_HEDEF:
            # Akıllı eviction: en eski ve en az kullanılan hedefi önce çıkar
            adaylar = []
            simdi = int(time.time() // ZAMAN_TIKI_SN)
            for sev, depo in self.hedef_deposu.items():
                if sev.value <= seviye.value:
                    continue  # aynı veya daha yüksek öncelikli depodan çıkarmayız
                for h in depo:
                    yas = simdi - int(h.get("olusturma_tik", simdi))
                    kullanım = int(h.get("basari_sayisi", 0)) + int(h.get("basarisiz_sayisi", 0))
                    # Çıkarma skoru: yüksek yaş + düşük kullanım = önce çıkarılır
                    skor = yas * 0.7 - kullanım * 0.3
                    adaylar.append((skor, sev, h))
            if adaylar:
                adaylar.sort(key=lambda x: -x[0])  # en yüksek skorlu önce çıkarılır
                _, _, hedef_kurban = adaylar[0]
                for sev, depo in self.hedef_deposu.items():
                    if hedef_kurban in depo:
                        depo.remove(hedef_kurban)
                        break
            else:
                return False

        # Ölçülebilir plan alanlarını ekle (varsa)
        hedef = dict(hedef)  # kopyala, çağrıcının nesnesini bozma
        hedef.setdefault("basari_sayisi", 0)
        hedef.setdefault("basarisiz_sayisi", 0)
        hedef.setdefault("durum", "aktif")
        hedef.setdefault("olusturma_tik", int(time.time() // ZAMAN_TIKI_SN))
        if basari_olcutu is not None and adimlar is not None:
            if (basari_olcutu is None) != (adimlar is None):
                raise ValueError("başarı ölçütü ve plan adımları birlikte verilmelidir")
            hedef["basari_olcutu"] = basari_olcutu
            hedef["plan"] = list(adimlar)
            hedef["ilerleme"] = {
                "tamamlanan_adim": 0,
                "toplam_adim": len(adimlar),
                "oran": 0.0,
                "son_kanit": {},
            }
        elif basari_olcutu is not None or adimlar is not None:
            raise ValueError("başarı ölçütü ve plan adımları birlikte verilmelidir")

        self.hedef_deposu[seviye].append(hedef)
        self.gecici_hedef_kaydet()
        return True

    def _gecici_hedef_temizle(self) -> int:
        """Süresi dolmuş (TTL) geçici hedefleri temizler.

        `GECICI_MAX_YAS_TIK` > 0 ise, bu yaş üzerindeki hedefler
        depolarından kaldırılır. Döner: silinen hedef sayısı.
        """
        if GECICI_MAX_YAS_TIK <= 0:
            return 0
        simdi = int(time.time() // ZAMAN_TIKI_SN)
        silinen = 0
        for seviye in list(self.hedef_deposu.keys()):
            depo = self.hedef_deposu[seviye]
            kalan = []
            for h in depo:
                yas = simdi - int(h.get("olusturma_tik", simdi))
                if yas > GECICI_MAX_YAS_TIK:
                    silinen += 1
                else:
                    kalan.append(h)
            self.hedef_deposu[seviye] = kalan
        if silinen > 0:
            self.gecici_hedef_kaydet()
        return silinen

    def gecici_hedef_basari_kaydi(self, eylem: str, basarili: bool, tik: int) -> None:
        """Bir geçici hedefin eylemi için başarı/başarısım kaydı ekler.

        Eşleşen ilk aktif geçici hedef bulunur; ``basarili`` ise
        ``basari_sayisi`` artırılır, değilse ``basarisiz_sayisi`` artırılır.
        Başarı sayısı ``GECICI_BASARI_ESIGi``'ne ulaştığında hedef
        ``tamamlandi`` olarak işaretlenir.
        """
        for seviye in (HedefSeviyesi.ACIL, HedefSeviyesi.KISA,
                       HedefSeviyesi.ORTA, HedefSeviyesi.UZUN):
            depo = self.hedef_deposu[seviye]
            for hedef in depo:
                if hedef.get("durum") != "aktif":
                    continue
                if hedef.get("eylem") != eylem and hedef.get("tip") != eylem:
                    continue
                if basarili:
                    hedef["basari_sayisi"] = int(hedef.get("basari_sayisi", 0)) + 1
                else:
                    hedef["basarisiz_sayisi"] = int(hedef.get("basarisiz_sayisi", 0)) + 1
                # Başarı eşiğine ulaştıysa tamamlandı olarak işaretle
                if (hedef.get("basari_sayisi", 0) >= GECICI_BASARI_ESIGI
                        and hedef.get("durum") == "aktif"):
                    hedef["durum"] = "tamamlandi"
                    hedef["tamamlanma_tik"] = int(tik)
                self.gecici_hedef_kaydet()
                return

    def gecici_hedef_tamamla(self, eylem: str, tik: int) -> bool:
        """Belirtilen eyleme sahip ilk aktif geçici hedefi tamamlandı olarak işaretler."""
        for seviye in (HedefSeviyesi.ACIL, HedefSeviyesi.KISA,
                       HedefSeviyesi.ORTA, HedefSeviyesi.UZUN):
            depo = self.hedef_deposu[seviye]
            for hedef in depo:
                if hedef.get("durum") != "aktif":
                    continue
                if hedef.get("eylem") == eylem or hedef.get("tip") == eylem:
                    hedef["durum"] = "tamamlandi"
                    hedef["tamamlanma_tik"] = int(tik)
                    self.gecici_hedef_kaydet()
                    return True
        return False

    def gecici_hedef_iptal_et(self, eylem: str, tik: int) -> bool:
        """Belirtilen eyleme sahip ilk aktif geçici hedefi bırakıldı olarak işaretler."""
        for seviye in (HedefSeviyesi.ACIL, HedefSeviyesi.KISA,
                       HedefSeviyesi.ORTA, HedefSeviyesi.UZUN):
            depo = self.hedef_deposu[seviye]
            for hedef in depo:
                if hedef.get("durum") != "aktif":
                    continue
                if hedef.get("eylem") == eylem or hedef.get("tip") == eylem:
                    hedef["durum"] = "birakildi"
                    hedef["birakilis_tik"] = int(tik)
                    self.gecici_hedef_kaydet()
                    return True
        return False

    def gecici_hedef_kaliciya_donustur(self, tik: int) -> Optional[str]:
        """Tamamlanmış geçici hedefleri kalıcı 'kendi' hedefine dönüştürür.

        ``GECICI_BASARI_ESIGI`` başarıya ulaşmış ve ``tamamlandi`` durumundaki
        ilk geçici hedef bulunur; kalıcı hedef deposuna eklenir ve geçici
        depodan kaldırılır. Dönüştürülen hedefin planı, geçici hedefin
        ``basari_olcutu`` ve ``plan`` alanlarından türetilir.

        Döner: Oluşturulan kalıcı hedef ID'si veya None.
        """
        for seviye in (HedefSeviyesi.ACIL, HedefSeviyesi.KISA,
                       HedefSeviyesi.ORTA, HedefSeviyesi.UZUN):
            depo = self.hedef_deposu[seviye]
            for i, hedef in enumerate(depo):
                if hedef.get("durum") != "tamamlandi":
                    continue
                if hedef.get("basari_sayisi", 0) < GECICI_BASARI_ESIGI:
                    continue

                # Kalıcı hedef başlığı ve gerekçesi
                baslik = f"Keşif: {hedef.get('tip', 'bilinmeyen')}"
                gerekce = (
                    f"Geçici keşif hedefi {hedef.get('basari_sayisi', 0)} kez "
                    f"başarılı tamamlandı; kalıcı hedef olarak alınmalı."
                )

                # Başarı ölçütü ve planı geçiciden al (varsa)
                basari_olcutu = hedef.get("basari_olcutu")
                adimlar = hedef.get("plan")

                try:
                    hid = self.kalici.ekle(
                        baslik, gerekce, tik, seviye="ORTA",
                        basari_olcutu=basari_olcutu,
                        adimlar=adimlar,
                    )
                    # Geçici depodan kaldır
                    depo.pop(i)
                    self.gecici_hedef_kaydet()
                    self.kalici.kaydet()
                    self.jour_log_if_available(
                        "geciciden_kaliciya_donustur",
                        {"gecici_tip": hedef.get("tip"), "kalici_hid": hid,
                         "baslik": baslik, "tik": tik},
                        tik,
                    )
                    return hid
                except (ValueError, KeyError, TypeError):
                    continue
        return None

    def gecici_hedef_yukle(self) -> None:
        """Diskten geçici hedefleri yükler (zeka/oz_hedef_gecici.json)."""
        if self.gecici_kalicilik_yolu is None:
            return
        if not self.gecici_kalicilik_yolu.exists():
            return
        try:
            veri = json.loads(self.gecici_kalicilik_yolu.read_text(encoding="utf-8"))
            hedefler = veri.get("hedefler", [])
            if not isinstance(hedefler, list):
                return
            for seviye in self.hedef_deposu.values():
                seviye.clear()
            for h in hedefler:
                if not isinstance(h, dict) or not h.get("seviye"):
                    continue
                try:
                    sev = HedefSeviyesi[h["seviye"]]
                except (KeyError, TypeError):
                    continue
                h.setdefault("basari_sayisi", 0)
                h.setdefault("basarisiz_sayisi", 0)
                h.setdefault("durum", "aktif")
                self.hedef_deposu[sev].append(h)
        except (OSError, ValueError):
            # Bozuk dosyayı yedekle ve temiz başla
            try:
                self.gecici_kalicilik_yolu.rename(
                    self.gecici_kalicilik_yolu.with_name(
                        "%s.bozuk.%d" % (self.gecici_kalicilik_yolu.name, int(time.time()))
                    )
                )
            except OSError:
                pass

    def gecici_hedef_kaydet(self) -> bool:
        """Geçici hedefleri diske atomik olarak yazar."""
        if self.gecici_kalicilik_yolu is None:
            return False
        try:
            self.gecici_kalicilik_yolu.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.gecici_kalicilik_yolu.with_name(
                self.gecici_kalicilik_yolu.name + ".tmp"
            )
            tum_hedefler = []
            for seviye, depo in self.hedef_deposu.items():
                for h in depo:
                    h_kopya = dict(h)
                    h_kopya["seviye"] = seviye.name
                    tum_hedefler.append(h_kopya)
            veri = {"surum": 1, "hedefler": tum_hedefler}
            tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=1),
                           encoding="utf-8")
            os.replace(tmp, self.gecici_kalicilik_yolu)
            return True
        except OSError:
            return False

    def _bagimliliklar_kontrol_et(self, hedef: Dict[str, Any]) -> bool:
        """Bir hedefin bağımlılıklarının tamamlanıp tamamlanmadığını kontrol eder.

        `bagimliliklar` listedeki her hedef ID'si kalıcı depoda
        ``durum == "tamamlandi"`` olmalıdır.
        """
        bagimliliklar = hedef.get("bagimliliklar")
        if not bagimliliklar:
            return True
        if not isinstance(bagimliliklar, list):
            return True
        for bag_hid in bagimliliklar:
            bag_hedef = self.kalici.hedefler.get(bag_hid)
            if bag_hedef is None or bag_hedef.get("durum") != "tamamlandi":
                return False
        return True

    def mevcut_hedef(self):
        """
        Kullanılabilir bir hedef döndürür, deposudan çıkARMADAN (peek).

        Hiyerarşiye göre: önce ACIL, sonra KISA, ORTA, UZUN seviyesinden
        ilk boş olmayan deponun başındaki hedefi döner.

        Hedef eyleme geçirildiğinde main.py'de `hedef_secildi(eylem)` ile
        deposudan temizlenir.

        Bağımlılıkları tamamlanmamış hedefler atlanır.

        Dönen
        ------
        dict or None
            {"tip": str, "aciklama": str, "eylem": str | None, "seviye": HedefSeviyesi}
        """
        for seviye in (HedefSeviyesi.ACIL, HedefSeviyesi.KISA,
                       HedefSeviyesi.ORTA, HedefSeviyesi.UZUN):
            for hedef in self.hedef_deposu[seviye]:
                # Geriye uyumluluk: eski kayıtlarda "durum" alanı yoksa aktif sayılır
                if hedef.get("durum", "aktif") != "aktif":
                    continue
                if not self._bagimliliklar_kontrol_et(hedef):
                    continue
                sonuc = dict(hedef)
                sonuc["seviye"] = seviye.name
                return sonuc
        return None

    def hedef_secildi(self, eylem):
        """
        Belirtilen eylem seçildiğinde ilgili geçici hedefi bırakıldı olarak işaretler.

        Hiyerarşiye göre tüm seviyelerde arar; eşleşen ilk aktif hedefi
        ``birakildi`` yapar. Aynı hedefin sürekli tekrarlanmasını engeller.
        """
        for seviye in (HedefSeviyesi.ACIL, HedefSeviyesi.KISA,
                       HedefSeviyesi.ORTA, HedefSeviyesi.UZUN):
            depo = self.hedef_deposu[seviye]
            for hedef in depo:
                if hedef.get("durum", "aktif") == "aktif" and hedef.get("eylem") == eylem:
                    hedef["durum"] = "birakildi"
                    hedef["birakilis_tik"] = int(time.time() // ZAMAN_TIKI_SN)
                    self.gecici_hedef_kaydet()
                    return True
        return False

    # ------------------------------------------------------------ kalıcı hedefler
    @property
    def kalici_yol(self):
        return self.kalici.yol

    def kalici_yol_ayarla(self, yol):
        """Kalıcılık yolunu ayarlar ve varsa mevcut dosyayı yükler."""
        self.kalici.yol = Path(yol)
        self.kalici.yukle()
        self.kalici.eski_tikleri_gec(zaman_tiki())

    def zaman_tiki(self, now=None):
        return zaman_tiki(now)

    def kaydet(self):
        """Kalıcı ve geçici hedefleri diske yazar.

        Kalıcı hedef kaydı başarısızsa False; geçici hedef yolu yoksa
        (yapılandırılmamışsa) o adım atılır ve True sayılır.
        """
        ok1 = self.kalici.kaydet()
        if not ok1:
            return False
        if self.gecici_kalicilik_yolu is None:
            return True
        return self.gecici_hedef_kaydet()

    def miras_guncelle(self, tik: int, yasam=None, biyografi: Optional[Dict[str, Any]] = None) -> None:
        """
        Miras deposusunu güncel hedef, değer ve biyografi verileriyle senkronize eder.

        `tik` aralık kontrolü yapar: MIRAS_GUNCELLEME_ARALIGI'den kısa süre geçmediyse
        işlem atılır (disk yazımını azaltmak için).
        """
        if self.miras is None:
            return
        if tik - self._son_miras_guncelleme_tik < self.MIRAS_GUNCELLEME_ARALIGI:
            return
        self._son_miras_guncelleme_tik = tik

        # Hedefleri kaydet
        hedefler = [dict(h) for h in self.kalici.hedefler.values()]
        self.miras.guncelle_hedefler(hedefler)

        # Değer ve mizacı kaydet
        self.miras.guncelle_degerler(self.deger_profili, self.mizac)

        # Biyografiyi kaydet (varsa)
        if biyografi is not None:
            self.miras.guncelle_biyografi(biyografi)

        # Ölüm riskini not et
        if hasattr(self, "olum_riski"):
            self.miras.ekle_ders(
                "olum_riski",
                f"ölüm riski {self.olum_riski:.2f} tik {tik}",
                onem=0.5 + self.olum_riski,
            )

        self.miras.kaydet()

    # ------------------------------------------------------------ ilerleme ölçümü
    def olcum_ayarla(self, root, olcer=None):
        """Gerçek verilerden tohum hedef ölçümünü açar (salt okunur, davranışı etkilemez)."""
        if olcer is None:
            from oz_hedef_olcum import HedefOlcumleri
            olcer = HedefOlcumleri(root)
        self._olcer = olcer

    def olc(self, tik, now=None, aralik=OLCUM_ARALIGI_TIK):
        """Aralıkta bir ölçer; ölçülebilenleri kanıt olarak kaydeder. Kısa özet döner."""
        if self._olcer is None:
            return None
        tik = int(tik)
        son_tik = self.kalici.son_olcum_tik
        if son_tik is not None and tik - son_tik < aralik:
            return None
        self.kalici.son_olcum_tik = tik
        sonuc = self._olcer.hepsi(now)
        ozet = {}
        zaman = time.time() if now is None else float(now)
        for hid, r in sonuc.items():
            h = self.kalici.hedefler.get(hid)
            if h is None:
                continue
            h["son_olcum"] = {"tik": tik, "zaman": zaman, "seviye": r["seviye"],
                              "puan": r["puan"], "metrikler": r["metrikler"], "not": r["not"]}
            if r["puan"] is not None:
                self.kalici.degerlendir(hid, r["puan"], tik, r["not"])
            ozet[hid.replace("tohum_", "")] = r["puan"]
        return ozet

    def hedef_ekle(self, baslik, gerekce, tik, seviye="ORTA"):
        return self.kalici.ekle(baslik, gerekce, tik, seviye)

    def hedef_degistir(self, hid, alan, yeni, gerekce, tik):
        return self.kalici.degistir(hid, alan, yeni, gerekce, tik)

    def hedef_degerlendir(self, hid, puan, tik, not_=""):
        return self.kalici.degerlendir(hid, puan, tik, not_)

    def kopru_ayar(self):
        """Köprü ayarı (zeka/oz_hedef.json → ayarlar.kopru); dosyada elle değiştirilebilir."""
        ham = self.kalici.ayarlar.get("kopru")
        return dict(ham) if isinstance(ham, dict) else {}

    def kopru_olustur(self, komut_adlari, clock=None):
        """Üst beynin komut seçimine hedef bias'ı ekleyen köprüyü kurar."""
        from hedef_kopru import HedefKopru
        kw = {"clock": clock} if clock is not None else {}
        self.kopru = HedefKopru(self, komut_adlari, ayar_fn=self.kopru_ayar, **kw)
        return self.kopru

    def kalici_hedefler(self):
        return [dict(h) for h in self.kalici.hedefler.values()]

    def yansima(self, tik):
        sonuc = self.kalici.yansima(tik)
        if sonuc is not None:
            try:
                rapor = self.kalici.rapor_yaz(tik, sonuc)
            except Exception:
                rapor = None   # rapor yazımı yansımayı asla düşürmez
            if rapor:
                sonuc = dict(sonuc, rapor=rapor)
        return sonuc

    def durum(self):
        """Güncel oz_hedef durumu raporu."""
        return {
            "kalici": self.kalici.ozet(),
            "planlar": [
                {
                    "id": h["id"],
                    "baslik": h["baslik"],
                    "durum": h["durum"],
                    "ilerleme": (h.get("ilerleme") or {}).get("oran", 0.0),
                    "tamamlanan_adim": (h.get("ilerleme") or {}).get(
                        "tamamlanan_adim", 0
                    ),
                    "toplam_adim": len(h.get("plan") or []),
                }
                for h in self.kalici.hedefler.values()
                if h.get("kaynak") == "kendi" and h.get("plan")
            ],
            "keşif_skoru": round(self.keşif_skoru, 3),
            "baglam": self.son_baglam,
            "trend": {b: round(v, 3) for b, v in self.baglam_trend.items()},
            "hedef_sayisi": {
                seviye.name.lower(): len(self.hedef_deposu[seviye])
                for seviye in HedefSeviyesi
            },
            "hedef_toplam": sum(len(d) for d in self.hedef_deposu.values()),
            "gecici_hedefler": [
                {
                    "tip": h.get("tip"),
                    "eylem": h.get("eylem"),
                    "aciklama": h.get("aciklama"),
                    "seviye": seviye.name,
                    "durum": h.get("durum"),
                    "basari_sayisi": h.get("basari_sayisi", 0),
                    "basarisiz_sayisi": h.get("basarisiz_sayisi", 0),
                    "tamamlandi": h.get("durum") == "tamamlandi",
                }
                for seviye in HedefSeviyesi
                for h in self.hedef_deposu[seviye]
            ],
            "odul_ortalamasi": round(
                sum(self.odul_gecmisi) / max(1, len(self.odul_gecmisi)), 3),
        }

    # ------------------------------------------------------------------ Yeni: Değer profili güncelleme

    # Eylem etiketi → değer profili etkisi eşlemesi.
    # Her etiket için: {değer_anahtarı: (başarı_etkisi, başarısızlık_etkisi)}
    ETIKET_DEGER_ETKISI: Dict[str, Dict[str, tuple]] = {
        "eat": {"hayatta_kalma": (0.04, -0.02), "guvenlik": (0.02, 0.0)},
        "rest": {"hayatta_kalma": (0.02, -0.01), "guvenlik": (0.01, 0.0)},
        "wander": {"kesif": (0.03, -0.01), "otonomi": (0.01, 0.0)},
        "sense_self": {"kanit": (0.02, -0.01), "guvenlik": (0.01, 0.0)},
        "nest": {"hayatta_kalma": (0.03, -0.02), "guvenlik": (0.02, 0.0)},
        "console": {"kanit": (0.02, -0.01), "otonomi": (0.01, 0.0)},
        "katalogla": {"kesif": (0.03, -0.01), "kanit": (0.02, -0.01)},
        "nedir": {"kesif": (0.02, -0.01), "kanit": (0.02, -0.01)},
        "atolye": {"kanit": (0.03, -0.02), "otonomi": (0.02, -0.01)},
        "sense_disk": {"kanit": (0.02, -0.01), "guvenlik": (0.01, 0.0)},
        "sense_bellek": {"kanit": (0.02, -0.01), "guvenlik": (0.01, 0.0)},
        "sense_usb_kernel": {"kesif": (0.03, -0.01), "kanit": (0.02, -0.01)},
        "sense_ag_trafigi": {"kesif": (0.03, -0.01), "kanit": (0.02, -0.01)},
        "asm_ogren": {"kanit": (0.04, -0.02), "otonomi": (0.03, -0.01)},
        "kod_duzenle": {"otonomi": (0.04, -0.02), "kanit": (0.03, -0.02)},
        "cocuk_olustur": {"otonomi": (0.05, -0.03), "hayatta_kalma": (0.02, -0.01)},
        "ag_tara": {"kesif": (0.03, -0.01), "kanit": (0.02, -0.01)},
        "gossip": {"kesif": (0.02, -0.01), "otonomi": (0.02, -0.01)},
    }

    def deger_profili_guncelle(self, deneyim: dict, tik: int) -> None:
        """Deneyim sonrası değer profilini günceller.

        Başarılı eylemler ilgili değerleri artırır; başarısızlıklar azaltır.
        Ödül miktarına orantılı kredi ataması yapılır (büyük ödül = büyük değer değişimi).
        Bu sayede organizmanın kendi değer sistemi deneyimle şekillenir.

        Parametreler
        ----------
        deneyim : dict
            {"etiket": str, "basarili": bool, "odur": float, ...}
        tik : int
            Ana döngü tik sayacı.
        """
        etiket = deneyim.get("etiket", "")
        basarili = deneyim.get("basarili", False)
        odur = float(deneyim.get("odur", 0.0))

        # Ödül büyüklüğüne göre etki katsayısı (0.02 .. 0.10 arası)
        etki = max(0.02, min(0.10, 0.05 + abs(odur) * 0.01))

        etki_tablosu = self.ETIKET_DEGER_ETKISI.get(etiket, {})

        if basarili:
            for deger_anahtari, (basari_etkisi, _) in etki_tablosu.items():
                mevcut = self.deger_profili.get(deger_anahtari, 0.5)
                self.deger_profili[deger_anahtari] = max(
                    0.0, min(1.0, mevcut + basari_etkisi * etki / 0.05)
                )
            # Genel başarılı eylem → kanit değerine küçük bonus
            mevcut = self.deger_profili.get("kanit", 0.5)
            self.deger_profili["kanit"] = max(
                0.0, min(1.0, mevcut + etki * 0.1)
            )
        else:
            # Başarısızlık → ilgili değerleri azalt, guvenlik/risk_takimi'ni ayarla
            for deger_anahtari, (_, basarisiz_etkisi) in etki_tablosu.items():
                mevcut = self.deger_profili.get(deger_anahtari, 0.5)
                self.deger_profili[deger_anahtari] = max(
                    0.0, min(1.0, mevcut + basarisiz_etkisi * etki / 0.05)
                )
            # Başarısızlık → risk alma azalır, güvenlik artar
            mevcut = self.deger_profili.get("risk_takimi", 0.5)
            self.deger_profili["risk_takimi"] = max(
                0.1, mevcut - etki * 0.5
            )
            mevcut = self.deger_profili.get("guvenlik", 0.5)
            self.deger_profili["guvenlik"] = min(
                1.0, mevcut + etki * 0.3
            )

        self._deger_kaydet()
        self.jour_log_if_available("deger_profili_guncelle", {
            "etiket": etiket,
            "basarili": basarili,
            "odur": odur,
            "etki": round(etki, 4),
            "yeni_profil": dict(self.deger_profili),
        }, tik)

    # ------------------------------------------------------------ meta-hedef
    def hedef_sistemi_sorgula(self, tik: int,
                              biyografi_raporu: Optional[Dict[str, Any]] = None
                              ) -> Dict[str, Any]:
        """
        Meta-hedef: organizmanın kendi hedef üretme sistemini sorgular.

        "Bu hedef gerçekten benim mi, yoksa toşumdan mı?" sorusuna cevap
        verir. Tohum hedeflerin değerlendirme geçmişine bakar; sürekli
        düşük puan alan tohumlar işaretlenir. Kendi hedef üretme kuralları
        hakkında notlar `zeka/meta_hedef.json`'a kaydedilir.

        Döner:
            {
              "tohum_yenidegerlendirme": [{"id": ..., "ortalama_puan": ..., "oneri": ...}],
              "kural_degisimleri": [{"kural": ..., "eski": ..., "yeni": ..., "gerekce": ...}],
              "not": "insan okunur aciklama"
            }
        """
        tik = int(tik)
        notlar: list[str] = []
        tohum_yenidegerlendirme: list[Dict[str, Any]] = []
        kural_degisimleri: list[Dict[str, Any]] = []

        # --- Tohum hedefleri yeniden değerlendir ---
        for h in self.kalici.hedefler.values():
            if h.get("kaynak") != "tohum":
                continue
            ev = h.get("degerlendirmeler", [])
            if not ev:
                continue
            ort = sum(e["puan"] for e in ev) / len(ev)
            son_ort = sum(e["puan"] for e in ev[-5:]) / min(5, len(ev))

            oneri = None
            if son_ort < -0.3:
                oneri = "yeniden_dusun"  # sürekli düşük puan
                notlar.append(f"tohum '{h['baslik']}' sürekli düşük puan ({son_ort:+.2f}) — yeniden değerlendir")
            elif son_ort > 0.7:
                oneri = "pekiştir"  # çok başarılı
                notlar.append(f"tohum '{h['baslik']}' yüksek puan ({son_ort:+.2f}) — pekiştirilebilir")

            tohum_yenidegerlendirme.append({
                "id": h["id"],
                "baslik": h["baslik"],
                "ortalama_puan": round(ort, 3),
                "son_ortalama_puan": round(son_ort, 3),
                "oneri": oneri,
            })

        # --- Kendi hedef üretme kurallarını sorgula ---
        # Eğer keşif skoru sürekli düşükse, keşif hedefi üretme kuralını değiştir.
        if self.keşif_skoru < 0.2 and self.son_baglam == "rahatlama":
            kural_degisimleri.append({
                "kural": "keşif_hedef_uretim_eşiği",
                "eski": 0.4,
                "yeni": 0.3,
                "gerekce": "Keşif skoru sürekli düşük; eşiği düşürerek daha fazla keşif hedefi üretilebilir.",
                "tik": tik,
            })
            notlar.append("Keşif hedef üretme eşiği düşürüldü (0.4 → 0.3)")

        # Eğer ödül trendi sürekli negatifse, güçlenme hedefini daha önce seç.
        if self.baglam_trend.get("rahatlama", 0.0) < -0.1:
            kural_degisimleri.append({
                "kural": "guclenme_onceligi",
                "eski": "normal",
                "yeni": "yuksek",
                "gerekce": "Ödül trendi negatif; güçlenme hedefi daha erken seçilmeli.",
                "tik": tik,
            })
            notlar.append("Güçlenme önceliği yükseltildi")

        # --- Kalıcıya yaz ---
        meta_yol = self.root / "zeka" / "meta_hedef.json" if self.root else None
        if meta_yol is not None:
            try:
                mevcut = {}
                if meta_yol.exists():
                    mevcut = json.loads(meta_yol.read_text(encoding="utf-8"))
                mevcut["surum"] = 1
                mevcut["guncelleme_zaman"] = time.time()
                mevcut["son_sorgu_tik"] = tik
                mevcut["kural_degisimleri"] = (
                    mevcut.get("kural_degisimleri", []) + kural_degisimleri
                )[-50:]  # son 50 değişikliği tut
                mevcut["tohum_yenidegerlendirmeler"] = (
                    mevcut.get("tohum_yenidegerlendirmeler", []) + tohum_yenidegerlendirme
                )[-100:]  # son 100 değerlendirmeyi tut
                mevcut["not"] = "; ".join(notlar) if notlar else "değişiklik önerilmedi"

                tmp = meta_yol.with_name(meta_yol.name + ".tmp")
                tmp.write_text(json.dumps(mevcut, ensure_ascii=False, indent=1), encoding="utf-8")
                os.replace(tmp, meta_yol)
            except (OSError, ValueError):
                pass

        not_str = "; ".join(notlar) if notlar else "hedef sistemi sorunsuz, değişiklik önerilmedi"
        return {
            "tohum_yenidegerlendirme": tohum_yenidegerlendirme,
            "kural_degisimleri": kural_degisimleri,
            "not": not_str,
            "tik": tik,
        }
