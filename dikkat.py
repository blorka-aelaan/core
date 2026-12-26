"""dikkat.py — Dikkat odaklama (attention) organı.

Organizma tüm 48 boyutlu sinyali aynı anda işlemez. Homeostaz,
tehlike ve açlık durumuna göre hangi sinyal boyutlarının daha çok
ağırlıklı olduğunu belirler. Bu, varlığın \"ne üzerinde durduğu\"
hisini verir ve karar mekanizmasına yön verir.
"""

from __future__ import annotations

from typing import Any

import noral_beyn as nb


class DikkatOdagi:
    """
    Anlık dikkat ağırlıkları: sinyal vektörünün her boyutuna bir çarpan
    uygular. Tehlikede enerji/acı/tehlike boyutları, açlıkta enerji ve
    açlık boyutları, rahatlamada keşif ve görev boyutları öne çıkar.
    """

    def __init__(self, boyut: int = nb.SINYAL_BOYUT) -> None:
        self.boyut = int(boyut)
        self.agirliklar: list[float] = [1.0] * self.boyut
        self.son_odak_indeksleri: list[int] = []

    def guncelle(
        self,
        drives: Any,
        stim_ust: list[float],
        context: str = "",
    ) -> list[float]:
        """
        Dönüş: ağırlıklandırılmış sinyal vektörü (aynı boyutta).

        Ayrıca `son_odak_indeksleri` güncellenir — dışarıdan
        \"ne üzerinde durulduğu\" sorgulanabilmesi için.
        """
        w = [1.0] * self.boyut

        energy = float(getattr(drives, "energy", 50.0))
        hunger = float(getattr(drives, "hunger", 30.0))
        _pain = getattr(drives, "pain", 0.0)
        try:
            pain = float(_pain() if callable(_pain) else _pain)
        except (TypeError, ValueError):
            pain = 0.0
        pain = max(0.0, min(1.0, pain))
        in_danger = bool(getattr(drives, "in_danger", False))
        e_cap = max(1.0, float(getattr(drives, "energy_cap", 150)))
        e_ratio = max(0.0, min(1.0, energy / e_cap))

        # Yardımcı: sadece gecerli indekslerde agirlik ata
        def _set(idx: int, deger: float) -> None:
            if 0 <= idx < self.boyut:
                w[idx] = deger

        # --- Tehlike: enerji, acı, tehlike boyutlarına yoğunlaş ---
        if in_danger or pain > 0.5 or energy < 30.0:
            _set(nb.IDX_ENERJI, 2.2)
            _set(nb.IDX_ACI, 2.2)
            _set(nb.IDX_TEHLIKE, 2.2)
            _set(nb.IDX_ACLIK, 1.4)
        # --- Açlık: enerji ve açlık boyutlarına odaklan ---
        elif e_ratio < 0.60 or hunger > 60.0:
            _set(nb.IDX_ENERJI, 1.6)
            _set(nb.IDX_ACLIK, 1.6)
            _set(nb.IDX_GOREV, 1.1)
        # --- Rahatlama: keşif, sürpriz ve görev boyutlarına yer ver ---
        else:
            _set(nb.IDX_SURPRIZ, 1.4)
            _set(nb.IDX_GOREV, 1.3)
            _set(nb.IDX_MESAJ_VAR, 1.2)

        # Agirliklari uygula
        agirlikli = [stim_ust[i] * w[i] for i in range(self.boyut)]

        # En çok odaklanan 8 boyutu kaydet
        self.son_odak_indeksleri = sorted(
            range(self.boyut), key=lambda i: w[i], reverse=True
        )[:8]
        self.agirliklar = w
        return agirlikli

    def odak_raporu(self) -> dict[str, Any]:
        """Son dikkat odaklarının kisa raporu."""
        en_yuksek = sorted(
            enumerate(self.agirliklar), key=lambda kv: kv[1], reverse=True
        )[:5]
        return {
            "en_cok_odaklanan": [
                {"boyut": i, "agirlik": round(w, 3)} for i, w in en_yuksek if w > 1.0
            ],
            "toplam_agirlik": round(sum(self.agirliklar), 2),
        }