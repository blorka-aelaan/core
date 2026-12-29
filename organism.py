"""CORE organism — ana yaşam döngüsü (tick orchestration).

main.py'deki while döngüsünü ayrıştırır:
  * sinyal toplama (36 boyutlu vektör)
  * karar verme (alt beyin + üst beyin override)
  * eylem yürütme ve ödül hesaplama
  * öğrenme (mind.learn, ust.ogren, meta, oz_hedef)
  * periyodik kayıt, replay, konsolidasyon
"""

from __future__ import annotations

import json
import math
import queue
import re
import threading
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional
from concurrent.futures import Future, ProcessPoolExecutor

import time

import body as body_mod
import brain as brain_mod
import ag_beyin as ag_beyin_mod
import arabeyn as arabeyn_mod
import usb_beyn as usb_beyn_mod
import noral_beyn as noral_beyn_mod
import hata_katalogu as hata_katalogu_mod
import neden as neden_mod
import damak as damak_mod
import ders as ders_mod
import journal as journal_mod
import yasam as yasam_mod
import dikkat as dikkat_mod
import oz_biyografi as oz_biyografi_mod
from oz_hedef import HedefSeviyesi
from uzuv.sensor_kesif import SensorKesifMotoru
import kullan as kullan_mod
import meta_ogrenme as meta_ogrenme_mod
import surec as surec_mod
from organism_komut import KomutEntegrasyon
from miras import Miras
import gunluk_olcum as gunluk_olcum_mod
import resource_guard as resource_guard_mod
import vucut_harita as vucut_harita_mod
import komut_ogrenme as komut_ogrenme_mod
import home_world as home_world_mod
import uzuv as uzuv_mod
from beyin_kanali import UzuvKomutu, UzuvSonucu
import sistem_hafiza as sistem_hafiza_mod
from uzuv.bilincesel_zeka import uyku_konsolidasyonu
import noral_beyn as ust_beyn_mod
import reward as reward_mod
from ag_cevre import olay_alanlari
from decision import DecisionEngine
from lifecycle import LifecycleManager

GOREV_ONERI_SINIRI = 8
GOREV_ONERI_METIN_SINIRI = 500
SOK_KUYRUK_SINIRI = 8


def _asm_worker_gorevi(root_str: str, dakika: float, seed: int) -> Dict[str, Any]:
    """2. çekirdekte bağımsız süreç olarak çalışan ASM öğrenme işçisi.

    Ana sürecinden sadece ilkel tipler (str, float, int) alınır; işçi
    kendi içinde AsmUzuv, LearningState ve NöralBeyn nesnelerini sıfırdan
    kurup diskten yükler. Karmaşık nesne hiçbir süreçler arası taşınmaz.
    """
    import random
    from pathlib import Path

    import noral_beyn as noral_beyn_mod
    from uzuv.asm_ogren import (
        AssemblyLearner,
        CURRICULUM,
        Emulator,
        LearningState,
        OPS,
    )
    from uzuv.asm_uzuv import AsmUzuv

    root = Path(root_str)
    asm = AsmUzuv(root=root)
    durum = LearningState(root / "uzuv" / "asm_ogren.json")
    durum.load()
    nn_asm = noral_beyn_mod.NöralBeyn("asm", [48, 256, 5], lr=0.12)
    learner = AssemblyLearner(
        asm,
        durum,
        CURRICULUM,
        OPS,
        Emulator(),
        random.Random(seed ^ 0xA5A5A5A5),
        adapter=asm.dataset_adapter,
    )
    history_start = len(learner.state.history)
    primitives_before = sum(len(v) for v in learner.state.primitives.values())
    learner.run(max(0.0, float(dakika)), nn_asm=nn_asm)
    nn_asm.kaydet()
    st = learner.state
    session = st.history[history_start:]
    return {
        "toplam_gorev": st.total_tasks,
        "maks_seviye": st.max_level,
        "primtik": sum(len(v) for v in st.primitives.values()),
        "oturum_gorev": len(session),
        "oturum_cozulen": sum(bool(item.get("cozuldu")) for item in session),
        "yeni_primtik": sum(len(v) for v in st.primitives.values()) - primitives_before,
        "basarisiz_kumbara": sum(len(s) for s in st.failures.values()),
        "durum": learner.durum_raporu(),
    }


class Organism:
    """CORE organizmanın ana yaşam döngüsü."""

    def __init__(
        self,
        cfg: Dict[str, Any],
        root: Any,
        journal: Any,
        door: Any,
        brain_path: str,
        args: Any,
        state: Dict[str, Any],
        mind: Any,
        ust: Any,
        drives: Any,
        bod: Any,
        tez: Any,
        kul: Any,
        dam: Any,
        meta: Any,
        oz: Any,
        dusun: Any,
        atolye: Any,
        sur: Any,
        guv: Any,
        paket_beyin: Any,
        olum_ok: bool,
        olum_beyin: Any,
        selftrainer: Any,
        uyku: Any = None,
        hedef_tip: Optional[str] = None,
        aelaan: Any = None,
    ) -> None:
        self.cfg = cfg
        self.root = root
        self.journal = journal
        self.door = door
        self.brain_path = brain_path
        self.args = args
        self.state = state

        self.mind = mind
        self.ust = ust
        if hasattr(self.ust, "teshis_engel_cozucu"):
            self.ust.teshis_engel_cozucu = self.teshis_engel_coz
        self.ara_beyn: Optional[arabeyn_mod.AraBeyn] = None
        if callable(getattr(self.mind, "uretsaglik_sinyeli", None)):
            ust_sinyal_al = getattr(self.ust, "beyin_sinyali_al", None)
            self.ara_beyn = arabeyn_mod.AraBeyn(
                ust_callback=ust_sinyal_al if callable(ust_sinyal_al) else None,
                log_yol=Path(root) / "zeka" / "arabeyn_sinyalleri.jsonl",
            )
            self.ara_beyn.bagla("mind", self.mind)
        self.drives = drives
        self.bod = bod
        self.tez = tez
        self.kul = kul
        self.dam = dam
        self.meta = meta
        self.oz = oz
        # Öz-hedef deposu brain dosyasının yanında kalıcı tutulur (zeka/oz_hedef.json)
        try:
            if (hasattr(self.oz, "kalici_yol_ayarla")
                    and getattr(self.oz, "kalici_yol", None) is None):
                self.oz.kalici_yol_ayarla(Path(brain_path).parent / "oz_hedef.json")
            if hasattr(self.oz, "olcum_ayarla"):
                self.oz.olcum_ayarla(Path(brain_path).parent.parent)
        except Exception:
            pass  # kalıcılık best-effort; hedef deposu bellekte çalışmaya devam eder
        # Öz hedef köprüsü: hedefler üst beynin komut seçimine sınırlı bias ekler
        try:
            if hasattr(self.oz, "kopru_olustur") and hasattr(self.ust, "hedef_kopru"):
                self.ust.hedef_kopru = self.oz.kopru_olustur(list(noral_beyn_mod.KOMUTLAR))
        except Exception:
            pass  # köprü olmadan karar akışı eskisi gibi sürer
        self.dusun = dusun
        self.atolye = atolye

        # ---------- Ölüm bilinci ve miras ----------
        self.miras = Miras(self.root / "zeka" / "miras.json")
        if hasattr(self.oz, "miras"):
            self.oz.miras = self.miras
        self.resource_guard = resource_guard_mod.ResourceGuard(root)
        self.guv = guv
        self.paket_beyin = paket_beyin
        self.olum_ok = olum_ok
        self.olum_beyin = olum_beyin
        self.selftrainer = selftrainer
        self.uyku = uyku
        self.aelaan = aelaan
        self.sur = sur
        self.ag_beyin = ag_beyin_mod.AgBeyin(root)
        self.usb_beyn = usb_beyn_mod.UsbBeyin(root)
        # ---------- Nöral beyinler (kanal bazlı, kendi dosyalarıyla) ----------
        self.nn_usb = noral_beyn_mod.NöralBeyn("usb", [6, 5, 3], lr=0.15)
        self.nn_ag = noral_beyn_mod.NöralBeyn("ag", [6, 5, 3], lr=0.15)
        self.nn_ana = noral_beyn_mod.NöralBeyn("ana", [48, 256, 5], lr=0.12)
        # ASM op ailesi sınıflandırması için ayrı nöral beyin: nn_ana'nın
        # [rest, eat, wander, nest, console] çıkışlarıyla çakışmamalıdır.
        self.nn_asm = noral_beyn_mod.NöralBeyn("asm", [48, 256, 5], lr=0.12)
        self.sistem_bedeni = sistem_hafiza_mod.yukle()
        self._benlik_yukle(root)
        self.guvenli_dsl = sistem_hafiza_mod.GuvenliDegisimDSL()
        self.guvenli_degisim = sistem_hafiza_mod.GuvenliDegisim()
        try:
            from surum_yonetimi import SurumYoneticisi
            self.surum_yonetimi = SurumYoneticisi(root)
        except Exception:
            self.surum_yonetimi = None

        # Zamansal bağlam (S_{t-1}, E_{t-1}) NöralUstBeyn'de tutulur: ust.zamansal_guncelle()
        self.hedef_tip = hedef_tip
        self.home_world = home_world_mod.HomeWorld(
            cfg.get("environment", {})
        )
        self._home_world_signature = None
        self._asm_command_active = False
        self.uzuv_risk = False
        self.canlanma_sayisi = 0
        # Yaşam döngüsü: doğum → yaşlanma → ölüş → üreme
        cfg_yasam = self.cfg.get("yasam", {})
        self.yasam = yasam_mod.YasamDongusu(
            maks_yas_tik=int(cfg_yasam.get("maks_tik", 10_000)),
            dogum_tik=int(self.state.get("ticks", 0)),
            cocuk_siniri=int(cfg_yasam.get("cocuk_siniri", 3)),
        )
        # Ölüm bilinci için yasam referansını oz_hedef'e ver
        if hasattr(self.oz, "_yasam"):
            self.oz._yasam = self.yasam
        # Dikkat odaklama: hangi sinyal boyutları daha çok işlenecek
        self.dikkat = dikkat_mod.DikkatOdagi()
        # Sıkılma kırıcı: aynı eylemi N tik tekrarladıysa küçük novelty üretir
        self._onceki_akt = None
        self._tekrar_sayaci = 0
        # Tutarlılık denetimi sayacı (her 100 tikte bir)
        self._tutarlilik_sayaci = 0
        # Yeni dizin zorlama: organizma henüz ziyaret etmediği dizinleri takip et
        # Kalicilik: zeka/ziyaret_edilen_dizinler.json'dan yukle
        self._ziyaret_edilen_dizinler: set[str] = set()
        ziyaret_yol = self.root / "zeka" / "ziyaret_edilen_dizinler.json"
        try:
            if ziyaret_yol.exists():
                veri = json.loads(ziyaret_yol.read_text(encoding="utf-8"))
                if isinstance(veri, list):
                    self._ziyaret_edilen_dizinler = set(veri)
                    self.jour.log(
                        "ziyaret_dizinler_yuklendi",
                        adet=len(self._ziyaret_edilen_dizinler),
                    )
        except Exception:
            pass
        # Azalan getiri: aynı hedef/adımın yakın zamanda tamamlanma sayısı
        self._hedef_tamamlama_gecmisi: Dict[str, int] = {}

        # Alt sistemler
        self.decision = DecisionEngine(
            ust=ust,
            mind=mind,
            oz=oz,
            drives=drives,
            door=door,
            cfg=cfg,
            journal=journal,
            dusun=dusun,  # Faz 4: durum tahmini
            ag_beyin=self.ag_beyin,  # Ağ keşif entegrasyonu
            yasam=self.yasam,  # Yaşam döngüsü: bilgelik ve hedef başarı oranı
        )
        # Üst beyin'e ag_beyin referansını bağla (scan_hazir_mi, scan_calistir, scan_odulu_besle)
        ust.ag_beyin = self.ag_beyin
        self.reward_h = reward_mod.OdulHesaplayici(cfg)
        # Donanim sensör kesif motoru (Aşama 3)
        self.sensor_kesif_motoru = SensorKesifMotoru()
        self.son_sensor_keşif_bilgisi: Optional[Dict[str, Any]] = None
        self.lifecycle = LifecycleManager(
            mind=mind,
            ust=ust,
            journal=journal,
            door=door,
            drives=drives,
            sur=sur,
            dam=dam,
            guv=guv,
            paket_beyin=paket_beyin,
            kul=kul,
            dusun=dusun,
            olum_ok=olum_ok,
            olum_beyin=olum_beyin,
            cfg=cfg,
            root=root,
            brain_path=brain_path,
            golge_yolu=cfg.get("stage", {}).get("golge", "golge_log.jsonl"),
            journal_azami_mb=cfg.get("stage", {}).get("journal_azami_mb", 20),
            golge_azami_mb=cfg.get("stage", {}).get("golge_azami_mb", 70),
            selftrainer=selftrainer,
            status_fn=self._status,
            oz=oz,
            ziyaret_edilen_dizinler=self._ziyaret_edilen_dizinler,
        )

        # Döngü durumu
        self.tick_sleep: float = cfg.get("metabolism", {}).get("tick_seconds", 0.4)
        self.jour = journal

        # ---------- Vücut haritası: bilgisayarı kendi vücudu gibi gör ----------
        self.vucut_harita = vucut_harita_mod.VucutHaritasi(self.root)
        self.vucut_harita.komut_katalogunu_yukle()
        dağıtılan = self.vucut_harita.komutlari_parçaya_dağıt()
        self.jour.log(
            "vucut_harita_olusturuldu",
            parca_sayisi=self.vucut_harita.rapor()["parça_sayısı"],
            dagitilan_komut=dağıtılan,
        )

        # ---------- Komut öğrenme organı: sistemdeki TÜM komutları öğren ----------
        self.komut_ogrenme = komut_ogrenme_mod.KomutOgrenme(
            root=self.root,
            body=self.bod,
            vucut_harita=self.vucut_harita,
            guvenlik=self.guv,
        )
        if self.komut_ogrenme.kataloğu_yükle():
            self.jour.log(
                "komut_ogrenme_katalog_yuklendi",
                toplam_komut=self.komut_ogrenme.toplam_komut,
            )
        else:
            self.jour.log(
                "komut_ogrenme_katalog_yok",
                not_="komut_tara.py ile katalog olusturulmamis",
            )

        # Komut öğrenme kalıcılığı: önceki durumu zeka/komut_ogrenme.json'dan yükle
        komut_ogrenme_yol = self.root / "zeka" / "komut_ogrenme.json"
        if self.komut_ogrenme.yükle(komut_ogrenme_yol):
            self.jour.log(
                "komut_ogrenme_kalicilik_yuklendi",
                ogrenilen=len(self.komut_ogrenme.öğrenilen_komutlar),
                tamamlandi=self.komut_ogrenme.öğrenme_tamamlandı_mi,
            )
        else:
            self.jour.log(
                "komut_ogrenme_kalicilik_yok",
                not_="ilk baslatma, ogrenme sifirdan basliyor",
            )

        # LifecycleManager'a komut_ogrenme referansini ver (kaydet icin)
        self.lifecycle.komut_ogrenme = self.komut_ogrenme

        # Kullan'a komut_ogrenme referansini ver (help senkronizasyonu icin)
        if self.kul is not None:
            self.kul.komut_ogrenme = self.komut_ogrenme

        # Oz-hedef'e komut_ogrenme ve vucut_harita referanslarini bagla
        # (plan metrikleri icin gerekli)
        if self.oz is not None:
            self.oz.komut_ogrenme = self.komut_ogrenme
            self.oz.vucut_harita = self.vucut_harita

        # Komut beyni entegrasyonu (ayrı süreçte çalışır, komut seçimi için)
        self.komut_entegrasyon = KomutEntegrasyon(self, root=self.root, seed=args.seed if args else 7)

        self.was_danger: bool = False
        self.recent: List[tuple] = []
        self._yemek_var_ust: bool = False
        self._sinyal_ust: List[float] = []
        self._uyku_son_tik: int = 0

        # Hata takibi: son N tikteki başarısızlık sayısı per eylem
        self._hata_son_n: Dict[str, int] = {}
        self._hata_son_n_window: int = 10

        # Faz 4: durum geçiş takibi (Markov zinciri) için önceki tik bilgisi
        self._onceki_stim: Optional[str] = None
        self._onceki_act: Optional[str] = None
        self._onceki_sinyal_v: Optional[List[float]] = None
        self._son_eylem_basari = 0.0
        self._teshis_sorun_kaniti: Optional[Dict[str, Any]] = None
        self._teshis_engeller: set[str] = set()
        self._hedef_ilerleme_tik: Optional[int] = None
        self._agir_is_kuyrugu = ProcessPoolExecutor(
            max_workers=1,
        )
        self._agir_is_future: Optional[Future] = None
        self._agir_is_kilidi = threading.Lock()
        # ASM ödül takibi: işçi sürecinden gelen sonucu üst-beyine bağlamak için
        self._asm_pending: Optional[Dict[str, Any]] = None
        self._ust_ogren_cagirildi: bool = False
        # ASM dosya erişimi için kilit (arka plan iş parçacığı ile uyku
        # konsolidasyonu arasında uzuv/asm_ogren.json paylaşımı)
        self._asm_kilidi = threading.Lock()
        self._uzuv_sonuc_kuyrugu = queue.SimpleQueue()
        self._uzuv_istek_sayaci = 0
        # Kara liste önbelleği (her tikte diskten okumamak için)
        self._kara_liste: List[str] = []
        self._kara_liste_yukle()
        # Ölüm riski proaktif önlemi bayrağı (yüksek riskte keşif kısıtlanır)
        self._olum_onlemi_aktif: bool = False

    def _kara_liste_yukle(self) -> None:
        """Kara listesini zeka/kara_liste.json'dan belleğe yükler."""
        kara_path = self.root / "zeka" / "kara_liste.json"
        try:
            if kara_path.exists():
                veri = json.loads(kara_path.read_text(encoding="utf-8"))
                if isinstance(veri, list):
                    self._kara_liste = [str(k) for k in veri]
        except (OSError, ValueError):
            self._kara_liste = []

        # Faz 5: neden / kanıt üretimi
        self.neden = neden_mod.NedenUretici(self.mind, self.dusun)

        # Faz 7: dışsal geri bildirim takibi
        self._dis_sal_geribildirim: Optional[str] = None
        self._gorev_onerileri = deque(maxlen=GOREV_ONERI_SINIRI)
        self._gorev_onerileri_kilidi = threading.Lock()
        self._gorev_oneri_sayaci = 0
        self._sok_kuyrugu = deque()
        self._door_ac_talebi = False

    def teshis_sorun_kaniti_ayarla(self, kanit: Dict[str, Any]) -> None:
        """Tek kullanımlık ASM örnek kanıtını doğrular ve kaydeder."""
        if not isinstance(kanit, dict):
            raise TypeError("Teşhis sorun kanıtı dict olmalı")
        ornek_ciftler = kanit.get("ornek_ciftler")
        if not isinstance(ornek_ciftler, dict):
            raise ValueError("Teşhis sorun kanıtında ornek_ciftler olmalı")
        egitim = ornek_ciftler.get("egitim")
        dogrulama = ornek_ciftler.get("dogrulama")
        if not isinstance(egitim, list) or not egitim:
            raise ValueError("egitim boş olmayan bir liste olmalı")
        if not isinstance(dogrulama, list) or not dogrulama:
            raise ValueError("dogrulama boş olmayan bir liste olmalı")
        if any(not isinstance(row, dict) for row in egitim + dogrulama):
            raise ValueError("ASM örnekleri dict olmalı")
        engel_anahtari = kanit.get("engel_anahtari")
        if engel_anahtari is not None:
            if not isinstance(engel_anahtari, str) or not engel_anahtari:
                raise ValueError("engel_anahtari boş olmayan metin olmalı")
            self._teshis_engeller.add(engel_anahtari)

        self._teshis_sorun_kaniti = {
            "ornek_ciftler": {
                "egitim": [dict(row) for row in egitim],
                "dogrulama": [dict(row) for row in dogrulama],
            },
        }
        if engel_anahtari is not None:
            self._teshis_sorun_kaniti["engel_anahtari"] = engel_anahtari

    def teshis_engel_coz(self, engel_anahtari: str) -> bool:
        """Doğrulanmış ASM programının kilidi kaldırmasını uygular."""
        if not isinstance(engel_anahtari, str) or not engel_anahtari:
            raise ValueError("engel_anahtari boş olmayan metin olmalı")
        if engel_anahtari not in self._teshis_engeller:
            return False
        self.jour.log("teshis_engel_cozuldu", engel=engel_anahtari)
        self._teshis_engeller.remove(engel_anahtari)
        return True

    def teshis_engel_kilitli_mi(self, engel_anahtari: str) -> bool:
        """Verilen teşhis engelinin hâlâ kilitli olup olmadığını döndürür."""
        if not isinstance(engel_anahtari, str) or not engel_anahtari:
            raise ValueError("engel_anahtari boş olmayan metin olmalı")
        return engel_anahtari in self._teshis_engeller

    def _benlik_yukle(self, root: Path) -> None:
        try:
            from benlik import BenlikSnapshot
            self.benlik = BenlikSnapshot(root)
        except (ImportError, OSError) as exc:
            self.benlik = None
            self.journal.log("benlik_init_hata", hata=str(exc)[:200])
            return

        son = self.benlik.veri
        self.journal.log(
            "benlik_recall",
            son_tik=son.get("son_tik", 0),
            gelisim=len(son.get("gelisim", [])),
            asm=son.get("asm", {}),
            hedefler=son.get("hedefler", {}),
        )
        try:
            asm_bilgi = son.get("asm", {})
            if hasattr(self.oz, "otonom_kendi_hedef_uret"):
                self.oz.otonom_kendi_hedef_uret(
                    int(son.get("son_tik", 0)), {"asm": asm_bilgi}
                )
        except Exception as exc:
            self.journal.log("benlik_hedef_geri_yukle_hata", hata=str(exc)[:200])

    # ------------------------------------------------------------------ durum raporu

    def _status(self) -> Dict[str, Any]:
        """Güncel organizma durumu (günlük / ölüm kaydı için)."""
        agir_is = getattr(self, "_agir_is_future", None)
        oneriler = self._gorev_onerileri_snapshot()
        yasam = getattr(self, "yasam", None)
        return {
            "ticks": self.state.get("ticks", 0),
            "energy": round(self.drives.energy, 1),
            "hunger": round(self.drives.hunger, 1),
            "alive": self.drives.alive,
            "homeostaz": round(self.drives.homeostaz_puani(), 2),
            "hayatta_kalma": self.drives.hayatta_kalma_modu,
            "yas": yasam.yas(self.state.get("ticks", 0)) if yasam is not None else 0,
            "yasam": yasam.rapor(simdiki_tik=self.state.get("ticks", 0)) if yasam is not None else {},
            "brain_links": len(self.mind.w) if self.mind is not None else 0,
            "ust_samples": self.ust.samples,
            "agir_is": "calisiyor" if agir_is is not None and not agir_is.done() else "bos",
            "gorev_onerileri": oneriler,
        }

    def _gorev_onerileri_snapshot(self) -> List[Dict[str, Any]]:
        kilit = getattr(self, "_gorev_onerileri_kilidi", None)
        if kilit is not None and hasattr(kilit, "__enter__"):
            with kilit:
                return [dict(oneri) for oneri in self._gorev_onerileri]
        return [dict(oneri) for oneri in getattr(self, "_gorev_onerileri", [])]

    def _gorev_onerisi_var(self) -> bool:
        kilit = getattr(self, "_gorev_onerileri_kilidi", None)
        if kilit is not None and hasattr(kilit, "__enter__"):
            with kilit:
                return bool(self._gorev_onerileri)
        return bool(getattr(self, "_gorev_onerileri", []))

    def _gorev_onerisi_tokenlari(self) -> List[str]:
        oneriler = self._gorev_onerileri_snapshot()
        if not oneriler:
            return []
        son = oneriler[-1]
        tokenlar = ["oneri:var", "oneri_turu:" + son["tur"]]
        kelimeler = dict.fromkeys(
            re.findall(r"\w+", son["metin"].casefold())
        )
        for kelime in kelimeler:
            if len(tokenlar) >= 6:
                break
            tokenlar.append("oneri_kelime:" + kelime[:24])
        return tokenlar

    def _gorev_onerisi_ekle(self, metin: Any, tik: int, tur: str) -> bool:
        if not isinstance(metin, str) or not metin.strip():
            self.jour.log(
                "door_oneri_reddedildi", neden="bos_veya_metinsel_degil",
                tur=tur, tik=tik,
            )
            return False
        metin = metin.strip()
        if len(metin) > GOREV_ONERI_METIN_SINIRI:
            self.jour.log(
                "door_oneri_reddedildi", neden="fazla_uzun",
                karakter=len(metin), tur=tur, tik=tik,
            )
            return False

        with self._gorev_onerileri_kilidi:
            eski = (
                self._gorev_onerileri.popleft()
                if len(self._gorev_onerileri) == GOREV_ONERI_SINIRI
                else None
            )
            self._gorev_oneri_sayaci += 1
            oneri = {
                "id": self._gorev_oneri_sayaci,
                "tur": tur,
                "metin": metin,
                "tik": int(tik),
                "durum": "bekliyor",
            }
            self._gorev_onerileri.append(oneri)
        if eski is not None:
            self.jour.log(
                "door_oneri_kuyruk_tasti", dusen_id=eski["id"], tik=tik
            )
        self.jour.log(
            "door_oneri_alindi", oneri_id=oneri["id"], tur=tur,
            karakter=len(metin), tik=tik,
        )
        return True

    def _door_kuyrugunu_isle(self, tik: int) -> None:
        if self.door is None:
            return
        while True:
            try:
                mesaj = self.door.queue.get_nowait()
            except queue.Empty:
                break

            if isinstance(mesaj, dict):
                if mesaj.get("type") == "gorev_onerisi":
                    self._gorev_onerisi_ekle(mesaj.get("text"), tik, "gorev")
                elif mesaj.get("type") == "gossip_ack":
                    self.jour.log("gossip_ack", **mesaj)
                else:
                    self.jour.log("door_msg", **mesaj)
            elif isinstance(mesaj, str) and mesaj.startswith("feedback:"):
                fb = mesaj.split(":", 1)[1]
                self._dis_sal_geribildirim = fb
                self.jour.log("door_feedback_isle", deger=fb, tik=tik)
            elif isinstance(mesaj, str) and mesaj.startswith("shock:"):
                try:
                    miktar = float(mesaj.split(":", 1)[1])
                except ValueError:
                    miktar = float("nan")
                if not math.isfinite(miktar) or not 0 <= miktar <= 200:
                    self.jour.log(
                        "sok_reddedildi", miktar=str(mesaj[6:])[:40],
                        neden="gecersiz_miktar", tik=tik,
                    )
                elif len(self._sok_kuyrugu) >= SOK_KUYRUK_SINIRI:
                    self.jour.log(
                        "sok_reddedildi", miktar=miktar,
                        neden="kuyruk_dolu", tik=tik,
                    )
                else:
                    self._sok_kuyrugu.append({
                        "miktar": miktar,
                        "istendi_tik": tik,
                        "ertelendi": False,
                    })
                    self.jour.log(
                        "sok_beklede", miktar=miktar,
                        E=round(self.drives.energy, 1),
                        H=round(self.drives.hunger, 1), tik=tik,
                    )
            elif mesaj == "ac":
                self._door_ac_talebi = True
                self.jour.log("door_ac_alindi", tik=tik)
            elif isinstance(mesaj, str) and mesaj.startswith("gorev:"):
                self._gorev_onerisi_ekle(
                    mesaj[len("gorev:"):], tik, "gorev"
                )
            elif isinstance(mesaj, str) and mesaj.startswith("door_inbox:"):
                metin = mesaj[len("door_inbox:"):]
                if metin.startswith("gorev:"):
                    self._gorev_onerisi_ekle(
                        metin[len("gorev:"):], tik, "gorev"
                    )
                else:
                    self._gorev_onerisi_ekle(metin, tik, "mesaj")
            else:
                self.jour.log(
                    "door_mesaj_yoksayildi",
                    tur=type(mesaj).__name__,
                    onizleme=str(mesaj)[:100],
                    tik=tik,
                )

        self._soklari_isle(tik)

    def _soklari_isle(self, tik: int) -> None:
        while self._sok_kuyrugu:
            sok = self._sok_kuyrugu[0]
            karar_puani = None
            karar = "bekle"
            yemek_var = None
            if self.guv is not None:
                yemek_var = bool(self.bod.find_food())
                karar, karar_puani = self.guv.karar_ver(
                    self.drives.energy,
                    self.drives.hunger,
                    sok["miktar"],
                    yemek_var,
                )

            if karar != "uygula":
                if not sok["ertelendi"]:
                    self.jour.log(
                        "sok_ertelendi", miktar=sok["miktar"],
                        puan=(round(karar_puani, 4)
                              if karar_puani is not None else None),
                        yemek=yemek_var,
                        neden=("guvenlik_modeli_yok" if self.guv is None
                               else "guvenlik_modeli_bekle_dedi"),
                        tik=tik,
                    )
                    sok["ertelendi"] = True
                break

            once = float(self.drives.energy)
            uygulanacak = min(sok["miktar"], max(0.0, once - 1.0))
            if sok["miktar"] > 0 and uygulanacak <= 0:
                break
            self.drives.energy = max(0.0, once - uygulanacak)
            self._sok_kuyrugu.popleft()
            self.jour.log(
                "sok_uygulandi", miktar=uygulanacak,
                istenen_miktar=sok["miktar"],
                E_once=round(once, 1), E=round(self.drives.energy, 1),
                puan=(round(karar_puani, 4)
                      if karar_puani is not None else None),
                bekleme_tik=tik - sok["istendi_tik"], tik=tik,
            )

    def _saglik_snapshot_yaz(self, tik: int) -> None:
        from collections import Counter

        yol = self.root / "zeka" / "saglik.json"
        yol.parent.mkdir(parents=True, exist_ok=True)
        agir_is = getattr(self, "_agir_is_future", None)
        veri = {
            "surum": 1,
            "zaman": time.time(),
            "tik": tik,
            "durum": self._status(),
            "son_eylem": self.state.get("last", "-"),
            "tekrar_sayaci": int(self._tekrar_sayaci),
            "en_cok_son_eylemler": dict(Counter(self.mind.recent_actions).most_common(8)),
            "agir_is": "calisiyor" if agir_is is not None and not agir_is.done() else "bos",
            "moduller": {
                "atolye": self.atolye is not None,
                "uyku": self.uyku is not None,
                "ust_beyin": self.ust is not None,
                "dusunme": self.dusun is not None,
                "benlik": getattr(self, "benlik", None) is not None,
                "kapı": self.door is not None,
            },
            "hata_sayilari": dict(sorted(self._hata_son_n.items())),
        }
        tmp = yol.with_suffix(".tmp")
        tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(yol)

    # ------------------------------------------------------------------ tek tik

    def tik_at(self) -> bool:
        """Tek tik döngüsü. False dönerse organizma ölmüştür / durdurulmuştur."""
        tik = self.state.get("ticks", 0)
        tik += 1
        self.state["ticks"] = tik
        # Bu tikte üst-beyin öğrenmesi zaten ASM sonucundan çağrıldıysa atla
        self._ust_ogren_cagirildi = False
        self._uzuv_sonuclarini_isle(tik)
        if tik % 50 == 0:
            try:
                self._saglik_snapshot_yaz(tik)
                self.jour.log("heartbeat", **self._status())
            except Exception as exc:
                self.jour.log("heartbeat_hata", hata=str(exc)[:200])

        if tik and tik % 1000 == 0:
            try:
                bio = oz_biyografi_mod.OzBiyografi(self.root / "journal.jsonl")
                rapor = bio.rapor_uret(tik, oz_durum=self.oz.durum())
                self.jour.log("oz_biyografi_raporu", tik=tik)

                # Değer profili ve mizacı deneyime göre ayarla (öğrenme oranı: 0.01)
                ayar = bio.deger_ayarlari()
                lr = 0.01
                if self.ust is not None:
                    for k, v in (ayar.get("deger_profili") or {}).items():
                        if k in self.ust.deger_profili:
                            eski = float(self.ust.deger_profili[k])
                            self.ust.deger_profili[k] = round(max(0.0, min(1.0, eski + v * lr)), 3)
                    for k, v in (ayar.get("mizac") or {}).items():
                        if k in self.ust.mizac:
                            eski = float(self.ust.mizac[k])
                            self.ust.mizac[k] = round(max(0.0, min(1.0, eski + v * lr)), 3)

                    # Değer profili ve mizacı oz_hedef'e de yansıt (hedef önceliği için)
                    if hasattr(self.oz, "deger_profili"):
                        self.oz.deger_profili = dict(self.ust.deger_profili)
                    if hasattr(self.oz, "mizac"):
                        self.oz.mizac = dict(self.ust.mizac)

                    # Değer profilini diske kalıcılaştır
                    if hasattr(self.oz, "_deger_kaydet"):
                        self.oz._deger_kaydet()

                    self.jour.log(
                        "oz_biyografi_deger_ayarlari",
                        deger_profili=ayar.get("deger_profili"),
                        mizac=ayar.get("mizac"),
                        not_=ayar.get("not"),
                    )

                    # Meta-hedef: kendi hedef üretme sistemini sorgula
                    try:
                        if hasattr(self.oz, "hedef_sistemi_sorgula"):
                            meta_sonuc = self.oz.hedef_sistemi_sorgula(
                                tik,
                                biyografi_raporu={"rapor": rapor},
                            )
                            self.jour.log(
                                "oz_meta_hedef_sorgulama",
                                **meta_sonuc,
                            )
                    except Exception as exc:
                        self.jour.log("oz_meta_hedef_hata", hata=str(exc)[:200])
            except Exception as exc:
                self.jour.log("oz_biyografi_hata", hata=str(exc)[:200])
        if self.kul is not None:
            self.hedef_tip = (self.kul.hedef or {}).get("tip")

        # ---------- 0. Metabolizma (enerji harcaması + açlık artışı) ----------
        self.drives.tick()

        # Yaşam döngüsü kontrolü: yaş sınırı veya enerji bitişi
        olum_sebe = self.yasam.sonuclandi(self.drives, tik)

        # ---------- Miras periyodik güncelleme ----------
        try:
            if hasattr(self.oz, "miras_guncelle"):
                self.oz.miras_guncelle(tik, yasam=self.yasam)
            # ---------- Yaşam İsteği: değerli miras varsa yaşamak için motive ----------
            try:
                md = self.miras.miras_degeri()
                if md > 0.5:
                    # Değerli miras var → yaşam isteği hafif artar (mirası geçirmek için yaşamak gerekir)
                    self.drives.yasam_istegi_guncelle(
                        0.01 * md, "miras_degeri_yuksek"
                    )
                # Ölüm riski yüksekse yaşam isteğini azalt (ölüm bilinci)
                try:
                    risk = self.miras.olum_risk_sinyali(self.drives, self.yasam)
                    if risk > 0.6:
                        self.drives.yasam_istegi_guncelle(
                            -0.02 * risk, "olum_riski_yuksek"
                        )
                except Exception:
                    pass
            except Exception:
                pass
        except Exception:
            pass

        # ---------- Üreme (çoğalma) ----------
        # Yüksek enerji, düşük açlık, ergen yaş, çocuk sınırı ve yeterli bilgelik
        # olduğunda organizma bir cocuk üretebilir. Üreme enerji maliyetlidir ve
        # anne'nin mirasini cocuga aktarir.
        try:
            if self.yasam.ureme_mumkun_mu(self.drives, tik):
                ucret = float(self.cfg.get("metabolism", {}).get("ureme_maliyet", 60.0))
                if self.drives.energy > ucret + self.drives.pain_threshold:
                    cocuk_no = self.yasam.arttir_cocuk(
                        anne_oz_hedef=self.oz,
                        anne_deger_profili=getattr(self.drives, "mood", None),
                    )
                    self.drives.spend(ucret)
                    self.miras.guncelle_hedefler(
                        getattr(self.oz, "hedef_deposu", [])
                        if hasattr(self.oz, "hedef_deposu")
                        else []
                    )
                    self.miras.kaydet()
                    self.jour.log(
                        "ureme",
                        cocuk_no=cocuk_no,
                        tik=tik,
                        yas=self.yasam.yas(tik),
                        enerji=self.drives.energy,
                        ucret=ucret,
                        **self._status(),
                    )
                    # Üreme sonrasi yorgunluk: biraz dinlenme gerekir
                    self.drives.yasam_istegi_guncelle(
                        0.02, "ureme_basarili"
                    )
        except Exception:
            pass

        # ---------- Ölüm beyni: proaktif risk denetimi ----------
        # Ölüm gerçekleşmeden önce yüksek riskte önlem al: keşfi kısıtla,
        # güvenli moda geç ve checkpoint yap. Bu, ölüm sonrası tepkiye göre
        # erken müdahale sağlar.
        try:
            risk = self.miras.olum_risk_sinyali(self.drives, self.yasam)
            if risk > 0.8 and not self.drives.hayatta_kalma_modu:
                self.jour.log(
                    "olum_riski_proaktif",
                    risk=round(risk, 3),
                    tik=tik,
                    yas=self.yasam.yas(tik),
                    enerji=self.drives.energy,
                    aciklik=self.drives.hunger,
                )
                # Hayatta kalma moduna zorla: sadece temel eylemler
                self._olum_onlemi_aktif = True
                self.drives.yasam_istegi_guncelle(
                    -0.05, "olum_riski_kritik_onlem"
                )
        except Exception:
            pass

        if olum_sebe == "enerji_bitisi" and not self.drives.alive:
            # Maksimum canlanma sayısı aşıldığında enerji bitişi kalıcı olur
            max_canlanma = int(self.cfg.get("metabolism", {}).get("max_canlanma", 3))
            if self.canlanma_sayisi >= max_canlanma:
                self.yasam.kaydet_olum("enerji_bitisi", tik)
                self.jour.log(
                    "olum",
                    sebep="enerji_bitisi_canlanma_siniri",
                    canlanma_sayisi=self.canlanma_sayisi,
                    yas=self.yasam.yas(tik),
                    **self._status(),
                )
                # ---------- Son söz: ölüm anındaki final yansıma ----------
                try:
                    mood = self.drives.mood
                    son_dusunce = (
                        f"Yaşam sona erdi (canlanma hakkı bitti, #{self.canlanma_sayisi}). "
                        f"Son durum: mutluluk={mood.get('mutluluk',0)}, "
                        f"korku={mood.get('korku',0)}, "
                        f"bilgelik={self.yasam.bilgelik:.2f}, "
                        f"cocuk={self.yasam.cocuk_sayisi}."
                    )
                    self.miras.ekle_ders(
                        "son_dusunce",
                        son_dusunce,
                        onem=1.0,
                    )
                    self.miras.kaydet()
                    self.jour.log(
                        "son_dusunce",
                        sebep="enerji_bitisi_canlanma_siniri",
                        icerik=son_dusunce,
                        tik=tik,
                    )
                except Exception:
                    pass
                return False  # kalıcı ölüm: canlanma hakkı bitti
            metabolism = self.cfg["metabolism"]
            self.drives.energy = float(metabolism["energy_start"])
            self.drives.hunger = float(metabolism.get("hunger_start", 10))
            self.canlanma_sayisi += 1
            self.yasam.kaydet_olum("enerji_bitisi", tik)
            # ---------- Yakın-ölüm deneyimi: mirasa ders olarak kaydet ----------
            try:
                self.miras.ekle_ders(
                    "yakın_olum",
                    f"enerji bitti ve canlanıldı (canlanma #{self.canlanma_sayisi}, tik {tik}, yaş {self.yasam.yas(tik)})",
                    onem=0.7,
                )
                self.miras.kaydet_olum(
                    sebep="enerji_bitisi_canlanma",
                    tik=tik,
                    yas=self.yasam.yas(tik),
                    cocuk_sayisi=self.yasam.cocuk_sayisi,
                )
                self.miras.kaydet()
            except Exception:
                pass
            # ---------- Yaşam İsteği: canlanma sonrası geçici temkin ----------
            self.drives.canlanma_sonra_etki(
                sure_tik=50, temkin_artisi=0.15
            )
            self.jour.log(
                "canlanma",
                sayi=self.canlanma_sayisi,
                sebep="enerji_bitisi",
                yas=self.yasam.yas(tik),
                yasam_istegi=self.drives.yasam_istegi_degeri,
                **self._status(),
            )
        self.mind.working_sindir()
        # Beden/ dünya döngüsü: yemek regrow, tohum yönetimi, valf kontrolü
        self.bod.tick(energy=self.drives.energy)
        self.atolye.tikla(tik)
        world_cfg = self.cfg.get("world", {})
        # Yaş etkisi: yaşlı organizmanın metabolizması daha hızlı çalışır
        # (enerji decay'i artar). Maks yaşta %50 daha hızlı.
        yas_orani = 0.0
        if self.yasam is not None:
            try:
                yas = float(self.yasam.yas(tik))
                maks = float(self.yasam.maks_yas_tik)
                if maks > 0:
                    yas_orani = max(0.0, min(1.0, yas / maks))
            except Exception:
                yas_orani = 0.0
        yas_etkisi = 1.0 + yas_orani * 0.5
        self.drives.decay_factor = (
            float(world_cfg.get("shelter_factor", 1.0)) * yas_etkisi
            if self.bod.has_nest()
            else yas_etkisi
        )
        self._yerel_surecleri_izle(tik)
        self._kaynak_baskisini_yonet()
        if tik % 10 == 0:
            self._ag_envanteri_guncelle()
        if getattr(self.sur, "eksik", False):
            self.drives.decay_factor *= self.sur.dusman
        self._uzuv_riskini_guncelle(tik)
        if tik and tik % 200 == 0:
            self.sistem_bedeni = sistem_hafiza_mod.tazele(self.sistem_bedeni)
        self._uykuyu_denetime_al(tik)
        self._beden_duyularini_olcer(tik)
        self._yemek_var_ust = (
            bool(self.bod.find_food()) if self.drives.needs_food else False
        )
        # ---------- Yaşam durumu periyodik günlüğü (web paneli için) ----------
        if tik and tik % 100 == 0:
            try:
                self.jour.log(
                    "yasam_durum",
                    tik=tik,
                    yas=self.yasam.yas(tik),
                    bilgelik=self.yasam.bilgelik,
                    deneyim_sayisi=len(self.yasam.deneyim_kaydi),
                    hedef_basari_orani=(
                        self.yasam.hedef_basarisiyari["basarili"]
                        / max(1, self.yasam.hedef_basarisiyari["toplam"])
                    ),
                    cocuk_sayisi=self.yasam.cocuk_sayisi,
                    cocuk_siniri=self.yasam.cocuk_siniri,
                )
            except Exception:
                pass
        if tik and tik % 200 == 0:
            self._guvenli_dsl_denetle(tik)
            try:
                b_buda = self.mind.belleği_buda()
                self.jour.log("bellek_budama", **b_buda)
            except Exception as exc:
                self.jour.log("bellek_budama_hata", hata=str(exc)[:200])
        if tik % 100 == 0 and self.aelaan is not None:
            uyku_konsolidasyonu()

        # ---------- 1. Sinyal toplayıcı ----------
        stim = self._topla_sinyal()                    # string for brain.decide()
        stim_ust = self._topla_sinyal_ust()            # numeric for ust.sec()
        stim_ust = self.dikkat.guncelle(
            self.drives, stim_ust
        )  # dikkat odaklama: boyutlara agirlik
        self._sinyal_ust = stim_ust                    # store for upper-brain learning

        # Algı → teşhis: ham sinyalden 16 boyutlu özüt üret ve üst beynin
        # donanım/yazılım/ağ kararına bağla.
        if self.dusun is not None and hasattr(self.dusun, "teshis_yap"):
            try:
                teshis_sonucu = self.dusun.teshis_yap(
                    stim_ust,
                    onceki_sinyal_v=self._onceki_sinyal_v,
                    son_eylem_basari=self._son_eylem_basari,
                )
                if hasattr(self.ust, "teshis_isle"):
                    teshis_islem = self.ust.teshis_isle(
                        teshis_sonucu,
                        self._teshis_sorun_kaniti,
                    )
                    if teshis_islem.get("kanit_tukendi") is True:
                        self._teshis_sorun_kaniti = None
                    self.jour.log(
                        "teshis",
                        ana_sinif=teshis_sonucu["ana_sinif"],
                        alt_sinif=teshis_sonucu["alt_sinif"],
                        islem=teshis_islem.get("islem"),
                        cozuldu=teshis_islem.get("cozuldu"),
                    )
            except Exception as _e:
                self.jour.log("teshis_hata", hata=str(_e)[:200])

        # ---------- Faz 4: durum geçiş kaydı ----------
        # (onceki_sinyal_v, onceki_act) -> su anki stim_ust geçişini kaydet
        if (
            self.dusun is not None
            and self._onceki_sinyal_v is not None
            and self._onceki_act is not None
        ):
            self.dusun.observe_gecis(
                self._onceki_sinyal_v,
                self._onceki_act,
                stim_ust,
            )

        # ---------- 2. Alt beyin karar ----------
        # (3) Epsilon/lr'yi iç duruma göre dinamik ayarla (bağlama bazlı keşif)
        try:
            self.mind.update_dynamic_params(self.drives)
        except Exception:
            pass
        feasible = self._hesapla_feasible()
        door_ac_requested = self._door_ac_talebi
        kutu_ac_adaylari = []
        if door_ac_requested:
            kutu_ac_adaylari = self.bod.kutu_listesi()
            if kutu_ac_adaylari:
                if "eat" not in feasible:
                    feasible.append("eat")
            else:
                self._door_ac_talebi = False
                door_ac_requested = False
                self.jour.log("door_ac_bos", tik=tik)
        # (4) Düşünme tahmini ile eyleme yönlü ödül iyileştirme
        dusun_bonus = 0.0
        dusun_act = None
        if self.dusun is not None:
            try:
                _t, _s = self.dusun.dusun_ve_sec(self._sinyal_ust, feasible)
                if _t is not None:
                    dusun_act = _t
                    dusun_bonus = float(_s) * 0.5  # tahmin skorunun yarısı kadar bonus
            except Exception:
                pass
        act = self.mind.decide(stim, feasible, dusun_bonus=dusun_bonus,
                               dusun_act=dusun_act) if feasible else "rest"

        # ---------- 3. Üst beyin override ----------
        self.decision.asm_son = None
        self.decision.sec_override(stim_ust, epsilon=self._epsilon_tik())
        # Fix #4: İcrası olmayan komutları maskele (ağırlık boyutlarını bozmadan).
        # Bu komutlar KOMUTLAR listesinde kalır ama override olarak seçilemez.
        _UNUNARILANMIS = {
            ust_beyn_mod.KOMUT_GOSSIP,
            ust_beyn_mod.KOMUT_KOD_DUZENLE,
        }
        if (
            self.decision.override_aktif
            and self.decision.komut_ust in _UNUNARILANMIS
        ):
            self.jour.log(
                "ust_override_maske",
                komut=self.decision.komut_ust,
                neden="icra_yok",
            )
            self.decision._komut_ust = ust_beyn_mod.KOMUT_YOK
            self.decision._idx_ust = ust_beyn_mod.KOMUT_INDEKSI[
                ust_beyn_mod.KOMUT_YOK
            ]
            self.decision._override_aktif = False
        # GERÇEKTEN uygulanan komut (reddedilme / ε-keşif sonrası): E_{t-1} ve ΔS tahmin hatası için.
        _eu = getattr(self.ust, "eylem_uygulandi", None)
        if _eu is not None:
            _eu(self.decision.idx_ust)
        asm_requested = (
            self.decision.override_aktif
            and self.decision.komut_ust == ust_beyn_mod.KOMUT_ASM_OGREN
        )
        asm_new_request = asm_requested and not self._asm_command_active
        self._asm_command_active = asm_requested
        if self.decision.override_aktif:
            self.jour.log(
                "ust_beyn_override",
                komut=self.decision.komut_ust,
                idx=self.decision.idx_ust,
                guven=round(self.decision.guven_ust, 3),
                kaynak=self.decision.kaynak_ust,
            )
            # Komut ömrünü başlat: 3 tik
            self.ust.komut_ayarla(
                self.decision.komut_ust, self.decision.idx_ust, sure=3
            )

            # Override komutuna göre feasible'ı kısıtla / genişlet.
            # asm_ogren override'ı act'i "rest" yapmaz — alt beyin cmd: eylemini
            # seçebilir (GitHub/taslak sürümle uyumlu).
            feasible, act = self.decision.duzenle_feasible(stim, feasible, act, sinyal_sayisal=stim_ust)

            # Komut kullanımı (cmd:) zorlamalı keşif: override aktifken bile
            # periyodik olarak bir cmd: eylemi denensin. Bu, komut öğrenme
            # döngüsünü başlatır ve web panelindeki kullanım verilerini doldurur.
            if tik and tik % 25 == 0:
                self.jour.log(
                    "forced_cmd_tick",
                    tick=tik,
                    override=self.decision.komut_ust,
                    override_aktif=self.decision.override_aktif,
                    feasible_len=len(feasible),
                    feasible_cmd=[a for a in feasible if isinstance(a, str) and a.startswith("cmd:")],
                )
                # cmd: eylemleri doğrudan kul'den al (tehlike filtresi
                # sonrası feasible'dan düşmüş olabilir)
                cmd_actions = []
                if self.kul is not None:
                    try:
                        kesif = getattr(self.kul, "kesif_eylemleri", None)
                        if callable(kesif):
                            cmd_actions = [a for a in kesif() if isinstance(a, str) and a.startswith("cmd:")]
                    except Exception:
                        cmd_actions = []
                if cmd_actions:
                    import random
                    act = self.mind.rng.choice(cmd_actions)
                    self.jour.log(
                        "forced_cmd_keşif", action=act, interval=25,
                        override=self.decision.komut_ust,
                    )
        else:
            # Özhedef entegrasyonu (override yokken)
            # ACIL seviye hedefleri: hayatta kalma eylemleri (enerji kritik, acı)
            if self.drives.in_danger:
                if "eat" not in [g.get("eylem") for g in self.oz.hedef_deposu[HedefSeviyesi.ACIL]]:
                    self.oz.gecici_hedef_ekle(HedefSeviyesi.ACIL, {
                        "tip": "acil_yem",
                        "aciklama": "enerji kritikte acil yemek gerekiyor",
                        "eylem": "eat",
                    })
                if self.drives.energy < self.drives.pain_threshold * 0.5:
                    if "rest" not in [g.get("eylem") for g in self.oz.hedef_deposu[HedefSeviyesi.ACIL]]:
                        self.oz.gecici_hedef_ekle(HedefSeviyesi.ACIL, {
                            "tip": "acil_dinlen",
                            "aciklama": "enerji kritik seviyede acil dinlenme",
                            "eylem": "rest",
                        })

            oz_h = self.oz.mevcut_hedef()
            hedef_bonus = 0.0
            hedef_act = None
            if oz_h and oz_h.get("tip") == "novel_eylem":
                eylem = oz_h.get("eylem")
                if eylem and eylem not in feasible:
                    feasible.append(eylem)
                    self.jour.log("oz_hedef_eklendi", **oz_h)
                if eylem in feasible:
                    hedef_bonus = 0.15
                    hedef_act = eylem
            act = self.mind.decide(
                stim, feasible, dusun_bonus=hedef_bonus, dusun_act=hedef_act
            ) if feasible else "rest"
            if oz_h and oz_h.get("tip") == "novel_eylem" and oz_h.get("eylem") == act:
                self.oz.hedef_secildi(act)

            # Sağlıklı durumda yerel keşif daha sık; ağ görevleri varsayılan
            # keşif aralığını korur ve kendiliğinden yoğunlaştırılmaz.
            kesif_araligi = self._kesif_araligi()
            if tik and tik % kesif_araligi == 0 and len(feasible) > 1:
                digerleri = [a for a in feasible if a != act]
                if digerleri:
                    import random
                    act = self.mind.rng.choice(digerleri)
                    self.jour.log(
                        "forced_explore", action=act, interval=kesif_araligi
                    )

        feasible, act = self._beslenmeyi_sinirla(stim, feasible, act)
        if door_ac_requested:
            act = "eat"

        # ---------- 4. Çalışma belleği ----------
        if self.mind is not None:
            self.mind.working_remember(stim, act)

        # ---------- 5. Eylem öncesi fotoğraf ----------
        _enerji_once = float(self.drives.energy)
        _aclik_once = float(self.drives.hunger)
        self._budanan_ust = 0
        self._bag_once_ust = len(self.mind.w) if self.mind is not None else 0

        path: Optional[str] = None
        pred: Optional[float] = None
        veto: float = 0.0

        if act == "eat":
            food = (
                kutu_ac_adaylari
                if door_ac_requested
                else self.bod.find_food()
            )
            if food:
                kcfg = self.cfg.get("kurallar") or self.cfg
                damak_ok = (
                    self.dam is not None and getattr(self.dam, "ok", False)
                )
                epsilon = 0.0 if door_ac_requested else 0.15
                path = (
                    self.dam.sec(
                        food,
                        kcfg,
                        epsilon=epsilon,
                        energy_room=max(
                            0.0,
                            self.drives.energy_cap - self.drives.energy,
                        ),
                    )
                    if damak_ok
                    else __import__("random").choice(food)
                )
                if path and self.bod.kutu_yolu(path) and self.dam is not None:
                    pred = self.dam.tahmin(
                        damak_mod.ozellikler(path.split("/")[-1], kcfg, path=path)
                    )
            else:
                # Yemek yok: boş deneme
                res_eat = {
                    "obs": "yemek yok",
                    "kind": "file",
                    "novel": 0,
                    "gain": 0,
                    "relief": 0,
                    "unlock": [],
                }

        # ---------- 6. Eylem yürütme ----------
        res: Dict[str, Any] = {"obs": "", "kind": "act", "novel": 0, "gain": 0}
        try:
            if asm_new_request:
                self.decision.asm_son = self._asm_ogren_komutunu_baslat()
                # ASM ayrı işçide çalışır; sonucu kuyruktan gelince ödülü o karara bağla
                self._asm_pending = {
                    "stim": list(self._sinyal_ust),
                    "idx": self.decision.idx_ust,
                    "komut": self.decision.komut_ust,
                    "istek_id": self._uzuv_istek_sayaci,
                    "tik": tik,
                }
                # Bu tikte ust.ogren çağrılmasın; sonuç kuyruktan gelince çağrılacak
                self._ust_ogren_cagirildi = True
            if act == "katalogla":
                res = self.tez.calistir_bir(tik)
                self.bod.last_cost = body_mod.Body.COSTS.get("katalogla", 3)
            elif act == "nedir":
                res = self.tez.nedir_bir(self.paket_beyin)
                self.bod.last_cost = body_mod.Body.COSTS.get("nedir", 2)
            elif act == "konum":
                res = self.tez.konum_bir()
                self.bod.last_cost = body_mod.Body.COSTS.get("konum", 2)
            elif act == "birak":
                deneme = getattr(self.kul, "hedef_deneme", 0) if self.kul else 0
                veto = 1.0 if deneme >= 2 else -1.0
                res = {
                    "obs": "bıraktı (%s, deneme=%d)" % (self.hedef_tip, deneme),
                    "kind": "birak",
                    "novel": 0,
                    "gain": 0,
                }
                self.jour.log("birak", hedef=self.hedef_tip, deneme=deneme)
                if self.kul is not None:
                    self.kul.birak()
                self.bod.last_cost = 0
            elif act.startswith("cmd:") or act.startswith("help:"):
                if self.kul is not None:
                    res = self.kul.uygula(act)
                else:
                    res = {"dogru": False, "cost": 2, "gain": 0}
                res["hedef_tip"] = res.get("hedef_tip") or self.hedef_tip
                self.bod.last_cost = float(res.get("cost", 2))
                self.meta.transfer(
                    dogru=res.get("dogru"),
                    komut_tehlike=res.get("komut_tehlike", 0.0),
                    komut_tip=res.get("komut_tip"),
                )
                # Komut beyni öğrenmesi (ayrı süreçte çalışır, komut seçimi için)
                if self.komut_entegrasyon is not None:
                    _basarili = bool(res.get("dogru", False))
                    _odul = float(res.get("gain", 0.0)) - float(res.get("cost", 0.0))
                    self.komut_entegrasyon.ogren(
                        act, _basarili, _odul, intent=self.hedef_tip or ""
                    )
            elif act == "atolye":
                res = self.atolye.eylem(self.atolye.sec_is(), None)
                self.bod.last_cost = body_mod.Body.COSTS.get("atolye", 1)
            elif act == "cocuk_olustur":
                # Köprü veto kontrolü: hedef köprüsü cocuk_olustur'u engelliyorsa iptal et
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
                                          tik=tik)
                    except Exception:
                        pass

                if kopru_veto:
                    act = "rest"
                    self.jour.log("ureme_engellendi_kopru_veto", tik=tik)
                elif self.yasam.ureme_mumkun_mu(self.drives, tik):
                    once = float(self.drives.energy)
                    self.drives.energy = max(0.0, once - 40.0)  # üreme maliyeti
                    cocuk_no = self.yasam.arttir_cocuk(
                        anne_oz_hedef=self.oz,
                        anne_deger_profili=dict(self.oz.deger_profili),
                    )
                    res = {
                        "obs": "cocuk_olusturuldu",
                        "kind": "ureme",
                        "novel": 1,
                        "gain": 0,
                        "cocuk_id": "cocuk_%d_t%d" % (cocuk_no, tik),
                        "enerji_once": round(once, 1),
                        "enerji_sonra": round(self.drives.energy, 1),
                    }
                    self.jour.log(
                        "cocuk_olusturuldu",
                        cocuk_id=res["cocuk_id"],
                        anne_enerji_once=once,
                        anne_enerji_sonra=self.drives.energy,
                        cocuk_sayisi=self.yasam.cocuk_sayisi,
                        tik=tik,
                    )
                    self.bod.last_cost = 40.0
                else:
                    res = {
                        "obs": "ureme_yonetsel_red",
                        "kind": "ureme",
                        "novel": 0,
                        "gain": 0,
                        "neden": "enerji_aclik_yas_cocuk_siniri",
                    }
                    self.bod.last_cost = 1.0
                    self.jour.log(
                        "ureme_red",
                        enerji=self.drives.energy,
                        acik=self.drives.hunger,
                        yas=self.yasam.yas(tik),
                        cocuk=self.yasam.cocuk_sayisi,
                        sinir=self.yasam.cocuk_siniri,
                        tik=tik,
                    )
            elif act == "eat" and not path:
                res = {
                    "obs": "yemek yok",
                    "kind": "file",
                    "novel": 0,
                    "gain": 0,
                    "relief": 0,
                    "unlock": [],
                }
                self.bod.last_cost = body_mod.Body.COSTS.get("eat", 2)
            else:
                res = self.bod.perform(act, path=path)
        except Exception as e:
            import traceback

            tb = traceback.format_exc(limit=3)
            self.jour.log(
                "hata",
                act=act,
                err=type(e).__name__,
                msg=str(e)[:200],
                iz=tb[-400:],
            )
            self.bod.last_cost = body_mod.Body.COSTS.get(act, 2)
            res = {
                "obs": "eylem bozuldu: %s" % type(e).__name__,
                "kind": "hata",
                "novel": 0,
                "gain": 0,
            }

        if isinstance(res, dict) and "ornek_ciftler" in res:
            try:
                kanit = {
                    "ornek_ciftler": res["ornek_ciftler"],
                }
                if "engel_anahtari" in res:
                    kanit["engel_anahtari"] = res["engel_anahtari"]
                self.teshis_sorun_kaniti_ayarla(kanit)
                self.jour.log("teshis_sorun_kaniti_alindi")
            except (TypeError, ValueError) as _e:
                self.jour.log(
                    "teshis_sorun_kaniti_hata",
                    hata=str(_e)[:200],
                )

        self.state["last"] = act
        if door_ac_requested:
            self._door_ac_talebi = False
            self.jour.log(
                "door_ac_sonuc", ok=bool(res.get("kutu")),
                dosya=path, obs=str(res.get("obs", ""))[:180], tik=tik,
            )

        # --- Yeni dizin zorlama: explore:<ad> eylemlerini takip et ---
        if isinstance(act, str) and act.startswith("explore:"):
            _dizin_adi = act.split(":", 1)[-1]
            self._ziyaret_edilen_dizinler.add(_dizin_adi)

        # ---------- Yeni: Bu bilgisayarın bedeni (Aşama 8) ----------
        # Beden duyularının sonuçlarını okuyup drives'e aktar, böylece
        # organizmanın iç durumu bu bilgisayarın fiziksel durumuna bağlanır.
        if isinstance(res, dict) and isinstance(act, str):
            import re
            _obs = str(res.get("obs", ""))
            _insan = self.drives.insan_var
            _saat = self.drives.sistem_saati
            _disk = self.drives.disk_yuzde
            _bellek = self.drives.bellek_yuzde

            if act == "sense_kullanici":
                _insan = "kullanici_yok" not in _obs and "aktif:" in _obs
            elif act == "sistem_umuru":
                _m = re.search(r"acik:(\d+)g(\d+)s(\d+)", _obs)
                if _m:
                    _g, _s, _d = int(_m.group(1)), int(_m.group(2)), int(_m.group(3))
                    _saat = _g * 24 + _s + _d / 60.0
            elif act == "terminal_var":
                pass  # terminal_var zaten insan_var ipucu verir, ayrı işlem yok
            elif act == "sense_disk":
                _m = re.search(r"disk:([\d.]+)%", _obs)
                if _m:
                    _disk = float(_m.group(1))
            elif act == "sense_bellek":
                # /proc/meminfo satırlarından bellek oranını tahmin et
                _total = None
                _avail = None
                for _line in _obs.split(";"):
                    _line = _line.strip()
                    if _line.startswith("MemTotal:"):
                        try:
                            _total = int(_line.split(":")[1].strip().split()[0])
                        except (ValueError, IndexError):
                            pass
                    elif _line.startswith("MemAvailable:"):
                        try:
                            _avail = int(_line.split(":")[1].strip().split()[0])
                        except (ValueError, IndexError):
                            pass
                if _total and _avail is not None and _total > 0:
                    _bellek = round((_total - _avail) / _total * 100, 1)

            self.drives.beden_guncelle(
                _insan, _saat, _disk, _bellek,
                usb_cihaz=res.get("cihaz_sayisi", 0) or 0,
                usb_node=res.get("node_sayisi", 0) or 0,
            )

        # ---------- Yeni: USB ögrenme — uzuv-usb (Aşama 10) ----------
        # Organizma USB cihazlarını algiladiginda uzuv-usb dizinine kayit
        # yazar, böylece cihaz laidini hatirlayabilir ve uzerinden ogrenir.
        # USB beyni (usb_beyn.py / zeka/usb.json) ile kalıcı öğrenme.
        if isinstance(act, str) and act == "sense_usb_kernel":
            try:
                _detayli = []
                for _cb in res.get("cihazlar", []):
                    # "usb:1-1 v=1d6b p=0002 if=1 mfr=Linux prd=xHCI"
                    _parca = _cb.split()
                    _cihaz_bilgi = {"adres": "?", "vendor": "?", "product": "?", "manufacturer": "", "product_name": "", "interfaces": "?"}
                    for _p in _parca:
                        if _p.startswith("usb:"):
                            _cihaz_bilgi["adres"] = _p[4:]
                        elif _p.startswith("v="):
                            _cihaz_bilgi["vendor"] = _p[2:]
                        elif _p.startswith("p="):
                            _cihaz_bilgi["product"] = _p[2:]
                        elif _p.startswith("mfr="):
                            _cihaz_bilgi["manufacturer"] = _p[4:]
                        elif _p.startswith("prd="):
                            _cihaz_bilgi["product_name"] = _p[4:]
                        elif _p.startswith("if="):
                            _cihaz_bilgi["interfaces"] = _p[3:]
                    _detayli.append(_cihaz_bilgi)
                if _detayli:
                    for _c in _detayli:
                        _sonuc = self.usb_beyn.learn(_c)
                        # ---------- Nöral beyin: USB cihazından öğren ----------
                        _v = int(_c.get("vendor", "0"), 16) if _c.get("vendor", "0").isdigit() or all(c in "0123456789abcdefABCDEF" for c in _c.get("vendor", "0")) else 0
                        _p = int(_c.get("product", "0"), 16) if _c.get("product", "0").isdigit() or all(c in "0123456789abcdefABCDEF" for c in _c.get("product", "0")) else 0
                        _ifc = int(_c.get("interfaces", "0")) if str(_c.get("interfaces", "0")).isdigit() else 0
                        _mfr = 1.0 if _c.get("manufacturer") else 0.0
                        _prd = 1.0 if _c.get("product_name") else 0.0
                        _yeni = 1.0 if _sonuc["yeni_mi"] else 0.0
                        # 6 boyutlu girdi: [vendor, product, interfaces, mfr, prd, yeni]
                        _nn_giriş = [_v / 65535.0, _p / 65535.0,
                                     _ifc / 16.0, _mfr, _prd, _yeni]
                        # Hedef: yeni cihazsa meraklı hedef [1, 0, 0], bilikse [0, 1, 0]
                        _nn_hedef = [1.0, 0.0, 0.0] if _sonuc["yeni_mi"] else [0.0, 1.0, 0.0]
                        self.nn_usb.öğren(_nn_giriş, _nn_hedef)
                        if _sonuc["yeni_mi"]:
                            self.jour.log(
                                "usb_yeni_cihaz",
                                vendor=_c["vendor"],
                                product=_c["product"],
                                adres=_c["adres"],
                            )
                            # Yeni USB cihaz keşfedildi → merak artır (Aşama 11)
                            self.drives.usb_yeni_cihaz_buldu()
            except Exception as _e:
                self.jour.log(
                    "usb_kayit_hata", hata=str(_e)[:200])

        # Ağ trafiği gözlemi sonucunu Ağ-Beyn'e öğret (zeka/ag_beyin.json)
        if isinstance(act, str) and act == "sense_ag_trafigi":
            try:
                _baglantilar = res.get("baglanti_detay", []) or []
                for _b in _baglantilar[:20]:
                    _t = self.ag_beyin.learn_traffic(_b)
                    # Çevre modu: bilinen cihazdan anormal istek / tanınmayan IP tespiti
                    for _olay in self.ag_beyin.cevre_baglanti_gozlemi(_b):
                        self.jour.log("ag_cevre_olay", **olay_alanlari(_olay))
                    # ---------- Nöral beyin: Ağ trafiğinden öğren ----------
                    _lp = float(_b.get("local_port", 0)) / 65535.0
                    _rp = float(_b.get("remote_port", 0)) / 65535.0
                    _proto = 1.0 if str(_b.get("protocol", "")).lower() == "tcp" else 0.0
                    _st = float(_b.get("state", "0")) / 255.0 if str(_b.get("state", "0")).isdigit() else 0.0
                    _nn_giriş = [_lp, _rp, _proto, _st, 0.5, 0.5]
                    _nn_hedef = [1.0, 0.0, 0.0] if _t["yeni_mi"] else [0.0, 1.0, 0.0]
                    self.nn_ag.öğren(_nn_giriş, _nn_hedef)
                    if _t["yeni_mi"]:
                        self.jour.log(
                            "ag_yeni_trafigi",
                            local_port=_b.get("local_port"),
                            remote_port=_b.get("remote_port"),
                            protocol=_b.get("protocol"),
                            key=_t["key"],
                        )
                        # Yeni ağ deseni keşfedildi → merak artır
                        self.drives.ag_yeni_trafigi_buldu()
            except Exception as _e:
                self.jour.log(
                    "ag_trafigi_hata", hata=str(_e)[:200])

        # --- Sıkılma kırıcı: aynı eylemi N tik tekrarladıysa küçük novelty ---
        if act == self._onceki_akt:
            self._tekrar_sayaci += 1
        else:
            self._tekrar_sayaci = 0
            self._onceki_akt = act

        if self._tekrar_sayaci >= 8:
            self.drives.sikilan(novelty=0.3)
            self.jour.log(
                "sikilma_kirici",
                eylem=act,
                tekrar=self._tekrar_sayaci,
                sikilma=round(self.drives.sikilma, 3),
            )
            self._tekrar_sayaci = 0

        cost = self.bod.last_cost
        self.drives.spend(cost)
        gain: float = 0.0
        relief_done: float = 0.0

        if act == "eat":
            res["ilerleme"] = self._hedef_ilerleme_dogrulandi(tik)
            # Fizyolojik etki her zaman gerçekleşir (yemek yemek = enerji + açlık).
            gain, relief_done = self.drives.consume(
                res.get("gain", 0), res.get("relief", 0)
            )
            # Token ödülü yalnızca gerçek ilerleme varsa verilsin;
            # H=0 olunca otomatik +10 verilmesin.
            if not res.get("ilerleme"):
                gain = 0.0
        elif act in ("katalogla", "konum", "nedir") or act.startswith(
            "cmd:"
        ) or act.startswith("help:"):
            odul = int(res.get("gain", 0))
            if odul:
                gain, _ = self.drives.consume(odul, 0)
            if act.startswith("cmd:") or act.startswith("help:"):
                self.jour.log(
                    "kullan",
                    hedef=res.get("hedef_tip"),
                    komut=act,
                    dogru=(res.get("dogru")
                           if isinstance(res.get("dogru"), bool) else None),
                    dogrulanmis=bool(res.get("dogrulanmis", False)),
                    ilerleme=bool(res.get("ilerleme", False)),
                    gorev_sonucu=res.get("gorev_sonucu"),
                    help_ok=res.get("help_ok"),
                    odul=odul,
                    deneme=res.get("deneme"),
                    calisti=res.get("calisti"),
                    obs=str(res.get("obs", ""))[:180],
                )
                if res.get("engel"):
                    self.jour.log(
                        "kullan_engel",
                        hedef=res.get("hedef_tip"),
                        komut=act,
                        neden=res.get("obs", "")[:200],
                        deneme=res.get("deneme"),
                    )
                if res.get("duraklama"):
                    self.jour.log(
                        "kullan_duraklama",
                        hedef=res.get("hedef_tip"),
                        komut=act,
                        deneme=res.get("deneme"),
                        calisti=res.get("calisti"),
                        obs=str(res.get("obs", ""))[:180],
                    )
                    alt = {
                        "cmd:pgrep": "cmd:ps",
                        "cmd:ps": "cmd:pgrep",
                        "cmd:find": "cmd:ls",
                        "cmd:ls": "cmd:find",
                    }.get(act)
                    if (
                        alt
                        and res.get("hedef_tip") in ("SUREC_SAY", "DOSYA_SAY")
                        and self.kul is not None
                        and alt in self.kul.eylemler()
                    ):
                        res2 = self.kul.uygula(alt)
                        res2["hedef_tip"] = res.get("hedef_tip")
                        self.jour.log(
                            "kullan",
                            hedef=res2.get("hedef_tip"),
                            komut=alt,
                            dogru=bool(res2.get("dogru")),
                            odul=int(res2.get("gain", 0)),
                            deneme=res2.get("deneme"),
                            alt3=act,
                        )
                        if res2.get("dogru"):
                            odul2 = int(res2.get("gain", 0))
                            if odul2:
                                gain += odul2
                                self.drives.consume(odul2, 0)
            zincir = res.get("hedef_tip") in ("SUREC_SAY", "DOSYA_SAY")
            if (
                act.startswith("cmd:")
                and not res.get("dogru")
                and not res.get("engel")
                and not (self.mind is not None and self.mind.son_kesif)
                and not zincir
            ):
                ders_mod.yaz(res.get("hedef_tip"), act, res.get("obs"))

        if (
            act.startswith("cmd:")
            and res.get("dogrulanmis") is True
            and (
                res.get("ilerleme") is True
                or res.get("dogru") is True
            )
        ):
            self._hedef_ilerleme_tik = tik

        for cmd in res.get("unlock", []):
            self.jour.log("organ_unlock", organ=cmd)
        if res.get("kutu") and path:
            self.jour.log(
                "tahmin",
                dosya=path,
                tahmin=(round(pred, 1) if pred is not None else None),
                gercek=res["gain"],
            )
            self._damak_yemek_sonucunu_ogren(path, res, pred)
        # ---------- 7. Ödül hesaplama (merkezi) ----------
        # ---------- Yeni: Beden duyuları ödül bileşenleri (Aşama 2) ----------
        _disk_baski = max(0.0, (self.drives.disk_yuzde - 80.0) / 20.0)
        _bellek_baski = max(0.0, (self.drives.bellek_yuzde - 80.0) / 20.0)
        _beden_baski = max(_disk_baski, _bellek_baski)
        _sistem_bedeni = self.sistem_bedeni if isinstance(self.sistem_bedeni, dict) else {}
        _debian_paket_norm = min(1.0, float(_sistem_bedeni.get("kurulu_paket", 0)) / 5000.0)
        _debian_servis_norm = min(1.0, float(len(_sistem_bedeni.get("servisler", []))) / 100.0)
        _debian_port_norm = min(1.0, float(len(_sistem_bedeni.get("dinleyen_portlar", []))) / 30.0)

        # Yeni keşif: res içindeki novel veya yeni cihaz/ağ sinyali
        _yeni_keşif = float(res.get("novel", 0.0))
        if res.get("kind") in ("usb_kernel", "ag_trafigi", "explore"):
            _yeni_keşif = max(_yeni_keşif, 0.5)

        # Beden sağlığı: enerji ve aclik denge (0..1)
        _e_cap = max(1.0, self.drives.energy_cap)
        _e_ratio = max(0.0, min(1.0, self.drives.energy / _e_cap))
        _h_ratio = max(0.0, min(1.0, self.drives.hunger / 100.0))
        _beden_saglik = (_e_ratio + (1.0 - _h_ratio)) / 2.0

        res["beden_baski"] = _beden_baski
        res["yeni_keşif"] = _yeni_keşif
        res["beden_saglik"] = _beden_saglik

        reward_parts = self.reward_h.hesapla(
            gain=gain,
            cost=cost,
            veto=veto,
            relief_done=relief_done,
            res=res,
            act=act,
            in_danger=self.drives.in_danger,
            was_danger=self.was_danger,
            pain=self.drives.pain(),
            pain_penalty=self.drives.pain_penalty,
            relief_bonus=self.drives.relief_bonus,
            komut=self.decision.komut_ust,
            sinyal=self._sinyal_ust,
            drives_state={
                "in_danger": self.drives.in_danger,
                "aclik_once": _aclik_once,
                "yemek_var": self._yemek_var_ust,
            },
            asm_son=self.decision.asm_son,
            budanan=self._budanan_ust,
            bag_once=self._bag_once_ust,
            dis_sal_geribildirim=self._dis_sal_geribildirim,
            sensor_keşif_bilgisi=self.son_sensor_keşif_bilgisi,
        )
        reward = reward_parts["alt_beyin"]
        upper_reward = reward_parts["ust_beyn"]

        # ---------- Yeni: Yaşam deneyimi ve bilgelik (Aşama: Yaşayan Deneyim) ----------
        self.yasam.deneyim_kaydet(
            eylem=act,
            basarili=reward >= 0.0,
            odur=reward,
            tik=int(self.state.get("ticks", 0)),
        )
        # Değer profilini deneyimle güncelle
        self.oz.deger_profili_guncelle(
            deneyim={
                "etiket": act,
                "basarili": reward >= 0.0,
                "odur": reward,
                "beden_baski": res.get("beden_baski", 0.0),
                "yeni_keşif": res.get("yeni_keşif", 0.0),
            },
            tik=int(self.state.get("ticks", 0)),
        )

        try:
            asm_bilgi = self.ust.asm_istatistik() if hasattr(self.ust, "asm_istatistik") else {}
            # Öğrenilmemiş help:<komut> adaylarını geçici hedef havuzu için topla
            aday_help = (
                [e for e in self.kul.eylemler() if e.startswith("help:")][:15]
                if self.kul is not None
                else []
            )

            # Gerçek ölçüm verilerini (beden, çevre) öz-hedef planlarına aktar
            olcum_bilgi: Dict[str, Any] = {
                "asm": asm_bilgi,
                "yasam_istegi": self.drives.yasam_istegi_degeri,
                "olum_riski": getattr(self.oz, "olum_riski", 0.0),
            }
            if getattr(self.oz, "_olcer", None) is not None:
                ham_olcum = self.oz._olcer.hepsi()
                beden_res = ham_olcum.get("tohum_beden") or {}
                cevre_res = ham_olcum.get("tohum_cevre") or {}
                olcum_bilgi["beden"] = {
                    **(beden_res.get("metrikler") or {}),
                    "seviye": beden_res.get("seviye") or 0.0,
                }
                olcum_bilgi["cevre"] = {
                    **(cevre_res.get("metrikler") or {}),
                    "seviye": cevre_res.get("seviye") or 0.0,
                }

            # Vücut haritası metrikleri (oz_hedef planları için)
            if self.vucut_harita is not None:
                olcum_bilgi["vucut_harita"] = {
                    "ogrenilme_orani": self.vucut_harita.komut_öğrenilme_oranı(),
                    "ortalama_saglik": self.vucut_harita.ortalama_saglik(),
                }

            # Komut öğrenme metrikleri (oz_hedef planları için)
            if self.komut_ogrenme is not None:
                ilerleme = self.komut_ogrenme.ilerleme()
                olcum_bilgi["komut_ogrenme"] = {
                    "ogrenilen": ilerleme.get("ogrenilen", 0),
                    "basarili": ilerleme.get("basarili", 0),
                    "toplam_komut": ilerleme.get("toplam_komut", 0),
                    "yuzde": ilerleme.get("yuzde", 0.0),
                }

            hedef_olaylari = self.oz.guncelle(
                reward,
                int(self.state.get("ticks", 0)),
                olcum_bilgi,
                aday_help_komutlari=aday_help,
            )

            # Aşama 4: Öz-hedef / plan tamamlanma ödülü ve sıkılma azaltma
            hedef_bonus = 0.0
            hedef_bitti = False
            for olay in hedef_olaylari or []:
                if not isinstance(olay, dict):
                    continue
                hid = olay.get("hedef")
                if olay.get("tamamlanan") is True and olay.get("adim"):
                    adim_key = f"{hid}:{olay.get('adim')}"
                    self._hedef_tamamlama_gecmisi[adim_key] = (
                        self._hedef_tamamlama_gecmisi.get(adim_key, 0) + 1
                    )
                if olay.get("durum") == "tamamlandi":
                    hedef_bitti = True
                    self._hedef_tamamlama_gecmisi[hid] = (
                        self._hedef_tamamlama_gecmisi.get(hid, 0) + 1
                    )

            if hedef_olaylari:
                hedef_bonus = self.reward_h.hedef_odulu(
                    hedef_olaylari, self._hedef_tamamlama_gecmisi
                )
                # reward zaten reward.py::hesapla() içinde [-10, 10] ile kırpılmış;
                # hedef_bonus eklendiğinde bu sınırı aşmamalı.
                reward = max(-10.0, min(15.0, reward + hedef_bonus))
                if hedef_bonus > 0:
                    self.jour.log(
                        "oz_hedef_odul_bonus",
                        bonus=round(hedef_bonus, 4),
                        olay_sayisi=len(hedef_olaylari),
                    )

            # Hedef bittiğinde sıkılmayı azalt (içsel tatmin)
            if hedef_bitti:
                self.drives.sikilma = max(
                    0.0, float(getattr(self.drives, "sikilma", 0.0)) - 0.3
                )
                # Yaşam isteği artar: hedef tamamlamak, var olma arzısını güçlendirir
                self.drives.yasam_istegi_guncelle(
                    0.03, "hedef_tamamlandi"
                )
                self.jour.log(
                    "yasam_istegi_artti",
                    delta=0.03,
                    yeni=self.drives.yasam_istegi_degeri,
                    neden="hedef_tamamlandi",
                    tik=tik,
                )

            # Ölüm riski yüksekse yaşam isteği azalır (korku/endişe)
            _olum_riski = getattr(self.oz, "olum_riski", 0.0)
            if _olum_riski > 0.70:
                self.drives.yasam_istegi_guncelle(
                    -0.02, "olum_riski_yuksek"
                )
                self.jour.log(
                    "yasam_istegi_azaldi",
                    delta=-0.02,
                    yeni=self.drives.yasam_istegi_degeri,
                    neden="olum_riski_yuksek",
                    tik=tik,
                )

            for olay in hedef_olaylari or []:
                tur = (
                    "oz_hedef_tamamlandi"
                    if olay.get("durum") == "tamamlandi"
                    else "oz_hedef_ilerleme"
                )
                self.jour.log(tur, **olay)
                # Yaşam deneyimi: hedef başarı/başarısızlığını kaydet
                hid = olay.get("hedef")
                if olay.get("durum") == "tamamlandi":
                    self.yasam.hedef_basarisiyari_kaydet(hid, True)
                elif olay.get("durum") == "birakildi":
                    self.yasam.hedef_basarisiyari_kaydet(hid, False)
                    # Başarısızlık analizi: meta-hedef üret
                    self.oz.hedef_basarisizlik_analizi(
                        hid, int(self.state.get("ticks", 0)),
                        olay.get("neden", "bilinmiyor"),
                    )
        except Exception as _oz_hata:
            self.jour.log("oz_hedef_guncelle_hata", hata=str(_oz_hata)[:200])

        # Sensor keşif bilgisini tek seferlik tüketen, sıfırla
        self.son_sensor_keşif_bilgisi = None

        # Çalışma belleğine gerçek ödülü yaz (daha önce working_remember
        # sadece strength ile kaydı yapmıştı; şimdi ödül bilgisi eklenir)
        if self.mind is not None:
            self.mind.working_remember(stim, act, reward=reward)

        # Gecikmeli kredi: yemek bulunca son eylemler de pay alır
        if gain > 0.2:
            for i, (prev_stim, prev_act) in enumerate(
                reversed(self.recent[-3:])
            ):
                if prev_act == act:
                    continue
                bonus = gain * (0.30, 0.20, 0.10)[i]
                if self.mind is not None:
                    self.mind.credit(prev_stim, prev_act, bonus)

        # Perde 1: acı & kurtuluş
        if self.drives.in_danger:
            if not self.was_danger:
                self.jour.log(
                    "pain_enter",
                    E=round(self.drives.energy, 1),
                    H=round(self.drives.hunger, 1),
                )
            self.was_danger = True
        elif self.was_danger:
            self.jour.log(
                "relief", act=act, E=round(self.drives.energy, 1)
            )
            self.was_danger = False

        # ---------- İçsel merak ödülü (r_merak) ----------
        # Dış ödül olmadan da keşfi ve öğrenmeyi sürdürür.
        # Kaynaklar: drives.mood["merak"] (güncel merak duygusu),
        # res["novel"] (eylemin yeniliği), res["novel_cmd"] (ilk kez kullanılan komut),
        # res["yeni_keşif"] (yeni cihaz/ağ/dizin keşfi).
        _mood = getattr(self.drives, "mood", {}) or {}
        _merak_mood = float(_mood.get("merak", 0.0))
        _novel = float(res.get("novel", 0.0))
        _novel_cmd = 1.0 if res.get("novel_cmd") else 0.0
        _yeni_keşif = float(res.get("yeni_keşif", 0.0))
        r_merak = min(1.0, _merak_mood * 0.4 + _novel * 0.3 + _novel_cmd * 0.2 + _yeni_keşif * 0.1)
        res["merak"] = round(r_merak, 4)
        res["yasam_istegi"] = self.drives.yasam_istegi_degeri

        # Sıkılma güncelleme — artık res["merak"] gerçek bir değer içerir.
        self.drives.sikilan(
            res.get("novel", 0)
            + (1 if res.get("novel_cmd") else 0)
            + (1.0 if float(res.get("merak", 0.0)) > 0 else 0.0)
        )

        _, dusunme_tahmini = None, None
        dusunme_guveni = None
        if self.dusun is not None:
            _, dusunme_tahmini = self.dusun.tahmin(self._sinyal_ust, act)
            dusunme_guveni = self.dusun.guven(self._sinyal_ust, act)
        if dusunme_tahmini is not None:
            self.jour.log(
                "dusunme_olcum",
                action=act,
                tahmin=round(dusunme_tahmini, 4),
                gercek=round(reward, 4),
                mutlak_hata=round(abs(dusunme_tahmini - reward), 4),
                guven=round(dusunme_guveni if dusunme_guveni is not None else 0.0, 3),
            )

        # Alt-beyin öğrenme — hata sınıflandırması önce
        # Komut gerçekten çalıştıysa (body'den kind dönüyor, obs hata içermiyorsa)
        # başarılı sayılır; negatif reward (ör. novel:0) yanlış komut dememeli.
        _komut_calisti = isinstance(res, dict) and res.get("kind") in (
            "go", "explore", "read", "write", "delete", "mkdir", "rmdir",
            "copy", "move", "chmod", "chown", "help", "console",
            "eat", "rest", "sense_self", "nest", "wander", "atolye",
        ) and not str(res.get("obs", "")).startswith(("yol yok", "keşif yol yok", "keşif izinsiz", "dosya yok", "izin yok"))
        eylem_basarili = reward >= 0.0 or _komut_calisti
        self._son_eylem_basari = 0.0 if eylem_basarili else 1.0
        guven = self.mind.guven(stim, act) if self.mind is not None else 0.0
        baglam_uygun = not (
            self.drives.in_danger and act not in ("eat", "rest", "sense_self")
        )
        self._hata_son_n[act] = self._hata_son_n.get(act, 0) + (0 if eylem_basarili else 1)
        if len(self._hata_son_n) > 50:
            # eski anahtarları temizle
            eski = sorted(self._hata_son_n.items(), key=lambda kv: kv[1])[:10]
            for k, _v in eski:
                self._hata_son_n.pop(k, None)
        tekrarlayan = self._hata_son_n.get(act, 0) >= 3

        hata = hata_katalogu_mod.siniflandir(
            odul=reward,
            guven=guven,
            eylem_basarili=eylem_basarili,
            tekrarlayan_basarısız=tekrarlayan,
            baglam_uygun=baglam_uygun,
            eylem=act,
        )
        if hata is not None:
            self.jour.log(
                "hata",
                tur=hata,
                stim=stim,
                eylem=act,
                odul=round(reward, 4),
                guven=round(guven, 3),
                tik=tik,
            )
            self.meta.hata_kaydi(hata, reward, guven, tik)

        # Meta-öğrenme: lr/epsilon çarpanlarını ödül trendi ve iç duruma göre ayarla.
        # Bu çağrı olmadan meta_ogrenme sistemi etkisiz kalır (meta_lr_carpan / meta_eps_carpan
        # her zaman 1.0 kalır ve brain.update_dynamic_params üzerinden etkisi görünmez).
        if self.meta is not None:
            self.meta.guncelle(reward, self.drives, tik)
            # Her 50 tikte bir meta_ogrenme durumunu journal'e yaz.
            # Hata olsa da organizmayı durdurma; hata kaydını journal'e yaz.
            if tik % 50 == 0:
                try:
                    md = self.meta.durum()
                    self.jour.log("meta_ogrenme_durum", **md)
                except Exception as exc:
                    self.jour.log(
                        "meta_ogrenme_durum_hata",
                        hata=str(exc)[:200],
                        tik=tik,
                    )

        if self.mind is not None:
            self.mind.learn(
                stim, act, reward, r_merak=r_merak
            )
            self.dusun.observe(self._sinyal_ust, act, reward) if self.dusun is not None else None
        self._beyin_saglik_guncelle(tik, act, reward, res)

        # ---------- Faz 5: neden / kanıt kaydı ----------
        _tehlike_o, _tehlike_a = None, None
        if self.dusun is not None:
            _tehlike_o, _tehlike_a = self.dusun.tehlike_tahmini(
                self._sinyal_ust, act, self.drives
            )
        _neden_kayit = self.neden.uret(
            tik=tik,
            stim=stim,
            act=act,
            guven=guven,
            reward=reward,
            dusunme_tahmini=dusunme_tahmini,
            dusunme_guven=dusunme_guveni,
            tehlike_olasilik=_tehlike_o,
            tehlike_aciklama=_tehlike_a,
        )
        self.jour.log(**_neden_kayit)

        # Üst beyin öğrenmesi (yalnızca gerçek karar olduğunda)
        self._odul_ust = upper_reward
        if not self.decision.reddedildi_ust and not self._ust_ogren_cagirildi:
            # Fix #3: İcra edilmeyen override komutunu üst-beyine o komut olarak yazma.
            # Komut gerçekleştirilmediyse KOMUT_YOK ile sadece istatistikleri güncelle (MLP eğitimi yok).
            _ogren_idx = self.decision.idx_ust
            if self.decision.override_aktif and self.decision.komut_ust != ust_beyn_mod.KOMUT_YOK:
                _komut_gerceklestirildi = False
                if self.decision.komut_ust == ust_beyn_mod.KOMUT_ASM_OGREN:
                    # ASM: override 3 tik sürer; ilk tikte başlatılan öğrenme
                    # arka planda çalışmaya devam eder. Pencere içindeyse
                    # gerçekleştirilmiş sayılır.
                    _komut_gerceklestirildi = (
                        self._asm_pending is not None
                        and 0 <= tik - self._asm_pending.get("tik", -1) <= 3
                    )
                elif self.decision.komut_ust == act:
                    _komut_gerceklestirildi = True
                if not _komut_gerceklestirildi:
                    _ogren_idx = ust_beyn_mod.KOMUT_INDEKSI[ust_beyn_mod.KOMUT_YOK]
                    self.jour.log(
                        "ust_ogren_atlandi_icran_yok",
                        komut=self.decision.komut_ust,
                        eylem=act,
                    )
            self.ust.ogren(
                self._sinyal_ust,
                _ogren_idx,
                self._odul_ust,
                keşif=(self.decision.kaynak_ust == "kesif"),
            )
            if getattr(self, "benlik", None) is not None:
                try:
                    alternatifler = []
                    if hasattr(self.mind, "score"):
                        for aday in feasible:
                            try:
                                alternatifler.append({
                                    "eylem": aday,
                                    "puan": round(float(self.mind.score(stim, aday)), 4),
                                })
                            except Exception:
                                pass
                    alternatifler.sort(key=lambda item: item["puan"], reverse=True)
                    self.benlik.karar_kaydet({
                        "tik": int(tik),
                        "komut": self.decision.komut_ust,
                        "idx": int(self.decision.idx_ust),
                        "guven": round(float(self.decision.guven_ust), 4),
                        "kaynak": self.decision.kaynak_ust,
                        "ust_odul": round(float(upper_reward), 4),
                        "alt_odul": round(float(reward), 4),
                        "eylem": act,
                        "alternatifler": alternatifler[:8],
                        "uyaran": stim,
                        "ic_gudu": {
                            "enerji": round(float(self.drives.energy), 2),
                            "aciklik": round(float(self.drives.hunger), 2),
                            "sikilma": round(float(getattr(self.drives, "sikilma", 0.0)), 4),
                            "tehlike": bool(self.drives.in_danger),
                        },
                        "basarili": bool(reward >= 0.0),
                    })
                except Exception:
                    pass

            self.jour.log(
                "ust_ogren",
                sinyal=[float(x) for x in self._sinyal_ust],
                idx=self.decision.idx_ust,
                odul=upper_reward,
                sinyal_surumu=ust_beyn_mod.SINYAL_SURUMU,
            )

        # --- ag_beyin → ust_beyn: tarama sonucu ödülüyla üst beyni eğit ---
        if (
            self.decision.ag_tara_calisti
            and self.decision.ag_tara_sonuc is not None
        ):
            _scan = self.decision.ag_tara_sonuc
            _odul = float(_scan.get("probe_reward", 0.0))
            self.ust.scan_odulu_besle(_odul, tik)
            self.jour.log(
                "ag_tara_ogren",
                step=_scan.get("step"),
                probe=_scan.get("probe"),
                odul=_odul,
                sessiz=bool(_scan.get("noop", False)),
            )

        self.drives._mood_guncelle()
        # Canlı durum: web paneli için enerji / açlık / ödül verisi
        self.jour.log(
            "act",
            t=tik,
            E=round(self.drives.energy, 1),
            H=round(self.drives.hunger, 1),
            R=round(reward_parts["toplam"], 1),
            R_alt=round(reward, 4),
            R_ust=round(upper_reward, 4),
            R_yenilik=reward_parts["yenilik"],
            R_dogrulanmis=reward_parts["dogrulanmis_komut"],
            R_dis=reward_parts.get("dis_sal_geribildirim", 0.0),
            action=act,
            hedef=res.get("hedef_tip"),
            dogru=(res.get("dogru")
                   if isinstance(res.get("dogru"), bool) else None),
            dogrulanmis=bool(res.get("dogrulanmis", False)),
            ilerleme=bool(res.get("ilerleme", False)),
            gorev_sonucu=res.get("gorev_sonucu"),
            deneme=res.get("deneme"),
            # ---------- Yeni: Ruh hali / mood vektörü (Aşama 9) ----------
            mood_mutluluk=getattr(self.drives, "mood", {}).get("mutluluk", 0),
            mood_korku=getattr(self.drives, "mood", {}).get("korku", 0),
            mood_guven=getattr(self.drives, "mood", {}).get("guven", 0),
            mood_merak=getattr(self.drives, "mood", {}).get("merak", 0),
            mood_sikilma=getattr(self.drives, "mood", {}).get("sikilma", 0),
            mood_dominant=getattr(self.drives, "mood_dominant", "-"),
            mood_beden_baski=getattr(self.drives, "mood", {}).get("beden_baski", 0),
            mood_yasam_istegi=getattr(self.drives, "mood", {}).get("yasam_istegi", 0.5),
        )

        self.recent.append((stim, act))
        if len(self.recent) > 4:
            self.recent.pop(0)

        # Periyodik işlemler
        if tik % 10 == 0:
            self._periyodik_10(stim, act, reward, res, feasible)

        if tik % 100 == 0:
            self._tutarlilik_sayaci += 1
            self._tutarlilik_denetle()

            # ---------- Yeni: Beden-sinyalinden otonom hedef üretimi ----------
            beden_metrikler = {
                "disk_yuzde": self.drives.disk_yuzde,
                "bellek_yuzde": self.drives.bellek_yuzde,
                "cpu_yuk": getattr(self.drives, "cpu_yuk", 0.0),
            }
            self.oz.bedenden_otonom_hedef_uret(
                beden_metrikler, int(self.state.get("ticks", 0))
            )

            # ---------- Yeni: Yaşlanma etkisi ve müdahale modu ----------
            yas_bilgi = self.yasam.yaslanma_etkisi(int(self.state.get("ticks", 0)))
            if yas_bilgi["ureme_onerisi"]:
                self.jour.log(
                    "ureme_onerisi",
                    yas_bilgi=yas_bilgi,
                    tik=int(self.state.get("ticks", 0)),
                )
                if self.yasam.ureme_mumkun_mu(self.drives, int(self.state.get("ticks", 0))):
                    pass  # Üreme kararı journal'e zaten loglandı

            # ---------- Yeni: Yaşam durumu journal'e kaydet (web panel için) ----------
            yas_rapor = self.yasam.rapor(int(self.state.get("ticks", 0)))
            self.jour.log(
                "yasam_durum",
                yas=yas_rapor["yas"],
                bilgelik=yas_rapor.get("bilgelik", 0.0),
                deneyim_sayisi=yas_rapor.get("deneyim_sayisi", 0),
                hedef_basari_orani=yas_rapor.get("hedef_basari_orani", 0.0),
                cocuk_sayisi=yas_rapor.get("cocuk_sayisi", 0),
                cocuk_siniri=yas_rapor.get("cocuk_siniri", 0),
                tik=int(self.state.get("ticks", 0)),
            )
            # Müdahale modu: disk/bellek baskısı yüksekse güvenli müdahale izni
            müdahale_gerekli = (
                self.drives.disk_yuzde >= 80.0
                or self.drives.bellek_yuzde >= 80.0
            )
            if hasattr(self.kul, "müdahale_modu_ayarla"):
                self.kul.müdahale_modu_ayarla(
                    müdahale_gerekli,
                    f"disk={self.drives.disk_yuzde:.1f}% bellek={self.drives.bellek_yuzde:.1f}%",
                )

        # ---------- Komut öğrenme: her 5 tikte bir bir komut öğren ----------
        if tik % 5 == 0 and self.komut_ogrenme is not None:
            try:
                sonuc = self.komut_ogrenme.bir_komutu_öğren()
                if sonuc is not None:
                    self.jour.log(
                        "komut_ogrenme",
                        komut=sonuc["komut"],
                        durum=sonuc["durum"],
                        aciklama=sonuc["aciklama"][:100],
                        vucut_parcasi=sonuc["vucut_parcasi"],
                        guvenli_mi=sonuc["guvenli_mi"],
                    )
                elif self.komut_ogrenme.öğrenme_tamamlandı_mi:
                    self.jour.log(
                        "komut_ogrenme_tamamlandi",
                        toplam=self.komut_ogrenme.toplam_komut,
                        basarili=self.komut_ogrenme.başarılı_öğrenme,
                        basarisiz=self.komut_ogrenme.başarısız_öğrenme,
                    )
            except Exception as exc:
                self.jour.log(
                    "komut_ogrenme_hata", hata=str(exc)[:200]
                )

        if tik % 20 == 0:
            n_ders, n_red = ders_mod.oku(
                self.mind, self.jour, beyaz=kullan_mod.BEYAZ
            )
            if n_ders or n_red:
                self.jour.log("ders_ozet", islenen=n_ders, red=n_red)

        if tik % 50 == 0 and self.kul is not None and self.kul.ara.strip() and self.kul.hedef:
            if self.kul.hedef["tip"] in ("SUREC_SAY", "DOSYA_SAY"):
                deneme_snapshot = self.kul.hedef_deneme
                res_replay = self.kul.uygula("cmd:wc")
                self.kul.hedef_deneme = deneme_snapshot
                self.jour.log(
                    "kullan_replay",
                    hedef=self.kul.hedef["tip"],
                    komut="cmd:wc",
                    dogru=bool(res_replay.get("dogru")),
                    odul=int(res_replay.get("gain", 0)),
                    deneme=res_replay.get("deneme"),
                )
                if res_replay.get("dogru"):
                    odul_r = int(res_replay.get("gain", 0))
                    if odul_r:
                        gain += odul_r
                        self.drives.consume(odul_r, 0)

        if tik % 200 == 0:
            self.lifecycle.arsivle_gunlukler(tik, None)
            try:
                if self.mind is not None:
                    n_replay = self.mind.hatira(self.jour.path)
                    if n_replay:
                        self.jour.log("hatira_periodik", oynanan=n_replay)
            except Exception:
                pass

        if tik % 500 == 0:
            if self.mind is not None:
                budanan = self.mind.konsolide(koru_ust=300)
                if budanan:
                    self.mind.save(self.brain_path)
                    self.jour.log(
                        "konsolide_gunduz", silinen=budanan,
                        links=len(self.mind.w)
                    )
                # (6) Ağırlık dağılım analizi — periyodik beyin sağlık raporu
                try:
                    _dagilim = self.mind.bagirlik_dagilimi()
                    self.jour.log("brain_dagilim", **_dagilim)
                except Exception:
                    pass
            if self.kul is not None and self.kul.aktif:
                self.kul._komut_tehlike.save()
                self.jour.log(
                    "komut_tehlike_save",
                    samples=self.kul._komut_tehlike.samples,
                    help=len(self.kul._komut_tehlike.help_aciklamalar),
                )
            if self.guv:
                self.guv.save()
            # gunluk_olcum.jsonl'deki son ASM ölçümünü journal'e yaz
            try:
                self._gunluk_olcum_sonucunu_journa_yaz()
            except Exception:
                pass

            # ---------- ASM kendi kendine tetikleme ----------
            # Organizma rahatlama ve güvenli durumdayken, ASM yetkinliği düşükse
            # kendi isteğiyle öğrenme başlatır (özgür hedef motoru kararı).
            if (
                not self.drives.in_danger
                and self.drives.energy > 30.0
                and not self._asm_command_active
            ):
                try:
                    asm_bilgi = self.ust.asm_istatistik() \
                        if hasattr(self.ust, "asm_istatistik") else {}
                    asm_seviye = int(asm_bilgi.get("maks_seviye", 1) or 1)
                    if asm_seviye < 3:
                        self._asm_ogren_komutunu_baslat()
                except Exception as exc:
                    self.jour.log(
                        "asm_ogren_kendi_tetikleme_hata",
                        hata=str(exc)[:200],
                    )

        if tik % 1000 == 0:
            _ret = self._arsiv_retansiyon(None)
            if _ret:
                self.jour.log("arsiv_retansiyon", hedef=None, silinen=_ret)

        # Üst beyin override süresini azalt
        self.decision.azalt_sure()

        # Gossip (P2P) - her N tikte bir
        if self.door is not None and self.door.gossip_zaman_dusti(time.time()):
            try:
                _durum = {
                    "kimlik": self.cfg.get("identity", {}).get("name", "core"),
                    "enerji": round(self.drives.energy, 1),
                    "aciklik": round(self.drives.hunger, 1),
                    "homeostaz": round(self.drives.homeostaz_puani(), 2),
                    "mood": getattr(self.drives, "mood", {}),
                    "mood_dominant": getattr(self.drives, "mood_dominant", "-"),
                    "ticks": tik,
                    "brain_links": len(self.mind.w) if self.mind is not None else 0,
                    "ust_samples": self.ust.samples,
                    "port": self.door.port,
                }
                self.door.gossip_gonder(_durum)
            except Exception as _e:
                self.jour.log("gossip_hata", hata=str(_e)[:200])

        if self.door is not None:
            self._door_kuyrugunu_isle(tik)

        # Faz 4: su anki durumu bir sonraki tik icin kaydet
        self._onceki_stim = stim
        self._onceki_act = act
        self._onceki_sinyal_v = list(stim_ust)

        # Faz 7: dışsal geri bildirim bir kez uygulandıktan sonra sıfırla
        self._dis_sal_geribildirim = None

        time.sleep(self.tick_sleep)
        return self.drives.alive

    def _beyin_saglik_guncelle(
        self, tik: int, act: str, reward: float, res: Dict[str, Any]
    ) -> None:
        """Öğrenilmiş ana-beyin sağlığını AraBeyn üzerinden üst-beyne iletir."""
        egit = getattr(self.mind, "ogren_saglik", None)
        if not callable(egit):
            return
        durum = {
            "komut": act,
            "dogru": bool(reward >= 0.0),
            "surpriz": float(res.get("merak", 0.0)),
        }
        puan = float(max(-50.0, min(150.0, reward * 10.0 + 75.0)))
        sinif = (
            "Mükemmel" if reward >= 3.0
            else "Normal" if reward >= 0.0
            else "Ölüm Tehlikesi"
        )
        egit(durum, puan, sinif)
        if self.ara_beyn is not None:
            self.ara_beyn.guncelle("mind", durum, tik)

    def _hesapla_feasible(self) -> List[str]:
        """Mevcut yapılabilir eylem listesini döndürür."""
        feasible = [
            "wander", "console", "sense_self", "nest", "rest",
            "katalogla", "konum", "nedir", "birak", "atolye",
            # Yeni: Bu bilgisayarın bedeni (Aşama 7) — organizmanın ev sahibi sistemini algıla
            "sense_kullanici", "sistem_umuru", "terminal_var",
            # Yeni: Bu bilgisayarın bedeni — fiziksel durum (Aşama 8)
            "sense_disk", "sense_bellek",
            # Yeni: USB — kernel seviyesinde (Aşama 10) — organizmanın USB
            # cihazlarını algilayip ogrenmesi icin (uzuv-usb / usb_beyn)
            "sense_usb_kernel", "sense_usb_nodes",
            # Yeni: Ağ trafiği gözlemi (Ağ-Beyn) — pasif /proc net gözlemi
            "sense_ag_trafigi",
        ]
        if self.drives.needs_food:
            feasible.append("eat")
        # cmd: ve help: eylemleri
        # cmd:eat, cmd:rest, cmd:wander, cmd:nest gibi temel komutlar
        # zaten feasible listesinde (eat, rest, wander, nest) olarak
        # bulunuyor; kullan.uygula() ile "cmd:" önekiyle çalıştırıldığında
        # ["true"] no-op döndürdüğü için bunları filtreliyoruz.
        if self.kul is not None:
            kesif_eylemleri = getattr(self.kul, "kesif_eylemleri", None)
            if callable(kesif_eylemleri):
                feasible.extend(kesif_eylemleri())
            else:
                _temel_cmd = {"cmd:eat", "cmd:rest", "cmd:wander", "cmd:nest"}
                feasible.extend(
                    [e for e in self.kul.eylemler() if e not in _temel_cmd]
                )

        # --- Kara liste kesin engeli: bellekteki önbellekten okunur
        # (tek kaynak: zeka/kara_liste.json, başlatmada yüklenir) ---
        kara_liste = getattr(self, "_kara_liste", [])
        if kara_liste:
            feasible = [a for a in feasible if a not in kara_liste]

        # --- Yeni dizin zorlama: organizma henüz ziyaret etmediği
        # bir real_rooms dizinini feasible listeye ekle (keşif teşviki) ---
        # Beden baskısı yüksekse keşif kısıtlanır (disk/bellek %80 üzeri).
        _disk = float(getattr(self.drives, "disk_yuzde", 0) or 0)
        _bellek = float(getattr(self.drives, "bellek_yuzde", 0) or 0)
        _beden_baski = max(
            max(0.0, (_disk - 80.0) / 20.0),
            max(0.0, (_bellek - 80.0) / 20.0),
        )
        if _beden_baski < 0.3 and hasattr(self.bod, "real_rooms") and self.bod.real_rooms:
            for _ad, _yol in self.bod.real_rooms.items():
                if _ad not in self._ziyaret_edilen_dizinler:
                    feasible.append(f"explore:{_ad}")
                    break  # Her tikte sadece yeni bir dizin teşvik et

        # Beden baskısı yüksekse rest ağırlığını artır (daha çok dinlen).
        if _beden_baski >= 0.3:
            feasible.append("rest")
            feasible.append("rest")

        return feasible

    def _hedef_ilerleme_dogrulandi(self, tik: int) -> bool:
        """Son tikte doğrulanmış hedef ilerlemesi var mı?"""
        ilerleme_tik = getattr(self, "_hedef_ilerleme_tik", None)
        return (
            isinstance(ilerleme_tik, int)
            and tik - ilerleme_tik <= 1
        )

    def _epsilon_tik(self) -> float:
        """Bu tik için keşif oranı (epsilon) döndürür."""
        return getattr(self.drives, "epsilon", 0.35) if hasattr(self.drives, "epsilon") else 0.35

    def _yerel_surecleri_izle(self, tik: int) -> None:
        """Sample local process behavior on the configured tick interval."""
        if not self.sur or tik % max(1, int(self.sur.periyot)) != 0:
            return
        sample = self.sur.ornekle(tik=tik)
        if not sample.get("ok"):
            self.jour.log(
                "surec_olcum_atlandi",
                neden=sample.get("neden", "bilinmeyen"),
            )
            return
        self.jour.log("surec_olcum", **sample)
        if self.sur.ornek % 5 == 0:
            self.sur.save()
            self.jour.log(
                "surec_save",
                ornek=self.sur.ornek,
                adet=len(self.sur.adet),
            )

    def _kaynak_baskisini_yonet(self) -> None:
        """Apply the explicit, default-off local process policy."""
        result = self.resource_guard.tick()
        if result:
            self.jour.log("surec_koruma", **result)

    def _uzuv_riskini_guncelle(self, tik: int) -> None:
        """Read a fresh ASM risk signal; stale reports must not affect decisions."""
        periyot = max(1, int(getattr(self.sur, "periyot", 50)))
        if tik % periyot:
            return
        risk = False
        path = self.root / "zeka" / "uzuv_durum.json"
        if not path.exists():
            path = self.root / "uzuv_durum.json"
        try:
            durum = json.loads(path.read_text(encoding="utf-8"))
            risk = (
                time.time() - float(durum.get("t", 0)) <= 900
                and int(durum.get("tehlikeli", 0)) >= 1
            )
        except (OSError, ValueError, TypeError):
            pass
        if risk != self.uzuv_risk:
            self.uzuv_risk = risk
            self.jour.log("uzuv_risk", aktif=risk)

    def _ag_envanteri_guncelle(self) -> None:
        ag_beyin = getattr(self, "ag_beyin", None)
        if ag_beyin is None:
            return
        try:
            ogrenme = ag_beyin.learn_local_knowledge()
            if (
                ogrenme.get("changed")
                or ogrenme.get("warnings")
                or ogrenme.get("consolidated")
            ):
                self.jour.log(
                    "ag_yerel_bilgi_ogren",
                    arac=ogrenme.get("tools", []),
                    kaynak_dosya=ogrenme.get("references", []),
                    sosyal=ogrenme.get("social", {}),
                    konsolidasyon=ogrenme.get("consolidated", False),
                    uyari=ogrenme.get("warnings", []),
                )
            sonuc = ag_beyin.scan_if_due()
        except (OSError, RuntimeError, ValueError) as error:
            self.jour.log(
                "ag_envanter_hata",
                hata="%s: %s" % (type(error).__name__, str(error)[:200]),
            )
            return
        if sonuc is None:
            return
        for _olay in sonuc.get("olaylar", []) or []:
            self.jour.log("ag_cevre_olay", **olay_alanlari(_olay))
        if sonuc.get("skipped"):
            self.jour.log("ag_envanter_atlandi", neden=sonuc.get("reason"))
        elif sonuc.get("ok"):
            self.jour.log(
                "ag_envanter_tamamlandi",
                aglar=sonuc.get("networks", []),
                cihaz=sonuc.get("hosts", 0),
                port=sonuc.get("ports", 0),
                port_taranan=sonuc.get("port_scan_hosts", 0),
                mdns_servis=sonuc.get("mdns_services", 0),
                secilen_yoklama=sonuc.get("probe"),
                ogrenme_odulu=sonuc.get("probe_reward"),
                uyari=sonuc.get("warnings", []),
                sure=round(time.time() - float(sonuc.get("t", time.time())), 1),
            )
        else:
            self.jour.log(
                "ag_envanter_hata",
                aglar=sonuc.get("networks", []),
                hata=sonuc.get("reason", "bilinmeyen tarama hatasi"),
            )

    def _uykuyu_denetime_al(self, tik: int) -> None:
        """Run one due consolidation job while the organism has spare resources."""
        if self.uyku is None:
            return
        periyot = self.uyku.periyot_icin(self.drives)
        if (
            tik <= 0
            or tik - self._uyku_son_tik < periyot
            or self.drives.energy <= self.uyku.min_enerji
            or self.drives.hunger >= self.uyku.max_ac
        ):
            return
        self._uyku_son_tik = tik
        karar = self.uyku.karar()
        if not karar:
            return

        self.jour.log(
            "uyku_basla",
            ad=karar["ad"],
            veri=karar.get("veri", 0),
        )
        sonuc = self.uyku.uyu(
            karar,
            beyn=self.mind,
            usb_beyn=self.usb_beyn,
            ag_beyin=self.ag_beyin,
            nn_usb=self.nn_usb,
            nn_ag=self.nn_ag,
            nn_ana=self.nn_ana,
            asm_ogren=self.ust.asm_sistemi() if self.ust else None,
        )
        self.jour.log("uyku_bitti", **sonuc)
        if sonuc.get("kod") != 0:
            return

        # Çalışma belleğinden uzun belleğe konsolidasyon (uyku)
        try:
            konsolide_sayisi = self.mind.calisma_bellekten_konsolide(
                strength_esik=0.5, odul_esik=0.0, lr_carpan=0.5
            )
            if konsolide_sayisi:
                self.jour.log(
                    "calisma_bellek_konsolidasyon",
                    adet=konsolide_sayisi,
                )
        except Exception as _e:
            self.jour.log(
                "calisma_bellek_konsolidasyon_hata",
                hata=str(_e)[:200],
            )

        ad = sonuc.get("ad")
        try:
            if ad == "guvenlik" and self.guv.load():
                self.jour.log("guvenlik_reload", samples=self.guv.samples)
            elif ad == "paket" and self.paket_beyin.load():
                self.jour.log("paket_reload", ornek=self.paket_beyin.ornek)
            elif ad in ("dizin", "dizin_kaynak") and self.tez.reload_dizin():
                self.jour.log("dizin_reload", agirlik=self.tez.dizin_agirlik)

            model_path = self.root / "zeka" / "damak.json"
            if not model_path.exists():
                model_path = self.root / "damak.json"
            if model_path.exists():
                disk_mtime = model_path.stat().st_mtime
                if (
                    self.dam._disk_mtime is None
                    or abs(disk_mtime - self.dam._disk_mtime) > 1e-6
                ) and self.dam.load():
                    self.jour.log(
                        "damak_reload",
                        samples=self.dam.samples,
                        kova=len(self.dam.n),
                    )
        except Exception as error:
            self.jour.log(
                "uyku_yeniden_yukleme_hata",
                hat=ad,
                hata=f"{type(error).__name__}: {error}"[:200],
            )

    def _beden_duyularini_olcer(self, tik: int) -> None:
        """Periyodik olarak bu bilgisayarın fiziksel bedeni durumunu ölçer.

        Her 20 tikte bir disk, bellek, kullanıcı varlığı ve sistem yaşı
        bilgilerini günceller. Böylece organizma bu eylemleri kendisi
        seçmese de fiziksel durumu takip edebilir.
        """
        if tik % 20 != 0:
            return
        import re

        # --- Kullanıcı varlığı ---
        try:
            sonuc = self.bod.perform("sense_kullanici")
            _obs = str(sonuc.get("obs", ""))
            _insan = "kullanici_yok" not in _obs and "aktif:" in _obs
        except Exception:
            _insan = self.drives.insan_var

        # --- Sistem yaşı (uptime) ---
        try:
            sonuc = self.bod.perform("sistem_umuru")
            _obs = str(sonuc.get("obs", ""))
            _m = re.search(r"acik:(\d+)g(\d+)s(\d+)", _obs)
            if _m:
                _g, _s, _d = int(_m.group(1)), int(_m.group(2)), int(_m.group(3))
                _saat = _g * 24 + _s + _d / 60.0
            else:
                _saat = self.drives.sistem_saati
        except Exception:
            _saat = self.drives.sistem_saati

        # --- Disk doluluk ---
        try:
            sonuc = self.bod.perform("sense_disk")
            _obs = str(sonuc.get("obs", ""))
            _m = re.search(r"disk:([\d.]+)%", _obs)
            _disk = float(_m.group(1)) if _m else self.drives.disk_yuzde
        except Exception:
            _disk = self.drives.disk_yuzde

        # --- Bellek kullanımı ---
        try:
            sonuc = self.bod.perform("sense_bellek")
            _obs = str(sonuc.get("obs", ""))
            _total = None
            _avail = None
            for _line in _obs.split(";"):
                _line = _line.strip()
                if _line.startswith("MemTotal:"):
                    try:
                        _total = int(_line.split(":")[1].strip().split()[0])
                    except (ValueError, IndexError):
                        pass
                elif _line.startswith("MemAvailable:"):
                    try:
                        _avail = int(_line.split(":")[1].strip().split()[0])
                    except (ValueError, IndexError):
                        pass
            if _total and _avail is not None and _total > 0:
                _bellek = round((_total - _avail) / _total * 100, 1)
            else:
                _bellek = self.drives.bellek_yuzde
        except Exception:
            _bellek = self.drives.bellek_yuzde

        # Vücut parça saglik guncelleme: disk -> benek, bellek -> kalp
        if self.vucut_harita is not None:
            self.vucut_harita.parça_sağlığını_güncelle("benek", max(0.0, 1.0 - _disk / 100.0))
            self.vucut_harita.parça_sağlığını_güncelle("kalp", max(0.0, 1.0 - _bellek / 100.0))

            # Müdahale modu: disk %80 ustu veya bellek %80 ustu ise ac
            müdahale_gerekli = _disk >= 80.0 or _bellek >= 80.0
            if self.kul is not None and hasattr(self.kul, 'müdahale_modu_ayarla'):
                self.kul.müdahale_modu_ayarla(
                    müdahale_gerekli,
                    f"disk={_disk:.1f}% bellek={_bellek:.1f}%"
                )

        self.drives.beden_guncelle(
            _insan,
            _saat,
            _disk,
            _bellek,
            usb_cihaz=getattr(self.drives, "usb_cihaz_sayisi", 0),
            usb_node=getattr(self.drives, "usb_node_sayisi", 0),
        )

    def _asm_ogren_komutunu_calistir(self) -> Optional[Dict[str, Any]]:
        """ASM komutunu senkron çalıştırır; test/araç uyumluluğu için tutulur."""
        if self.drives.energy <= 30.0 or self.drives.in_danger:
            self.jour.log("asm_ogren_atlandi", neden="kaynak_az")
            return None
        komut = self._asm_ogren_komutu_uret()
        try:
            veri = self._asm_komutunu_yurut(komut)
        except Exception as exc:
            sonuc = UzuvSonucu(
                komut.istek_id, komut.uzuv, komut.komut, "hata",
                hata=f"{type(exc).__name__}: {str(exc)[:200]}",
            )
            self.ust.uzuv_sonucu_al(sonuc)
            self.jour.log("asm_ogren_hata", istek_id=komut.istek_id,
                          tur=type(exc).__name__, hata=str(exc)[:200])
            raise
        sonuc = UzuvSonucu(
            komut.istek_id, komut.uzuv, komut.komut, "tamam", veri=veri,
        )
        self.ust.uzuv_sonucu_al(sonuc)
        self.jour.log(
            "asm_ogren_dongu",
            istek_id=sonuc.istek_id,
            **dict(sonuc.veri),
        )
        return veri

    def _asm_ogren_komutu_uret(self) -> UzuvKomutu:
        self._uzuv_istek_sayaci += 1
        return UzuvKomutu(
            self._uzuv_istek_sayaci,
            "asm",
            "ogren",
            {"dakika": 2.0},
        )

    def _asm_komutunu_yurut(self, komut: UzuvKomutu) -> Dict[str, Any]:
        if komut.uzuv != "asm" or komut.komut != "ogren":
            raise ValueError("desteklenmeyen uzuv komutu")
        dakika = komut.veri.get("dakika")
        if isinstance(dakika, bool) or not isinstance(dakika, (int, float)):
            raise ValueError("dakika sayısal olmalı")
        dakika = float(dakika)
        if not math.isfinite(dakika) or dakika < 0:
            raise ValueError("dakika sonlu ve negatif olmayan bir sayı olmalı")
        kilit = getattr(self, "_asm_kilidi", None)
        if kilit is None:
            kilit = threading.Lock()
        with kilit:
            return self.ust.asm_öğren(dakika=dakika, nn_asm=getattr(self, "nn_asm", None))

    def _agir_is_durumunu_topla(
        self, future: Future, komut: UzuvKomutu
    ) -> None:
        try:
            sonuc = UzuvSonucu(
                komut.istek_id, komut.uzuv, komut.komut,
                "tamam", veri=future.result(),
            )
        except Exception as exc:
            sonuc = UzuvSonucu(
                komut.istek_id, komut.uzuv, komut.komut, "hata",
                veri={"tur": type(exc).__name__},
                hata=str(exc)[:200] or type(exc).__name__,
            )
        self._uzuv_sonuc_kuyrugu.put(sonuc)
        with self._agir_is_kilidi:
            if self._agir_is_future is future:
                self._agir_is_future = None

    def _uzuv_sonuclarini_isle(self, tik: int) -> None:
        while True:
            try:
                sonuc = self._uzuv_sonuc_kuyrugu.get_nowait()
            except queue.Empty:
                return
            if not self.ust.uzuv_sonucu_al(sonuc):
                self.jour.log(
                    "uzuv_sonuc_eski",
                    uzuv=sonuc.uzuv,
                    istek_id=sonuc.istek_id,
                    tik=tik,
                )
                continue
            if sonuc.durum == "tamam":
                self.jour.log(
                    "asm_ogren_dongu",
                    istek_id=sonuc.istek_id,
                    **dict(sonuc.veri),
                )
                # ASM sonucu kuyruktan geldi: bekleyen üst-beyin kararıyla ödülü bağla
                if (getattr(self, "_asm_pending", None) is not None
                        and sonuc.istek_id == getattr(self, "_asm_pending", {}).get("istek_id")):
                    asm_son = dict(sonuc.veri)
                    upper_reward = self.reward_h.ust_beyn_odulu(
                        reward=0.0,
                        komut="asm_ogren",
                        sinyal=self._asm_pending["stim"],
                        drives_state={},
                        asm_son=asm_son,
                    )
                    self.ust.ogren(
                        self._asm_pending["stim"],
                        self._asm_pending["idx"],
                        upper_reward,
                        keşif=False,
                    )
                    self.jour.log(
                        "ust_ogren_asm_sonuc",
                        idx=self._asm_pending["idx"],
                        odul=round(upper_reward, 4),
                        oturum_gorev=asm_son.get("oturum_gorev", 0),
                        oturum_cozulen=asm_son.get("oturum_cozulen", 0),
                    )
                    self._asm_pending = None
                # İşçi süreci diske yazmış olabilir; güncel ağırlıkları oku.
                nn_asm = getattr(self, "nn_asm", None)
                if nn_asm is not None:
                    try:
                        nn_asm._yükle()
                        nn_asm._transpoze_güncelle()
                    except Exception:
                        self.jour.log(
                            "nn_asm_yukleme_hata",
                            istek_id=sonuc.istek_id,
                        )
            else:
                self.jour.log(
                    "asm_ogren_hata",
                    istek_id=sonuc.istek_id,
                    tur=sonuc.veri.get("tur", "Exception"),
                    hata=sonuc.hata,
                )

    def _asm_ogren_komutunu_baslat(self) -> Optional[Dict[str, Any]]:
        """ASM oturumunu tek işçiyle başlatır; yaşam tığı bloklanmaz."""
        if self.drives.energy <= 30.0 or self.drives.in_danger:
            self.jour.log("asm_ogren_atlandi", neden="kaynak_az")
            return None

        with self._agir_is_kilidi:
            if (
                self._agir_is_future is not None
                and not self._agir_is_future.done()
            ):
                self.jour.log("asm_ogren_atlandi", neden="is_zaten_calisiyor")
                return {"durum": "calisiyor"}

            komut = self._asm_ogren_komutu_uret()
            future = self._agir_is_kuyrugu.submit(
                _asm_worker_gorevi,
                str(getattr(self, "root", Path.cwd())),
                float(komut.veri["dakika"]),
                int(getattr(self.ust, "seed", 7) or 7),
            )
            self._agir_is_future = future
        future.add_done_callback(
            lambda completed: self._agir_is_durumunu_topla(completed, komut)
        )
        self.jour.log(
            "asm_ogren_basladi", dakika=2.0, istek_id=komut.istek_id
        )
        return {"durum": "basladi"}

    def _guvenli_dsl_denetle(self, tik):
        """Salt-okunan sistem snapshot/DSL denetimi; mutasyon çalıştırmaz."""
        try:
            once_yol, once_veri = self.guvenli_degisim.snapshot()
            islem = {
                "port": self.guvenli_dsl.islem("port_listele"),
                "servis": self.guvenli_dsl.islem("servis_durumu", "core"),
                "paket": self.guvenli_dsl.islem("paket_bilgi"),
            }
            after_yol, after_veri = self.guvenli_degisim.snapshot()
            dogrulama = self.guvenli_degisim.dogrula(once_yol, after_yol)
            import hashlib
            once_sha = hashlib.sha1(Path(once_yol).read_bytes()).hexdigest()[:12]
            after_sha = hashlib.sha1(Path(after_yol).read_bytes()).hexdigest()[:12]
            self.jour.log(
                "guvenli_sistem_denetim",
                tik=int(tik),
                islem={k:v["islem"] for k,v in islem.items()},
                rc={k:v["sandbox"].get("rc") for k,v in islem.items()},
                basarili=bool(dogrulama.get("basarili")),
                once=str(once_yol), once_sha=once_sha,
                after_sha=after_sha, sonra=str(after_yol),
            )
            if getattr(self, "benlik", None) is not None:
                try:
                    oz = getattr(self, "oz", None); hedefler = oz.durum() if oz is not None and hasattr(oz, "durum") else {}
                    ust = getattr(self, "ust", None); asm = ust.asm_istatistik() if ust is not None and hasattr(ust, "asm_istatistik") else {}
                    self.benlik.kaydet(tik=int(tik), hedefler=hedefler, asm=asm, sistem=self.sistem_bedeni)
                    self.benlik.gelisim_ekle({"olay": "guvenli_sistem_denetim", "tik": int(tik), "basarili": bool(dogrulama.get("basarili")), "once_sha": once_sha, "after_sha": after_sha})
                except Exception:
                    pass
            return dogrulama
        except Exception as exc:
            self.jour.log("guvenli_sistem_denetim_hata", tik=int(tik), hata=str(exc)[:200])
            return None


    def _sensor_kesif_calistir(self, adim_no: int,
                               sensor_yolu: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Donanim sensör kesif adimini calistirir ve sonucu kaydeder.

        Basarili olunca son_sensor_keşif_bilgisi guncellenir ve bir sonraki
        reward hesaplamada kullanilir.
        """
        sonuc = self.sensor_kesif_motoru.kesfet(
            adim_no=adim_no,
            sensor_yolu=sensor_yolu,
            dogrula=True,
        )
        if sonuc.get("basarili"):
            self.son_sensor_keşif_bilgisi = {
                "adım_no": sonuc["adım"],
                "başarılı": True,
                "kapasite_artış": sonuc.get("kapasite_artış", {}),
            }
            self.jour.log("sensor_keşif_basarili", **sonuc)
        else:
            self.son_sensor_keşif_bilgisi = {
                "adım_no": adim_no,
                "başarılı": False,
                "kapasite_artış": {},
            }
            self.jour.log("sensor_keşif_basarisiz", hata=sonuc.get("hata"))
        return sonuc


    def _periyodik_10(
        self,
        stim: str,
        act: str,
        reward: float,
        res: Dict[str, Any],
        feasible: List[str],
    ) -> None:
        """Her 10 tikte bir öğrenme / beyin günlüğü."""
        self.jour.log(
            "learn",
            tick=self.state.get("ticks"),
            hedef=res.get("hedef_tip") or self.hedef_tip,
            dogru=(res.get("dogru")
                   if isinstance(res.get("dogru"), bool) else None),
            dogrulanmis=bool(res.get("dogrulanmis", False)),
            stim=stim,
            action=act,
            w=round(self.mind.score(stim, act), 2),
            R=round(reward, 4),
            R_merak=round(float(res.get("merak", 0.0)), 2),
            S=round(self.drives.sikilma, 2),
            # ---------- Yeni: Bu bilgisayarın bedeni (Aşama 8) ----------
            insan_var=bool(self.drives.insan_var),
            sistem_saati=self.drives.sistem_saati,
            disk_yuzde=self.drives.disk_yuzde,
            bellek_yuzde=self.drives.bellek_yuzde,
            # ---------- Yeni: USB — kernel seviyesinde (Aşama 10) ----------
            usb_cihaz_sayisi=self.drives.usb_cihaz_sayisi,
            usb_node_sayisi=self.drives.usb_node_sayisi,
            # ---------- Yeni: Ruh hali / mood vektörü (Aşama 9) ----------
            mood_mutluluk=getattr(self.drives, "mood", {}).get("mutluluk", 0),
            mood_korku=getattr(self.drives, "mood", {}).get("korku", 0),
            mood_guven=getattr(self.drives, "mood", {}).get("guven", 0),
            mood_merak=getattr(self.drives, "mood", {}).get("merak", 0),
            mood_sikilma=getattr(self.drives, "mood", {}).get("sikilma", 0),
            mood_dominant=getattr(self.drives, "mood_dominant", "-"),
            mood_beden_baski=getattr(self.drives, "mood", {}).get("beden_baski", 0),
            mood_yasam_istegi=getattr(self.drives, "mood", {}).get("yasam_istegi", 0.5),
        )
        self.mind.save(self.brain_path)
        try:
            # state["ticks"] her başlatmada sıfırlanır: zamanlama gerçek saate bağlı tikle yapılır
            _oz_tik = (self.oz.zaman_tiki() if hasattr(self.oz, "zaman_tiki")
                       else int(self.state.get("ticks") or 0))
            _olcum = self.oz.olc(_oz_tik) if hasattr(self.oz, "olc") else None
            if _olcum:
                self.jour.log("oz_hedef_olcum", **_olcum)
            _yansima = self.oz.yansima(_oz_tik) if hasattr(self.oz, "yansima") else None
            if _yansima:
                self.jour.log("oz_hedef_yansima", **_yansima)
            if hasattr(self.oz, "kaydet"):
                self.oz.kaydet()
        except Exception as _e:
            self.jour.log("oz_hedef_kayit_hata", hata=str(_e)[:200])
        self.jour.log("oz_hedef", **self.oz.durum())
        _oz_h = self.oz.mevcut_hedef()
        if _oz_h:
            self.jour.log("oz_hedef_hedef", **_oz_h)
        try:
            _tahmin, _skor = self.dusun.dusun_ve_sec(
                self._sinyal_ust, feasible
            )
            self.jour.log(
                "dusunme_plan",
                eylem=_tahmin,
                skor=round(_skor, 4) if _skor is not None else None,
                guven=(round(self.dusun.guven(self._sinyal_ust, _tahmin), 3)
                       if _tahmin is not None else 0.0),
                samples=self.dusun.samples,
            )
            self.dusun.save()
        except Exception as _e:
            self.jour.log("dusunme_hata", hata=str(_e))

    def _tutarlilik_denetle(self) -> None:
        """Tek kaynak-of-truth: journal, brain.json ve sistem durumu
        arasında tutarsızlık tespit edilir; bozuksa 'degraded' kaydedilir."""
        import json
        bozuk = []
        # 1. brain.json var ve geçerli JSON olmalı
        brain_path = Path(self.brain_path)
        if not brain_path.exists():
            bozuk.append("brain.json_yok")
        else:
            try:
                json.loads(brain_path.read_text(encoding="utf-8"))
            except ValueError:
                bozuk.append("brain.json_bozuk")
        # 2. journal.jsonl son satırı geçerli JSON olmalı
        jour_path = self.root / "journal.jsonl"
        if jour_path.exists():
            try:
                son = jour_path.read_text(encoding="utf-8").strip().splitlines()[-1]
                json.loads(son)
            except (IndexError, ValueError):
                bozuk.append("journal_bozuk")
        # 3. Enerji sıfırsa ama beyin dosyası varsa çelişki
        if self.drives.energy <= 0 and brain_path.exists():
            bozuk.append("enerji_sifir_beyin_var")
        if bozuk:
            self.jour.log("tutarlilik_bozuk", nedenler=bozuk,
                          ticks=self.state.get("ticks"),
                          durum="degraded")

    def _arsiv_retansiyon(self, hedef: Optional[str]) -> int:
        """Arşiv retansiyonu; yaşam döngüsü main modülüne bağlı olmamalı."""
        if hedef is None:
            hedef = str(self.root / "arsiv" / "journal_20000101_000000.jsonl")
        try:
            return journal_mod.arsiv_temizle(
                str(Path(hedef).parent),
                max_gun=30,
                toplam_mb=2048,
                korunacak=50,
            )
        except OSError as exc:
            self.jour.log(
                "arsiv_retansiyon_hata", hedef=hedef, hata=str(exc)
            )
            return 0

    # ------------------------------------------------------------------ yardimcilar


    def _kesif_araligi(self) -> int:
        """Güvenli durumda yerel keşfi 40, diğer durumlarda 100 tikte yap."""
        hedef = getattr(self, "hedef_tip", None) or ""
        if hedef.startswith("AG_") or hedef == "BENI_TARA":
            return 100
        return 40 if self.drives.safe_to_explore else 100

    def _beslenmeyi_sinirla(self, stim, feasible, act):
        """Açken mevcut yemeği seç; tokken gereksiz yemeyi engelle.

        H=0 (tok) olduğunda eat'i forced etmez — boş ceza döngüsünü kırar.
        needs_food düşük enerjiden de kaynaklanabilir; o durumda H düşükse
        eat yerine rest/diğer eylemler denenir.
        """
        if self.drives.needs_food:
            _hunger = float(getattr(self.drives, "hunger", 0.0) or 0.0)
            if _hunger > 15.0 and getattr(self, "_yemek_var_ust", False):
                if "eat" not in feasible:
                    feasible = [*feasible, "eat"]
                if act != "eat":
                    self.jour.log(
                        "acil_beslenme_onceligi",
                        onceki=act,
                        energy=round(self.drives.energy, 1),
                        hunger=round(self.drives.hunger, 1),
                    )
                return feasible, "eat"
            feasible = [action for action in feasible if action != "eat"]
            if act == "eat":
                act = self.mind.decide(stim, feasible) if feasible else "rest"
            return feasible, act
        feasible = [action for action in feasible if action != "eat"]
        if act == "eat":
            act = self.mind.decide(stim, feasible) if feasible else "rest"
        return feasible, act

    def _damak_yemek_sonucunu_ogren(self, path, res, pred):
        if not path or not res.get("kutu") or self.dam is None:
            return False
        kcfg = self.cfg.get("kurallar") or self.cfg
        feats = damak_mod.ozellikler(
            path.split("/")[-1], kcfg, path=path
        )
        actual = float(res["gain"])
        tahmin = float(pred) if pred is not None else self.dam.tahmin(feats)
        self.dam.ogren(feats, actual)
        self.jour.log(
            "damak_ogren",
            dosya=path,
            tahmin=round(tahmin, 3),
            gercek=actual,
            hata=round(actual - tahmin, 3),
            samples=self.dam.samples,
        )
        return True




    # ------------------------------------------------------------------ yardimcilar

    def _surpriz_ust(self) -> float:
        """IDX_SURPRIZ girdisi (topla_sinyalleri ÷5 ile [0,1]'e çevirir).

        Atölyenin merakı alt sınır olarak kalır; üstüne dünya-ΔS modelinin tahmin hatası
        (önceki tikte UYGULANAN hamlenin beklenen vs gerçek Δz farkı, 1 tik gecikmeli) biner.
        cfg["surpriz_dunya_delta"]=False ile yalnızca atölye değeri kullanılır.
        """
        atolye = float(getattr(self.atolye, "model", {}).get("surpriz", 0.0))
        if not getattr(self.ust, "surpriz_dunya_delta", False):
            return atolye
        return max(atolye, 5.0 * float(getattr(self.ust, "son_surpriz", 0.0)))

    def _topla_sinyal_ust(self) -> List[float]:
        """Üst beyin (MLP) için SINYAL_BOYUT'luk numeric vektör döndürür."""
        import noral_beyn as ust_beyn_mod
        import queue
        door_msgs = []
        if self.door is not None:
            try:
                while True:
                    _dm = self.door.msgs.get_nowait()
                    door_msgs.append(_dm)
            except queue.Empty:
                pass
            except Exception:
                pass

        feats_damak = None
        try:
            import damak as damak_mod
            kcfg = self.cfg.get("kurallar") or self.cfg
            feats_damak = damak_mod.ozellikler("dummy", kcfg, path="dummy")
        except Exception:
            pass

        # ---------- Yeni: Beden duyuları (Aşama 1) ----------
        _cpu = self.bod.sense_cpu() if self.bod else {"cpu_yuk": 0.0}
        _proses = self.bod.sense_proses() if self.bod else {"proses_norm": 0.0}
        _disk_baski = max(0.0, (self.drives.disk_yuzde - 80.0) / 20.0)
        _bellek_baski = max(0.0, (self.drives.bellek_yuzde - 80.0) / 20.0)
        _beden_baski = max(_disk_baski, _bellek_baski)
        _sistem_bedeni = self.sistem_bedeni if isinstance(self.sistem_bedeni, dict) else {}
        _debian_paket_norm = min(1.0, float(_sistem_bedeni.get("kurulu_paket", 0)) / 5000.0)
        _debian_servis_norm = min(1.0, float(len(_sistem_bedeni.get("servisler", []))) / 100.0)
        _debian_port_norm = min(1.0, float(len(_sistem_bedeni.get("dinleyen_portlar", []))) / 30.0)
        sok_bekliyor = bool(self._sok_kuyrugu)
        _sok_kuyrugu = self._sok_kuyrugu if isinstance(self._sok_kuyrugu, (list, deque)) else []
        sok_miktari = max(
            (float(sok["miktar"]) for sok in _sok_kuyrugu if isinstance(sok, dict)),
            default=0.0,
        )

        s_t = ust_beyn_mod.topla_sinyalleri(
            drives=self.drives,
            mind=self.mind,
            dam=self.dam,
            guv=self.guv,
            surec=self.sur,
            door_msgs=door_msgs,
            olum=self.olum_beyin,
            context="act",
            feats_damak=feats_damak,
            E=self.drives.energy,
            H=self.drives.hunger,
            sarsinti=sok_miktari,
            yemek_var=self._yemek_var_ust,
            gorev_aktif=bool(self.hedef_tip),
            surpriz=self._surpriz_ust(),
            dunya_bozuk=False,
            olum_feats=None,
            cpu_yuk=_cpu.get("cpu_yuk", 0.0),
            proses_norm=_proses.get("proses_norm", 0.0),
            disk_yuzde_norm=self.drives.disk_yuzde / 100.0,
            mesaj_var=(
                1.0 if door_msgs or self._gorev_onerisi_var()
                or sok_bekliyor else 0.0
            ),
            shock_pending=1.0 if sok_bekliyor else 0.0,
            shock_miktar=min(1.0, sok_miktari / 200.0),
            bellek_yuzde_norm=self.drives.bellek_yuzde / 100.0,
            usb_cihaz_norm=min(1.0, self.drives.usb_cihaz_sayisi / 50.0),
            usb_keşif_bonusu=self.drives.usb_keşif_bonusu,
            ag_baglanti_norm=0.0,
            insan_var=self.drives.insan_var,
            sistem_saati_norm=min(1.0, self.drives.sistem_saati / 86400.0),
            disk_baski=_disk_baski,
            bellek_baski=_bellek_baski,
            beden_baski=_beden_baski,
            debian_paket_norm=_debian_paket_norm,
            debian_servis_norm=_debian_servis_norm,
            debian_port_norm=_debian_port_norm,
        )
        # Dönen vektör HAM S_t'dir: dusunme / nn_ana / ust.sec / kavram hafızası eski
        # 48 boyutlu sözleşmeyi görür. ΔS ve E_{t-1} beyinde ayrı kanal olarak hesaplanır.
        _zg = getattr(self.ust, "zamansal_guncelle", None)
        if _zg is not None:
            try:
                _zg(s_t)
            except Exception as _e:
                self.jour.log("zamansal_guncelle_hata", hata=str(_e))
        return s_t

    def _topla_sinyal(self) -> str:
        """Pipe-ayrılmış sinyal stringi döndürür (brain.stimulus() ile uyumlu)."""
        world = self.home_world.observe()
        signature = tuple(world["tokens"])
        if signature != self._home_world_signature:
            self._home_world_signature = signature
            self.jour.log(
                "home_world",
                tokens=list(signature),
                local=world["local"],
                internet=world["internet"],
                internet_enabled=world["internet_enabled"],
            )
        eb, hb = self.drives.bins()
        e_ince = "e:%d" % min(15, max(0, int(self.drives.energy // 10)))
        h_ince = "h:%d" % min(10, max(0, int(self.drives.hunger // 10)))
        parcalar = [
            eb, hb, e_ince, h_ince,
            self.bod.location[:6] or "kok",
            self.bod.last_food_loc[:6] or "-",
            "act:" + self.state.get("last", "-")[:10],
        ]
        parcalar.extend(world["tokens"])
        bedeni = getattr(self, "sistem_bedeni", {}) or {}
        dagitim = bedeni.get("dagitim", {}) if isinstance(bedeni, dict) else {}
        if dagitim.get("kod_adi"):
            parcalar.append("os:debian-" + str(dagitim.get("kod_adi", "")).lower())
        parcalar.append("kernel:" + str(bedeni.get("kernel", "bilinmiyor")).split("-")[0])
        parcalar.append("paket:%d" % min(100, int(bedeni.get("kurulu_paket", 0)) // 30))
        parcalar.append("servis:%d" % min(30, len(bedeni.get("servisler", []))))
        parcalar.append("port:%d" % min(20, len(bedeni.get("dinleyen_portlar", []))))
        if self.hedef_tip:
            parcalar.append("gorev:" + self.hedef_tip)
            tip = self.hedef_tip.split(":", 1)[1] if ":" in self.hedef_tip else self.hedef_tip
            aile_map = getattr(self.mind, "AILE", None)
            aile = aile_map.get(tip) if isinstance(aile_map, dict) else None
            if aile:
                parcalar.append("gorev_aile:" + aile)
        parcalar.extend(self._gorev_onerisi_tokenlari())
        sur_eksik = getattr(self.sur, "eksik", False)
        sur_yeni = getattr(self.sur, "yeni", False)
        if getattr(self, "uzuv_risk", False):
            parcalar.append("sistem:RISK")
        elif sur_eksik:
            parcalar.append("sistem:EKSIK")
        elif sur_yeni:
            parcalar.append("sistem:YENI")
        son_cmd = self.state.get("last", "-")
        if son_cmd and son_cmd != "-":
            parcalar.append("son:" + son_cmd)
        ag_beyin = getattr(self, "ag_beyin", None)
        if ag_beyin is not None:
            parcalar.extend(ag_beyin.stimulus_tokens())
        deneme = getattr(self.kul, "hedef_deneme", 0) + 1 if self.hedef_tip else None
        if deneme:
            n = min(int(deneme), 3)
            parcalar.append("deneme:%d+" % n if n >= 3 else "deneme:%d" % n)
        ara = bool(getattr(self.kul, "ara", None)) if self.hedef_tip else None
        if ara is not None:
            parcalar.append("ara:var" if ara else "ara:yok")
        _sk = getattr(self.drives, "sikilma", 0.0)
        if _sk >= 0.66:
            parcalar.append("sikilma:2")
        elif _sk >= 0.33:
            parcalar.append("sikilma:1")
        _sn = getattr(self.atolye, "model", {}).get("surpriz", 0.0)
        if _sn >= 1.0:
            parcalar.append("surpriz:%d|surpriz:var" % (0 if _sn < 0.3 else 1 if _sn < 1.0 else 2 if _sn < 3.0 else 3))
        elif _sn > 0:
            parcalar.append("surpriz:%d" % (0 if _sn < 0.3 else 1 if _sn < 1.0 else 2 if _sn < 3.0 else 3))
        return "|".join(parcalar)

    # ------------------------------------------------------------------ gunluk_olcum entegrasyonu
    def _gunluk_olcum_sonucunu_journa_yaz(self) -> None:
        """gunluk_olcum.jsonl'deki son ölçümü organism journal'ına yazar.

        Bu sayede ASM ölçüm sonuçları (düz/ağırlık/tam/nn koşulları,
        başarı oranları, deneme sayıları) organizmanın günlüğünde
        takip edilebilir olur.
        """
        yol = Path(self.root) / "gunluk_olcum.jsonl"
        if not yol.exists():
            return
        try:
            son_satir = None
            with open(yol, encoding="utf-8") as f:
                for satir in f:
                    satir = satir.strip()
                    if satir:
                        son_satir = satir
            if son_satir is None:
                return
            kayit = json.loads(son_satir)
            self.jour.log(
                "gunluk_olcum_sonuc",
                zaman=kayit.get("zaman"),
                sinav_id=kayit.get("sinav_id"),
                butce=kayit.get("butce"),
                seviyeler=kayit.get("seviyeler"),
                kod=kayit.get("kod"),
                state_toplam_gorev=(kayit.get("state") or {}).get("toplam_gorev"),
                state_max_seviye=(kayit.get("state") or {}).get("max_seviye"),
                state_baglam=(kayit.get("state") or {}).get("baglam"),
                state_primitif=(kayit.get("state") or {}).get("primitif"),
                state_kayitli_program=(kayit.get("state") or {}).get("kayitli_program"),
                sonuc={
                    k: v.get("toplam", {}) for k, v in (kayit.get("sonuc") or {}).items()
                },
                eslesik=kayit.get("eslesik", {}),
                akis_analizi=kayit.get("akis_analizi", {}),
            )
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self.jour.log(
                "gunluk_olcum_journa_hata", hata=str(exc)[:200]
            )


