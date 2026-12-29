"""CORE decision — karar verme ve override mantığı.

main.py'deki karar verme bloğunu ayrıştırır:
  * üst-beyin komut seçimi ve action masking
  * komut uygulanabilirlik kontrolü (guvenlik, cooldown, eşik)
  * feasible eylemi düzenleme (komuta göre kısıtlama / genişletme)
  * öz-hedef (oz_hedef) entegrasyonu
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple

import noral_beyn as ust_beyn_mod
from ag_cevre import olay_alanlari

# Öz-hedef eylemine verilecek küçük bonus (alt-beyinin seçme şansını artırır)
HEDEF_BONUS = 0.15


class DecisionEngine:
    """Üst-beyin override ve alt-beyin karar motoru."""

    def __init__(
        self,
        ust: ust_beyn_mod.NöralUstBeyn,
        mind: Any,
        oz: Any,
        drives: Any,
        door: Any,
        cfg: Dict[str, Any],
        journal: Any,
        dusun: Any = None,
        ag_beyin: Any = None,
        yasam: Any = None,
    ) -> None:
        self.ust = ust
        self.mind = mind
        self.oz = oz
        self.drives = drives
        self.door = door
        self.cfg = cfg
        self.journal = journal
        self.dusun = dusun  # Faz 4: durum tahmini için
        self.ag_beyin = ag_beyin  # AgBeyin entegrasyonu (ağ keşif)
        self.yasam = yasam  # Yaşam döngüsü: bilgelik ve hedef başarı oranı için

        # Override durumu
        self._komut_ust: Optional[str] = ust_beyn_mod.KOMUT_YOK
        self._idx_ust: int = ust_beyn_mod.KOMUT_INDEKSI[ust_beyn_mod.KOMUT_YOK]
        self._guven_ust: float = 0.0
        self._kaynak_ust: str = "model"
        self._reddedildi_ust: bool = False
        self._override_aktif: bool = False
        self._asm_son: Optional[Dict[str, Any]] = None
        self._budanan_ust: int = 0
        self._bag_once_ust: int = 0
        # ag_tara scan sonucu (decision engine tarafından yürütülür)
        self._ag_tara_sonuc: Optional[Dict[str, Any]] = None
        self._ag_tara_calisti: bool = False

    # ------------------------------------------------------------------ override seç

    def sec_override(self, sinyal_vektor: List[float], epsilon: float) -> None:
        """Üst-beyin'den komut seçer ve override durumunu günceller.

        Eşikten düşük güven → KOMUT_YOK (pasif). Reddedilen kararlar
        kaydedilir (kilitlenme kırıcı için).
        """
        # DÜZELTME (bayat ödül): ag_tara sonucu yalnızca BU tikte gerçekten
        # tarama yapıldıysa geçerlidir. Sıfırlanmadığında bayrak sonsuza dek
        # True kalıyor ve organism.py her tikte eski ödülü üst beyne yeniden
        # besliyordu (journal: 5997 besleme / 4034 gerçek tarama).
        self._ag_tara_sonuc = None
        self._ag_tara_calisti = False

        komut, idx, guven, kaynak = self.ust.sec(
            sinyal_vektor, epsilon=epsilon
        )
        self._komut_ust = komut
        self._idx_ust = idx
        self._guven_ust = guven
        self._kaynak_ust = kaynak

        # Güven eşiği kontrolü (sinyal_vektor ile baglamsal dogrulama)
        try:
            sonuc = self.ust.komut_uygulanabilir_mi(
                idx, guven, kaynak, sinyal_vektor=sinyal_vektor
            )
        except TypeError:
            # Eski imzalı mock/ust: sinyal_vektor parametresi yok
            sonuc = self.ust.komut_uygulanabilir_mi(
                idx, guven, kaynak
            )
        # komut_uygulanabilir_mi (bool, str) tuple veya sadece bool dönebilir
        if isinstance(sonuc, tuple):
            uygulanabilir = sonuc[0]
        else:
            uygulanabilir = sonuc

        if not uygulanabilir:
            self._reddedildi_ust = True
            self._komut_ust = ust_beyn_mod.KOMUT_YOK
            self._idx_ust = ust_beyn_mod.KOMUT_INDEKSI[ust_beyn_mod.KOMUT_YOK]
            self._override_aktif = False
        else:
            self._reddedildi_ust = False
            self._override_aktif = komut != ust_beyn_mod.KOMUT_YOK

            # YENİ: Tehlike yoksa ağı kapatmaya izin verme (duyu organlarını körleştirme)
            # Bu kontrol komut_ayarla'den ÖNCE yapılmalı ki boş bir 3-tiklik override başlatılmasın.
            if (
                self._override_aktif
                and komut == ust_beyn_mod.KOMUT_KAPAT_AG
            ):
                tehlike_var = bool(getattr(self.drives, "in_danger", False))
                if (
                    not tehlike_var
                    and self.ag_beyin is not None
                    and hasattr(self.ag_beyin, "son_olaylar")
                ):
                    try:
                        olaylar = self.ag_beyin.son_olaylar()
                        tehlike_var = any(
                            o.get("seviye") in ("kritik", "tehlike")
                            for o in (olaylar or [])
                            if isinstance(o, dict)
                        )
                    except Exception:
                        tehlike_var = False
                if not tehlike_var:
                    uygulanabilir = False
                    self._reddedildi_ust = True
                    self._komut_ust = ust_beyn_mod.KOMUT_YOK
                    self._idx_ust = ust_beyn_mod.KOMUT_INDEKSI[
                        ust_beyn_mod.KOMUT_YOK
                    ]
                    self._override_aktif = False
                    self.journal.log(
                        "ust_beyn_kapat_ag_engellendi", neden="tehlike_yok"
                    )

            if self._override_aktif:
                self.ust.komut_ayarla(komut, idx, sure=3)
                self._kopru_bildir(komut, idx, kaynak)

                # ag_tara override'ı: gerçek tarama adımını ag_beyin üzerinden yürüt
                if komut == ust_beyn_mod.KOMUT_AG_TARA and self.ag_beyin is not None:
                    try:
                        # Ödül, kararı seçtiren bağlamda öğrensin (sıfır vektörde değil)
                        _kaydet = getattr(self.ust, "scan_sinyali_kaydet", None)
                        if callable(_kaydet):
                            _kaydet(sinyal_vektor)
                        sonuc = self.ag_beyin.scan_next_step(time.time())
                        self._ag_tara_sonuc = sonuc
                        self._ag_tara_calisti = sonuc is not None and sonuc.get("ok", False)
                        if self._ag_tara_calisti:
                            self.journal.log(
                                "ag_tara_override_sessiz"
                                if sonuc.get("noop") else "ag_tara_override_calisti",
                                step=sonuc.get("step"),
                                probe=sonuc.get("probe"),
                                hosts=sonuc.get("hosts"),
                                ports=sonuc.get("ports"),
                                reward=sonuc.get("probe_reward", 0.0),
                            )
                        for olay in (sonuc or {}).get("olaylar", []):
                            self.journal.log("ag_cevre_olay", **olay_alanlari(olay))
                    except Exception as e:
                        self._ag_tara_sonuc = None
                        self._ag_tara_calisti = False
                        self.journal.log("ag_tara_override_hata", hata=str(e)[:200])

    def _kopru_bildir(self, komut: str, idx: int, kaynak: str) -> None:
        """Öz hedef köprüsüne seçimi bildirir (soğuma) ve hedef etkisi varsa günlükler."""
        kopru = getattr(self.ust, "hedef_kopru", None)
        if kopru is None:
            return
        try:
            kb = getattr(self.ust, "last_hedef_kopru", None) or {}
            etki = kb.get(idx)
            kopru.secim_bildir(komut)
            if etki:
                self.journal.log("oz_hedef_kopru", komut=komut, bias=round(float(etki), 4),
                                 kaynak=kaynak, **{"etkenler": kopru.aciklama(komut).get("etkenler", [])})
        except Exception as hata:
            self.journal.log("oz_hedef_kopru_hata", hata=str(hata)[:200])

    # ------------------------------------------------------------------ feasible düzenle

    def duzenle_feasible(
        self,
        sinyal_vektor: str,
        feasible: List[str],
        act: str,
        sinyal_sayisal: Optional[List[float]] = None,
    ) -> Tuple[List[str], str]:
        """Komuta göre feasible listesini düzenler ve eylemi döndürür.

        Döner: (guncellenmis_feasible, secilen_act)
        """
        komut = self._komut_ust

        if komut == ust_beyn_mod.KOMUT_KAPAT_AG:
            feasible = [
                a for a in feasible
                if a not in ("console", "atolye", "katalogla", "nedir", "konum")
            ]
        elif komut == ust_beyn_mod.KOMUT_KISITLA_DOSYA:
            feasible = [
                a for a in feasible
                if a not in ("console", "atolye", "katalogla", "nedir", "konum", "birak")
            ]
        elif komut == ust_beyn_mod.KOMUT_KOD_DUZENLE:
            kd = "atolye:kod_duzenle|brain.py|# Organizma kendi kodunu duzenledi (Aşama 4)\\n"
            if kd not in feasible:
                feasible.append(kd)
        elif komut == ust_beyn_mod.KOMUT_GUVENLI_MOD:
            guvenli = ["wander", "eat", "rest", "sense_self", "nest"]
            feasible = [a for a in feasible if a in guvenli]
        elif komut == ust_beyn_mod.KOMUT_ACIL_YEM:
            # Acil yem override: 'eat' eylemini zorla (food varsa)
            if "eat" in feasible:
                return feasible, "eat"

        # Köprü sert kısıtlaması: engelli komutları feasible'den çıkar
        kopru = getattr(self.ust, "hedef_kopru", None)
        if kopru is not None:
            try:
                engelli = kopru.engelli_komutlar()
                if engelli:
                    onceki = len(feasible)
                    feasible = [a for a in feasible if a not in engelli]
                    if len(feasible) < onceki:
                        self.journal.log(
                            "kopru_engelli_komut_cikarildi",
                            engelli=engelli,
                            cikarilan=onceki - len(feasible),
                        )
            except Exception as hata:
                self.journal.log("kopru_engeli_hata", hata=str(hata)[:200])

        # Yaşam isteği kritikse: sadece hayatta kalma eylemlerine izin ver
        if (
            self.yasam is not None
            and getattr(self.yasam, "yasam_istegi_kritik", False)
        ):
            guvenli = ["wander", "eat", "rest", "sense_self", "nest"]
            onceki = len(feasible)
            feasible = [a for a in feasible if a in guvenli]
            if len(feasible) < onceki:
                self.journal.log(
                    "yasam_istegi_kritik_kisitla",
                    engelli=onceki - len(feasible),
                    kalan=len(feasible),
                )

        # Özhedef entegrasyonu
        oz_h = self.oz.mevcut_hedef()
        hedef_bonus = 0.0
        hedef_act = None
        if oz_h and oz_h.get("tip") == "novel_eylem":
            eylem = oz_h.get("eylem")
            if eylem and eylem not in feasible:
                feasible.append(eylem)
                self.journal.log("oz_hedef_eklendi", **oz_h)
            if eylem in feasible:
                hedef_bonus = HEDEF_BONUS
                hedef_act = eylem

        # Bilgelik etkisi: bilgeli organizma daha iyi hedef seçer (0.5 baz)
        if self.yasam is not None:
            try:
                bilgelik = float(getattr(self.yasam, "bilgelik", 0.5))
                hedef_bonus += (bilgelik - 0.5) * 0.2
            except Exception:
                pass

        # Eylem seçimi (öz-hedef eylemine küçük bonus)
        act = self.mind.decide(
            sinyal_vektor,
            feasible,
            dusun_bonus=hedef_bonus,
            dusun_act=hedef_act,
        ) if feasible else "rest"

        # Özhedef tüketimi
        if oz_h and oz_h.get("tip") == "novel_eylem" and oz_h.get("eylem") == act:
            self.oz.hedef_secildi(act)

        # Faz 4: tahmine dayalı tehlike filtresi
        # Eğer bir eylemin sonraki durumu tehlike getireceği tahmin ediliyorsa,
        # o eylemi feasible listesinden çıkar (en az alternatives varsa).
        feasible = self._filtrele_tehlikeli_feasible(
            sinyal_vektor, feasible, sinyal_sayisal
        )

        # Seçilen eylem filtrelenmişse, güvenli alternatiflerden yeniden seç
        if act not in feasible and feasible:
            act = self.mind.decide(
                sinyal_vektor,
                feasible,
                dusun_bonus=hedef_bonus,
                dusun_act=hedef_act,
            )
        elif not feasible:
            act = "rest"

        return feasible, act

    # ------------------------------------------------- Faz 4: tehlike filtresi

    def _filtrele_tehlikeli_feasible(
        self, sinyal_vektor: str, feasible: List[str],
        sinyal_sayisal: Optional[List[float]] = None,
    ) -> List[str]:
        """Tahmin edilen sonraki durum tehlikeli olan eylemleri çıkar.

        Tehlikeli: sonraki bağlamın düşük enerji (L) veya yüksek açlık (A)
        olması. Eğer tüm eylemler tehlikeliyse, liste boşalmayıp en az
        bir eylem tutulur (hiçbir şey yapmak daha kötü olabilir).
        """
        if self.dusun is None or not feasible:
            return feasible

        filtered = []
        tehlikeli_eylemler = []

        for act in feasible:
            sinyal_girdi = sinyal_sayisal if sinyal_sayisal is not None else sinyal_vektor
            tehlike, _aciklama = self.dusun.tehlike_tahmini(
                sinyal_girdi, act, self.drives
            )
            if tehlike is not None and tehlike >= 0.5:
                tehlikeli_eylemler.append(act)
            else:
                filtered.append(act)

        # Hiçbiri güvenli değilse, orijinal listeyi dön (hiç yapmak peor)
        if not filtered and feasible:
            self.journal.log(
                "tahmin_tum_tehlikeli",
                eylemler=tehlikeli_eylemler[:5],
            )
            return feasible

        if tehlikeli_eylemler:
            self.journal.log(
                "tahmin_tehlike_filtresi",
                cikarilan=tehlikeli_eylemler[:5],
                kalan=len(filtered),
            )

        return filtered

    # ------------------------------------------------------------------ komut yönetimi

    def komut_baslat(self, komut: str, idx: int) -> None:
        """Override komutunu başlatır (3 tiklik ömür)."""
        self._komut_ust = komut
        self._idx_ust = idx
        self._override_aktif = komut != ust_beyn_mod.KOMUT_YOK
        if self._override_aktif:
            self.ust.komut_ayarla(komut, idx, sure=3)

    def komut_sifirla(self) -> None:
        """Override'ı temizler."""
        self._komut_ust = ust_beyn_mod.KOMUT_YOK
        self._idx_ust = ust_beyn_mod.KOMUT_INDEKSI[ust_beyn_mod.KOMUT_YOK]
        self._override_aktif = False

    # ------------------------------------------------------------------ erişiciler

    @property
    def komut_ust(self) -> Optional[str]:
        return self._komut_ust

    @property
    def idx_ust(self) -> int:
        return self._idx_ust

    @property
    def guven_ust(self) -> float:
        return self._guven_ust

    @property
    def kaynak_ust(self) -> str:
        return self._kaynak_ust

    @property
    def reddedildi_ust(self) -> bool:
        return self._reddedildi_ust

    @property
    def override_aktif(self) -> bool:
        return self._override_aktif

    @property
    def asm_son(self) -> Optional[Dict[str, Any]]:
        return self._asm_son

    @asm_son.setter
    def asm_son(self, deger: Optional[Dict[str, Any]]) -> None:
        self._asm_son = deger

    @property
    def ag_tara_sonuc(self) -> Optional[Dict[str, Any]]:
        return self._ag_tara_sonuc

    @property
    def ag_tara_calisti(self) -> bool:
        return self._ag_tara_calisti

    @property
    def budanan_ust(self) -> int:
        return self._budanan_ust

    @budanan_ust.setter
    def budanan_ust(self, deger: int) -> None:
        self._budanan_ust = deger

    @property
    def bag_once_ust(self) -> int:
        return self._bag_once_ust

    @bag_once_ust.setter
    def bag_once_ust(self, deger: int) -> None:
        self._bag_once_ust = deger

    def azalt_sure(self) -> None:
        """Üst-beyin override süresini her tikte azaltır."""
        self.ust.azalt_sure()