"""miras.py — Ölüm bilinci ve miras aktarımı.

Organizmanın "sonuna ereceğim" bilinci ve ölümden önce aktarılacak
bilgi deposu. Ölüm riski arttıkça acil hedeflerin önceliği artar;
ölüm anında kalıcı bilgi (hedefler, değerler, biyografi, dersler)
`zeka/miras.json`'a yazılır. Yeni bir organizma bu dosyayı okuyup
öncekinin deneyiminden devam edebilir.

Salt-okunur davranış değiştirmez: yalnızca okur/yazar, kararları
 etkileyen bir "ölüm riski" sinyali üretir.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class Miras:
    """Ölümden önce aktarılacak kalıcı bilgi deposu.

    Alanlar:
      * hedefler: organizmanın son anki hedefleri ve ilerlemeleri
      * deger_profili: değer ve mizac profili
      * biyografi: öz-biyografi özeti
      * dersler: önemli deneyimler (ne çalıştı, ne çalışmadı)
      * olum: ölüm bilgisi (sebep, tik, yas)
      * versiyon: miras format sürümü
    """

    SURUM = 1

    def __init__(self, yol: Path | str):
        self.yol = Path(yol)
        self.veri: Dict[str, Any] = {
            "surum": self.SURUM,
            "olusturma_zaman": time.time(),
            "guncelleme_zaman": time.time(),
            "hedefler": [],
            "deger_profili": {},
            "mizac": {},
            "biyografi": {},
            "dersler": [],
            "olum": None,
        }
        self._yukle()

    # ---------------------------------------------------------------- yükleme / kayıt
    def _yukle(self) -> None:
        if not self.yol.exists():
            return
        try:
            veri = json.loads(self.yol.read_text(encoding="utf-8"))
            if isinstance(veri, dict):
                self.veri = veri
        except (OSError, ValueError):
            pass

    def kaydet(self) -> bool:
        try:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            self.veri["guncelleme_zaman"] = time.time()
            tmp = self.yol.with_name(self.yol.name + ".tmp")
            tmp.write_text(
                json.dumps(self.veri, ensure_ascii=False, indent=1),
                encoding="utf-8",
            )
            os.replace(tmp, self.yol)
            return True
        except OSError:
            return False

    # ---------------------------------------------------------------- güncelleme
    def guncelle_hedefler(self, hedefler: List[Dict[str, Any]]) -> None:
        """Son anki hedef durumunu kaydeder."""
        temiz = []
        for h in hedefler:
            temiz.append({
                "id": h.get("id"),
                "baslik": h.get("baslik"),
                "durum": h.get("durum"),
                "seviye": h.get("seviye"),
                "ilerleme": (h.get("ilerleme") or {}).get("oran", 0.0),
                "tamamlandi": h.get("durum") == "tamamlandi",
                "gerekce": h.get("gerekce", ""),
            })
        self.veri["hedefler"] = temiz

    def guncelle_degerler(self, deger_profili: Dict[str, float],
                          mizac: Dict[str, float]) -> None:
        """Değer ve mizac profilini kaydeder."""
        self.veri["deger_profili"] = dict(deger_profili or {})
        self.veri["mizac"] = dict(mizac or {})

    def guncelle_biyografi(self, biyografi: Dict[str, Any]) -> None:
        """Öz-biyografi özetini kaydeder."""
        self.veri["biyografi"] = dict(biyografi or {})

    def ekle_ders(self, anahtar: str, deger: str, onem: float = 1.0) -> None:
        """Bir ders ekler (anahtar → deger, önem puanı ile)."""
        dersler = self.veri.setdefault("dersler", [])
        # Aynı anahtar varsa güncelle, yoksa ekle
        for d in dersler:
            if d.get("anahtar") == anahtar:
                d["deger"] = deger
                d["onem"] = max(float(d.get("onem", 0.0)), float(onem))
                d["guncelleme_zaman"] = time.time()
                return
        dersler.append({
            "anahtar": anahtar,
            "deger": deger,
            "onem": float(onem),
            "zaman": time.time(),
        })
        # En fazla 100 ders tut
        if len(dersler) > 100:
            dersler.sort(key=lambda d: float(d.get("onem", 0.0)), reverse=True)
            self.veri["dersler"] = dersler[:100]

    def kaydet_olum(self, sebep: str, tik: int, yas: int,
                    cocuk_sayisi: int) -> None:
        """Ölüm bilgisini kaydeder (tek seferlik, ilk kayıt korunur)."""
        if self.veri.get("olum") is not None:
            return  # İlk kayıt korunur, üzerine yazılmaz
        self.veri["olum"] = {
            "sebep": sebep,
            "tik": int(tik),
            "yas": int(yas),
            "cocuk_sayisi": int(cocuk_sayisi),
            "zaman": time.time(),
        }

    # ---------------------------------------------------------------- sorgular
    def durum(self) -> Dict[str, Any]:
        """Güncel miras durumu raporu."""
        return {
            "surum": self.veri.get("surum"),
            "hedef_sayisi": len(self.veri.get("hedefler", [])),
            "tamamlanan_hedef": sum(
                1 for h in self.veri.get("hedefler", [])
                if h.get("tamamlandi")
            ),
            "ders_sayisi": len(self.veri.get("dersler", [])),
            "olum_kaydi": self.veri.get("olum") is not None,
            "deger_profili": self.veri.get("deger_profili", {}),
            "mizac": self.veri.get("mizac", {}),
        }

    def miras_oku(self) -> Dict[str, Any]:
        """Yeni organizma için miras verisini döndürür."""
        return dict(self.veri)

    def miras_degeri(self) -> float:
        """
        Bırakılacak mirasın değerini 0..1 aralığında hesaplar.

        Değerli bir miras (tamamlanan hedefler, öğrenilen dersler, değer profili)
        varsa organizmanın yaşamak için bir nedeni vardır: bu mirası geçirebilmek
        için devam etmelidir.

        Döner: 0.0 (değerli miras yok) .. 1.0 (çok değerli miras var)
        """
        hedefler = self.veri.get("hedefler", [])
        tamamlanan = sum(1 for h in hedefler if h.get("tamamlandi"))
        toplam = len(hedefler)
        ders_sayisi = len(self.veri.get("dersler", []))
        deger_profili = self.veri.get("deger_profili", {})

        # Tamamlanan hedef oranı (0..1)
        hedef_oran = (tamamlanan / toplam) if toplam > 0 else 0.0
        # Ders yoğunluğu (0..1, 50 ders = tam puan)
        ders_yoğunluk = min(1.0, ders_sayisi / 50.0)
        # Değer profili yoğunluğu (tüm değerler 0.5 üzeri = iyi)
        deger_yoğunluk = 0.0
        if deger_profili:
            degerler = [float(v) for v in deger_profili.values() if isinstance(v, (int, float))]
            if degerler:
                deger_yoğunluk = sum(degerler) / len(degerler)

        # Ağırlıklı toplam
        deger = (
            0.5 * hedef_oran
            + 0.3 * ders_yoğunluk
            + 0.2 * deger_yoğunluk,
        )
        return max(0.0, min(1.0, deger[0]))


def olum_risk_sinyali(drives, yasam) -> float:
    """
    Ölüm riski sinyali üretir (0..1).

    Kaynaklar:
      * enerji / energy_cap oranı (düşük = yüksek risk)
      * açlık (yüksek = yüksek risk)
      * acı (yüksek = yüksek risk)
      * yaş / maks_yas oranı (yüksek = yüksek risk)

    Döner: 0.0 (güvenli) .. 1.0 (kritik risk)
    """
    e_cap = max(1.0, float(getattr(drives, "energy_cap", 150)))
    energy = max(0.0, min(1.0, float(getattr(drives, "energy", 50)) / e_cap))
    hunger = max(0.0, min(1.0, float(getattr(drives, "hunger", 10)) / 100.0))
    _pain = getattr(drives, "pain", 0.0)
    try:
        pain = float(_pain() if callable(_pain) else _pain)
    except (TypeError, ValueError):
        pain = 0.0
    pain = max(0.0, min(1.0, pain))

    # Yaş oranı
    yas_orani = 0.0
    if yasam is not None:
        try:
            yas = float(yasam.yas(0))  # şu anki tik bilinmiyor, 0 bazlı
            maks = float(yasam.maks_yas_tik)
            if maks > 0:
                yas_orani = max(0.0, min(1.0, yas / maks))
        except Exception:
            yas_orani = 0.0

    # Ağırlıklı toplam: enerji %40, açlık %30, acı %20, yaş %10
    risk = (
        0.40 * (1.0 - energy)
        + 0.30 * hunger
        + 0.20 * pain
        + 0.10 * yas_orani
    )
    return max(0.0, min(1.0, risk))
