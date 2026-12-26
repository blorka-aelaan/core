"""komut_beyn_isci.py — Komut beyni işçi fonksiyonu (ayrı süreç).

ProcessPoolExecutor.submit için kullanılır. Sadece ilkel tipler alır
(str, list[float], int) ve kendi içinde KomutBeyn'i başlatarak komut seçer.

KomutBeyn örneği modül seviyesinde önbelleklenir: her çağrıda yeniden
diskten yükleme yapılmaz, sadece ilk çağrıda yüklenir.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any, Dict, List, Optional

from komut_beyn import KomutBeyn

# Modül seviyesinde önbellek: (root_str, seed) -> KomutBeyn
_isci_onbellek: Dict[tuple, KomutBeyn] = {}


def _beyn_al(root_str: str, seed: int = 7) -> KomutBeyn:
    """Önbellekten KomutBeyn döner; yoksa oluşturur ve önbelleğe alır."""
    anahtar = (root_str, seed)
    beyn = _isci_onbellek.get(anahtar)
    if beyn is None:
        beyn = KomutBeyn(root=root_str, seed=seed)
        _isci_onbellek[anahtar] = beyn
    return beyn


def komut_beyn_isci_gorevi(
    root_str: str,
    intent: str,
    stim: List[float],
    seed: int = 7,
) -> Dict[str, Any]:
    """2. çekirdekte çalışan komut beyni işçisi.

    Komut_ogrenme.json'u okur, intent'e göre en uygun komutu seçer
    ve sonuç sözlüğü döndürür. Karmaşık nesne hiçbir süreçler arası
    taşınmaz; sadece str, list[float], int gönderilir.
    """
    beyn = _beyn_al(root_str, seed)
    secim = beyn.komut_sec(intent, stim)
    if secim is None:
        return {"durum": "yok", "komut": None, "kategori": None, "skor": 0.0}
    return {
        "durum": "var",
        "komut": secim["komut"],
        "kategori": secim["kategori"],
        "skor": secim["skor"],
        "genel_skor": secim.get("genel_skor", secim["skor"]),
        "intent_skor": secim.get("intent_skor", 0.0),
        "aciklama": secim.get("aciklama", ""),
        "guvenli_mi": secim.get("guvenli_mi", True),
        "vucut_parcasi": secim.get("vucut_parcasi", "bilinmiyor"),
        "paths": secim.get("paths", []),
        "argv": secim.get("argv", [secim["komut"]]),
        "epsilon": secim.get("epsilon", 0.1),
        "intent": intent,
    }