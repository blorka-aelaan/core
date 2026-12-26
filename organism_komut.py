"""organism_komut.py — Komut beyni ile organism entegrasyonu.

Komut beyni (komut_beyn.py) ayrı bir ProcessPoolExecutor sürecinde
çalışır. Bu modül organism.py ile köprü görevi görür:

1. intent gönderir (ProcessPoolExecutor.submit)
2. sonuç kuyruğundan komut seçimini alır
3. kullan.py ile komutu çalıştırır
4. sonucu (başarılı/başarısız, ödül) KomutBeyn'e geri besler

organism.py'da sadece 3 çağrı yapılır:
    komut_entegrasyon = KomutEntegrasyon(self)
    komut_entegrasyon.baslat()          # __init__'te
    secim = komut_entegrasyon.komut_sec(intent, stim)   # tick'te
    komut_entegrasyon.ogren(komut, basarili, odul)      # sonuçtan sonra
"""

from __future__ import annotations

import queue
import threading
from concurrent.futures import Future, ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

import komut_beyn_isci
from komut_beyn import KomutBeyn


class KomutEntegrasyon:
    """Komut beyni ile organism arasında köprü."""

    def __init__(self, organism: Any, root: Path | str = None,
                 seed: int = 7):
        self.organism = organism
        self.root = Path(root or organism.root)
        self.seed = seed

        # Komut beyni (ana sürece bellekte, öğrenme için)
        self.beyn = KomutBeyn(root=self.root, seed=seed)

        # İşçi havuzu (komut seçimi için ayrı süreç)
        self._isci_havuzu = ProcessPoolExecutor(
            max_workers=1,
        )
        self._isci_future: Optional[Future] = None
        self._isci_kilidi = threading.Lock()
        self._bekleyen_secim: Optional[Dict[str, Any]] = None

    # ---------------------------------------------------------------- komut seçimi
    def komut_sec(self, intent: str, stim: List[float]) -> Optional[Dict[str, Any]]:
        """Intent'e göre komut seçer (ayrı süreçte).

        Döner: komut_beyn_isci_gorevi'nin dönüş sözlüğü veya None.
        Aynı anda yalnızca bir seçim beklenir.
        """
        with self._isci_kilidi:
            if (self._isci_future is not None
                    and not self._isci_future.done()):
                return {"durum": "calisiyor", "komut": None}

            self._isci_future = self._isci_havuzu.submit(
                komut_beyn_isci.komut_beyn_isci_gorevi,
                str(self.root),
                intent,
                stim,
                self.seed,
            )
            self._bekleyen_secim = {
                "intent": intent,
                "stim": list(stim),
            }
        return self._isci_secimi_al()

    def _isci_secimi_al(self) -> Optional[Dict[str, Any]]:
        """İşçi sürecinden seçim sonucunu alır (zaten kilit içinde çağrılmalı)."""
        if self._isci_future is None:
            return None
        if not self._isci_future.done():
            return {"durum": "calisiyor", "komut": None}
        try:
            sonuc = self._isci_future.result()
        except Exception as exc:
            self.organism.jour.log(
                "komut_beyn_hata", hata=str(exc)[:200],
            )
            self._isci_future = None
            self._bekleyen_secim = None
            return {"durum": "hata", "komut": None, "hata": str(exc)[:200]}
        self._isci_future = None
        self._bekleyen_secim = None
        return sonuc

    def komut_secimi_hazir_mi(self) -> bool:
        """İşçi sürecinden seçim sonucu hazır mı?"""
        with self._isci_kilidi:
            return (self._isci_future is not None
                    and self._isci_future.done())

    def komut_secimini_tamamla(self) -> Optional[Dict[str, Any]]:
        """Bekleyen seçim sonucunu alır (komut_sec'den sonra çağrılır)."""
        with self._isci_kilidi:
            return self._isci_secimi_al()

    # ---------------------------------------------------------------- öğrenme
    def ogren(self, komut: str, basarili: bool, odul: float,
              intent: str = "") -> None:
        """Komut sonucundan KomutBeyn'i öğretir ve kaydeder."""
        self.beyn.ogren(komut, basarili, odul, intent)

    def rapor(self) -> Dict[str, Any]:
        """Komut beyni durumu raporu."""
        return self.beyn.rapor()

    def kapat(self) -> None:
        """İşçi havuzunu kapatır."""
        with self._isci_kilidi:
            if self._isci_future is not None:
                self._isci_future.cancel()
            self._isci_havuzu.shutdown(wait=False, cancel_futures=True)