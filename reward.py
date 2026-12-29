"""CORE reward — merkezi, yapılandırılabilir bileşik ödül hesaplayıcısı.

Tüm ödül bileşenleri tek sınıfın altında toplanır, main.py'den ayrıştırılır,
test edilebilir ve yapılandırılabilir hale getirilir.

Bileşenler:
  * sistem ödülü: gain − cost + veto + relief + merak + novel
  * acı & kurtuluş: pain_penalty, relief_bonus
  * üst-beyin ödülü: komut-amacı-hizalı bonus/ceza ([-1, +1] aralığına kırpılır)
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List, Optional
import math


def _as_float(value: Any, default: float = 0.0) -> float:
    """Güvenli float dönüşümü: bozuk veya sonlu olmayan değerleri reddeder."""
    try:
        sonuc = float(value)
    except (TypeError, ValueError):
        return default
    return sonuc if math.isfinite(sonuc) else default


class OdulHesaplayici:
    """Merkezi ödül hesaplayıcısı.

    Her bileşenin ağırlığı yapılandırılabilir. Tüm metodlar pure fonksiyon
    gibidir — dış durum değiştirmez, sadece hesaplar ve döndürür.
    """

    # ---------- Varsayılan ağırlıklar (body.json'dan override edilebilir) ----------
    W_GAIN: float = 1.0          # kazanılan enerji / kaynak
    W_COST: float = 1.0          # eylem maliyeti (çıkarılır)
    W_VETO: float = 1.0          # inkâr hakkı (bırakma eylemi)
    W_RELIEF: float = 0.4        # açlık azaltma çarpanı
    W_MERAK: float = 1.0         # atölye merak sinyali
    W_NOVEL: float = 3.0         # yenilik bonusu
    W_NOVEL_CMD: float = 4.0     # yeni komut keşfi bonusu
    W_BITE: float = 2.0          # .bite bulma bonusu
    W_REST_NEST: float = 1.0     # dinlenme / yuva bonusu
    W_PAIN_PENALTY: float = 1.0  # acı ceza çarpanı (drives.pain_penalty ile çarpılır)
    W_RELIEF_BONUS: float = 1.0  # kurtuluş ödülü çarpanı (drives.relief_bonus ile çarpılır)
    W_VERIFIED_SUCCESS: float = 2.0
    W_VERIFIED_FAILURE: float = 2.0
    W_DIS_SAL_GERIBILDIRIM: float = 1.0  # Faz 7: dışsal geri bildirim ödülü
    # ---------- Yeni: Beden duyuları ödülü (Aşama 2) ----------
    W_BEDEN_BASKI: float = 1.5   # disk/bellek baskısı cezası
    W_YENI_KEŞIF: float = 2.0    # yeni dizin/cihaz/ağ keşfi bonusu
    W_BEDEN_SAGLIK: float = 1.0  # enerji/aclık denge ödülü
    # ---------- Yeni: Donanim sensör keşif ödülü (Aşama 3) -----------
    W_SENSOR_KEŞIF: float = 2.0  # fiziksel sensör keşfi başarı başına ödül

    # ---------- Yeni: Öz-hedef / plan tamamlanma ödülü (Aşama 4) -----
    W_HEDEF_PLAN_ADIM: float = 1.5   # plan adımı tamamlandığında küçük içsel ödül
    W_HEDEF_TAMAMLANDI: float = 5.0  # kendi hedef tamamen bittiğinde başarı ödülü

    # ---------- Yeni: Yaşam isteği entegrasyonu (Aşama 5) -----
    W_YASAM_ISTEGI: float = 1.0      # yaşam isteği çarpanı (0.5 .. 1.5 aralığında etki)
    YASAM_ISTEGI_MIN_CARPAN: float = 0.5  # yaşam isteği 0 olduğunda minimum çarpan

    # ---------- Yeni: Kümülatif ödül takibi (Aşama 5) -----
    ODUL_GECMISI_MAX: int = 500      # son N ödülün saklanacağı sayı
    EMA_ALFA: float = 0.10           # ödül trendi EMA yumuşatma katsayısı

    def __init__(self, cfg: Optional[Dict[str, Any]] = None) -> None:
        """Ağırlıkları cfg'den yükler veya varsayılanları kullanır."""
        self.cfg = cfg or {}
        self._yukle_agirliklar()

        # ---------- Yeni: Kümülatif ödül takibi (Aşama 5) -----
        self.odul_gecmisi: deque = deque(maxlen=self.ODUL_GECMISI_MAX)
        self.ema_odul: float = 0.0

    # ---------- Yeni: Girdi doğrulama (Aşama 5) -----
    def _validate_inputs(
        self,
        gain: float,
        cost: float,
        veto: float,
        relief_done: float,
        pain: float,
        pain_penalty: float,
        relief_bonus: float,
    ) -> None:
        """Ödül hesaplama girdilerini doğrular.

        Tüm sayısal girdilerin sonlu bir sayı olduğundan emin olur.
        Negatif değerler (gain, cost, relief_done hariç) reddedilir.
        """
        for name, val in [
            ("gain", gain),
            ("cost", cost),
            ("veto", veto),
            ("relief_done", relief_done),
            ("pain", pain),
            ("pain_penalty", pain_penalty),
            ("relief_bonus", relief_bonus),
        ]:
            if not isinstance(val, (int, float)) or not math.isfinite(val):
                raise ValueError(f"{name} sonlu bir sayı olmalı: {val}")
            if val < 0 and name in ("gain", "cost", "relief_done", "pain_penalty"):
                raise ValueError(f"{name} negatif olamaz: {val}")

    def _yukle_agirliklar(self) -> None:
        """body.json / kurallar.json'dan ağırlıkları okur."""
        reward_cfg = self.cfg.get("reward", {})
        self.W_GAIN = _as_float(reward_cfg.get("w_gain", self.W_GAIN))
        self.W_COST = _as_float(reward_cfg.get("w_cost", self.W_COST))
        self.W_VETO = _as_float(reward_cfg.get("w_veto", self.W_VETO))
        self.W_RELIEF = _as_float(reward_cfg.get("w_relief", self.W_RELIEF))
        self.W_MERAK = _as_float(reward_cfg.get("w_merak", self.W_MERAK))
        self.W_NOVEL = _as_float(reward_cfg.get("w_novel", self.W_NOVEL))
        self.W_NOVEL_CMD = _as_float(reward_cfg.get("w_novel_cmd", self.W_NOVEL_CMD))
        self.W_BITE = _as_float(reward_cfg.get("w_bite", self.W_BITE))
        self.W_REST_NEST = _as_float(reward_cfg.get("w_rest_nest", self.W_REST_NEST))
        self.W_PAIN_PENALTY = _as_float(reward_cfg.get("w_pain_penalty", self.W_PAIN_PENALTY))
        self.W_RELIEF_BONUS = _as_float(reward_cfg.get("w_relief_bonus", self.W_RELIEF_BONUS))
        self.W_VERIFIED_SUCCESS = _as_float(
            reward_cfg.get("w_verified_success", self.W_VERIFIED_SUCCESS)
        )
        self.W_VERIFIED_FAILURE = _as_float(
            reward_cfg.get("w_verified_failure", self.W_VERIFIED_FAILURE)
        )
        self.W_DIS_SAL_GERIBILDIRIM = _as_float(
            reward_cfg.get("w_dis_sal_geribildirim", self.W_DIS_SAL_GERIBILDIRIM)
        )
        # ---------- Yeni: Beden duyuları ödülü ----------
        self.W_BEDEN_BASKI = _as_float(
            reward_cfg.get("w_beden_baski", self.W_BEDEN_BASKI)
        )
        self.W_YENI_KEŞIF = _as_float(
            reward_cfg.get("w_yeni_keşif", self.W_YENI_KEŞIF)
        )
        self.W_BEDEN_SAGLIK = _as_float(
            reward_cfg.get("w_beden_saglik", self.W_BEDEN_SAGLIK)
        )
        # ---------- Yeni: Donanim sensör keşif ödülü -----------
        self.W_SENSOR_KEŞIF = _as_float(
            reward_cfg.get("w_sensor_keşif", self.W_SENSOR_KEŞIF)
        )

        # ---------- Yeni: Öz-hedef / plan tamamlanma ödülü (Aşama 4) --
        self.W_HEDEF_PLAN_ADIM = _as_float(
            reward_cfg.get("w_hedef_plan_adim", self.W_HEDEF_PLAN_ADIM)
        )
        self.W_HEDEF_TAMAMLANDI = _as_float(
            reward_cfg.get("w_hedef_tamamlandi", self.W_HEDEF_TAMAMLANDI)
        )

    # ------------------------------------------------------------------ sistem ödül

    def sistem_odulu(
        self,
        gain: float,
        cost: float,
        veto: float,
        relief_done: float,
        res: Dict[str, Any],
        act: str,
    ) -> float:
        """Temel sistem ödülü: gain − cost + veto + relief + merak + novel + ..."""
        if act == "eat" and res.get("ilerleme") is False:
            gain = 0.0
            relief_done = 0.0
        r = (
            gain * self.W_GAIN
            - cost * self.W_COST
            + veto * self.W_VETO
            + relief_done * self.W_RELIEF
            + _as_float(res.get("merak", 0.0)) * self.W_MERAK
            + self._yenilik_odulu(res, act)
            + (
                self.W_BITE
                if act.startswith("go:") and ".bite" in res.get("obs", "")
                else 0.0
            )
            # rest/nest zaten 0 enerji maliyetli; +1.0 sabit bonusu pasiflik
            # tuzağı oluşturduğundan kaldırıldı (T1.1). Enerji kazanımı
            # gain terimiyle zaten yansıtılıyor.
        )
        # ---------- Yeni: Beden duyuları ödülü (Aşama 2) ----------
        _beden_baski = _as_float(res.get("beden_baski", 0.0))   # 0..1, yüksek = kötü
        _yeni_keşif = _as_float(res.get("yeni_keşif", 0.0))     # 0..1, yüksek = iyi
        _beden_saglik = _as_float(res.get("beden_saglik", 0.0)) # 0..1, yüksek = iyi

        r += (
            -_beden_baski * self.W_BEDEN_BASKI
            + _yeni_keşif * self.W_YENI_KEŞIF
            + _beden_saglik * self.W_BEDEN_SAGLIK
        )

        # ---------- Yeni: Yaşam isteği etkisi (Aşama 5) ----------
        # Yaşam isteği düşükse ödül azalır (hayatta kalma odaklı davranış),
        # yüksekse ödül korunur/artar (keşfe daha açık).
        # Carpan aralığı: YASAM_ISTEGI_MIN_CARPAN (0.5) .. 1.5
        _yasam_istegi = _as_float(res.get("yasam_istegi", 1.0))
        _yasam_istegi = max(0.0, min(1.0, _yasam_istegi))
        _yasam_carpani = self.YASAM_ISTEGI_MIN_CARPAN + (
            _yasam_istegi * (1.0 - self.YASAM_ISTEGI_MIN_CARPAN)
        )
        r *= _yasam_carpani

        return float(r + self._dogrulanmis_komut_odulu(res, act))

    def _yenilik_odulu(self, res: Dict[str, Any], act: str) -> float:
        novelty = (
            _as_float(res.get("novel", 0.0)) * self.W_NOVEL
            + (self.W_NOVEL_CMD if res.get("novel_cmd") else 0.0)
        )
        if (act.startswith(("cmd:", "help:"))
                and not res.get("ilerleme")
                and res.get("dogru") is False and novelty > 0.0):
            novelty = min(
                novelty, max(0.0, self.W_VERIFIED_FAILURE * 0.9)
            )
        return novelty

    def _dogrulanmis_komut_odulu(
        self, res: Dict[str, Any], act: str
    ) -> float:
        if not act.startswith(("cmd:", "help:")) or not isinstance(
            res.get("dogru"), bool
        ):
            return 0.0
        if res.get("ilerleme"):
            return 0.0
        return (
            self.W_VERIFIED_SUCCESS
            if res["dogru"]
            else -self.W_VERIFIED_FAILURE
        )

    # ------------------------------------------------------------------ dışsal geri bildirim

    def dis_geribildirim_odulu(self, deger: str) -> float:
        """Dışsal (kullanıcı/kapıdan gelen) geri bildirimi ödül olarak döndürür.

        Parametreler
        ----------
        deger : str
            "iyi" → pozitif ödül, "kotu" → negatif ödül, diğer → 0.0.
        """
        if deger == "iyi":
            return self.W_DIS_SAL_GERIBILDIRIM
        if deger == "kotu":
            return -self.W_DIS_SAL_GERIBILDIRIM
        return 0.0

    # ------------------------------------------------------------------ öz-hedef / plan ödülü (Aşama 4)
    def hedef_odulu(
        self,
        olaylar: List[Dict[str, Any]],
        tamamlama_gecmisi: Optional[Dict[str, int]] = None,
    ) -> float:
        """Öz-hedef olaylarından toplam içsel ödül hesaplar.

        Ödül hacking'i önlemek için:
          * Yalnızca kalici (kendi kaynaklı) hedeflerden olaylar sayılır (olaylar zaten
            ilerlemeyi_guncelle'den gelir, o da sadece kendi hedefler işler).
          * Aynı hid'nin kısa süre içinde tekrar tamamlanması durumunda azalan getiri
            uygulanır (tamamlama_gecmisi sayacı üzerinden).

        Parametreler
        ----------
        olaylar : list[dict]
            oz.guncelle() tarafından döndürülen hedef_olayları listesi.
        tamamlama_gecmisi : dict | None
            {hid: son_tamamlama_tik} haritası. Azalan getiri için kullanılır.

        Döner
        -----
        float : toplam hedef ödülü (pozitif).
        """
        if not olaylar:
            return 0.0

        toplam = 0.0
        gecmis = tamamlama_gecmisi or {}

        for olay in olaylar:
            if not isinstance(olay, dict):
                continue
            hid = olay.get("hedef")

            # Plan adımı tamamlandı → küçük içsel ödül
            if olay.get("tamamlanan") is True and olay.get("adim"):
                # Azalan getiri: aynı adım yakın zamanda tamamlanmışsa azalt
                adim_key = f"{hid}:{olay.get('adim')}"
                sayi = gecmis.get(adim_key, 0)
                carpan = 1.0 / (1.0 + 0.5 * sayi)
                toplam += self.W_HEDEF_PLAN_ADIM * carpan

            # Kendi hedef tamamen bitti → büyük başarı ödülü
            if olay.get("durum") == "tamamlandi":
                sayi = gecmis.get(hid, 0)
                carpan = 1.0 / (1.0 + 0.5 * sayi)
                toplam += self.W_HEDEF_TAMAMLANDI * carpan

        return float(max(0.0, min(50.0, toplam)))

    # ------------------------------------------------------------------ acı / kurtuluş

    def aci_ve_kurtulus(
        self,
        reward: float,
        in_danger: bool,
        was_danger: bool,
        pain: float,
        pain_penalty: float,
        relief_bonus: float,
    ) -> float:
        """Acı cezası veya kurtuluş ödülü uygular."""
        if in_danger:
            reward -= pain * pain_penalty * self.W_PAIN_PENALTY
        elif was_danger:
            reward += relief_bonus * self.W_RELIEF_BONUS
        return float(reward)

    # ------------------------------------------------------------------ üst-beyin ödülü

    def ust_beyn_odulu(
        self,
        reward: float,
        komut: Optional[str],
        sinyal: Optional[List[float]] = None,
        drives_state: Optional[Dict[str, Any]] = None,
        asm_son: Optional[Dict[str, Any]] = None,
        budanan: int = 0,
        bag_once: int = 0,
        reddedildi: bool = False,
    ) -> float:
        """Üst-beyin (MLP) komutu için amaç-hizalı ödül hesaplar.

        Yalnızca komutun amacıyla ilgili sinyaller öğrenilir; genel sistem
        ödülü parametresi eski çağrılarla uyum için korunur.
        """
        if komut is None or komut == "yok":
            if drives_state and drives_state.get("in_danger", False):
                return -0.2
            return 0.0

        odul = 0.0

        # Komut-amacı-hizalı bonuslar
        if komut == "acil_dinlen":
            if drives_state and drives_state.get("in_danger", False):
                odul += 0.2
        elif komut == "acil_yem":
            if drives_state and drives_state.get("aclik_once", 0) > 50.0:
                odul += 0.25
            if drives_state and drives_state.get("yemek_var", False):
                odul += 0.1
            else:
                odul -= 0.1
        elif komut == "kapat_ag":
            if sinyal is not None and len(sinyal) > 20 and sinyal[20] > 0.0:
                odul += 0.4
            else:
                odul -= 0.05
        elif komut == "kisitla_dosya":
            if sinyal is not None:
                mesaj_var = sinyal[21] if len(sinyal) > 21 else 0.0
                olum_risk = sinyal[23] if len(sinyal) > 23 else 0.0
                if mesaj_var > 0.0 or olum_risk > 0.0:
                    odul += 0.3
                else:
                    odul -= 0.05
        elif komut == "guvenli_mod":
            if drives_state and drives_state.get("in_danger", False):
                odul += 0.25
            else:
                odul -= 0.05
        elif komut == "asm_ogren":
            if asm_son:
                gorev = asm_son.get("oturum_gorev", 0)
                cozulen = asm_son.get("oturum_cozulen", 0)
                if gorev > 0:
                    odul += 0.4 * (cozulen / gorev) - 0.1
                if asm_son.get("yeni_primtik", 0) > 0:
                    odul += 0.15
        elif komut == "sifirla":
            BAG_KAP = 600
            bag_son = bag_once if bag_once else 0
            if bag_son <= BAG_KAP:
                odul -= 0.02
            elif budanan:
                odul += 0.15
            else:
                odul -= 0.10

        return float(max(-1.0, min(1.0, odul)))

    # ------------------------------------------------------------------ donanim sensör keşif ödülü
    def sensor_keşif_odulu(
        self,
        adım_no: int,
        başarı: bool,
        kapasite_artış: Optional[Dict[str, int]] = None,
    ) -> float:
        """Fiziksel donanim sensör keşfi başarı başına ödül verir.

        Parametreler
        ----------
        adım_no : int
            1 (sensor türünü bul), 2 (degeri oku), 3 (yorumla ve kullan).
        başarı : bool
            Keşif başarılı mı.
        kapasite_artış : dict | None
            beam_width / budget artışı varsa bonus üretilir.

        Döner
        -----
        float : [-1, +1] aralığında ödül.
        """
        if not başarı:
            return -0.1  # başarısız keşif için hafif ceza

        # Adıma göre taban ödül
        taban = {
            1: 0.10,
            2: 0.20,
            3: 0.30,
        }.get(adım_no, 0.10)

        # Kapasite artışına göre ekstra bonus (daha derin arama yeteneği)
        kapasite_bonus = 0.0
        if kapasite_artış:
            bw = kapasite_artış.get("beam_width", 0)
            bd = kapasite_artış.get("budget", 0)
            kapasite_bonus = min(0.5, 0.001 * bw + 0.0001 * bd)

        odul = taban + kapasite_bonus
        return float(max(-1.0, min(1.0, odul * self.W_SENSOR_KEŞIF)))

    # ------------------------------------------------------------------ birleşik hesaplama

    def hesapla(
        self,
        gain: float,
        cost: float,
        veto: float,
        relief_done: float,
        res: Dict[str, Any],
        act: str,
        in_danger: bool,
        was_danger: bool,
        pain: float,
        pain_penalty: float,
        relief_bonus: float,
        komut: Optional[str] = None,
        sinyal: Optional[List[float]] = None,
        drives_state: Optional[Dict[str, Any]] = None,
        asm_son: Optional[Dict[str, Any]] = None,
        budanan: int = 0,
        bag_once: int = 0,
        reddedildi: bool = False,
        dis_sal_geribildirim: Optional[str] = None,
        sensor_keşif_bilgisi: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, float]:
        """Tüm ödül bileşenlerini birleşik hesaplar ve ayrıntıları döndürür.

        Döner:
          {"sistem": x, "aci_kurtulus": y (delta),
           "alt_beyin": z, "ust_beyn": q, "yenilik": n,
           "dogrulanmis_komut": c, "dis_sal_geribildirim": d,
           "sensor_keşif": s, "toplam": w}
        """
        # Girdi doğrulama
        self._validate_inputs(
            gain, cost, veto, relief_done,
            pain, pain_penalty, relief_bonus,
        )

        # Sistem ödülünü [-5, 5] aralığına kırp (üst beyin ödülü [-1, 1] aralığında
        # olduğu için sistem ödülü de aynı ölçekte tutulmalı).
        sistem_raw = self.sistem_odulu(gain, cost, veto, relief_done, res, act)
        sistem = max(-5.0, min(5.0, sistem_raw))

        aci_kurtulus = self.aci_ve_kurtulus(
            sistem_raw, in_danger, was_danger, pain, pain_penalty, relief_bonus
        )
        ust = self.ust_beyn_odulu(
            aci_kurtulus, komut, sinyal, drives_state, asm_son,
            budanan, bag_once, reddedildi,
        )
        dis = self.dis_geribildirim_odulu(dis_sal_geribildirim) \
            if dis_sal_geribildirim else 0.0

        # Yeni: donanim sensör keşif ödülü
        sensor_keşif = 0.0
        if sensor_keşif_bilgisi is not None:
            sensor_keşif = self.sensor_keşif_odulu(
                adım_no=sensor_keşif_bilgisi.get("adım_no", 1),
                başarı=sensor_keşif_bilgisi.get("başarılı", False),
                kapasite_artış=sensor_keşif_bilgisi.get("kapasite_artış"),
            )

        alt_beyin = max(-10.0, min(10.0, aci_kurtulus + dis + sensor_keşif))
        toplam = alt_beyin + ust

        # ---------- Yeni: Kümülatif ödül takibi (Aşama 5) -----
        self.odul_gecmisi.append(toplam)
        self.ema_odul = self.EMA_ALFA * toplam + (1.0 - self.EMA_ALFA) * self.ema_odul

        return {
            "sistem": round(sistem_raw, 4),
            "aci_kurtulus": round(aci_kurtulus - sistem, 4),
            "alt_beyin": round(alt_beyin, 4),
            "ust_beyn": round(ust, 4),
            "yenilik": round(self._yenilik_odulu(res, act), 4),
            "dogrulanmis_komut": round(
                self._dogrulanmis_komut_odulu(res, act), 4
            ),
            "dis_sal_geribildirim": round(dis, 4),
            "sensor_keşif": round(sensor_keşif, 4),
            "toplam": round(toplam, 4),
        }


# --- Kolay kullanım için fonksiyon düzey wrapper ---

_hesaplayici: Optional[OdulHesaplayici] = None
_hesaplayici_cfg: Optional[Dict[str, Any]] = None


def get_hesaplayici(cfg: Optional[Dict[str, Any]] = None) -> OdulHesaplayici:
    """Ödül hesaplayıcısı örneği döndürür.

    cfg verildiğinde her seferinde yeni bir örnek oluşturulur (farklı
    yapılandırmaların aynı anda kullanılabilmesi için). cfg verilmezse
    önbellekli varsayılan örnek döndürülür.
    """
    global _hesaplayici, _hesaplayici_cfg
    if cfg is not None:
        return OdulHesaplayici(cfg)
    if _hesaplayici is None or _hesaplayici_cfg != cfg:
        _hesaplayici = OdulHesaplayici(cfg)
        _hesaplayici_cfg = cfg
    return _hesaplayici


def odul_hesapla(
    gain: float,
    cost: float,
    veto: float,
    relief_done: float,
    res: Dict[str, Any],
    act: str,
    in_danger: bool,
    was_danger: bool,
    pain: float,
    pain_penalty: float,
    relief_bonus: float,
    cfg: Optional[Dict[str, Any]] = None,
    **kwargs: Any,
) -> float:
    """Hızlı çağrı: tek float ödül döndürür."""
    h = get_hesaplayici(cfg)
    sonuc = h.hesapla(
        gain, cost, veto, relief_done, res, act,
        in_danger, was_danger, pain, pain_penalty, relief_bonus,
        **kwargs,
    )
    return sonuc["toplam"]