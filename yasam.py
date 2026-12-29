"""yasam.py — Yaşam döngüsü: doğum → yaşlanma → ölüş → üreme.

Organizma sonsuza dek canlı değil. Enerji bitmesi (metabolizma) ve
yaş sınırı aşılması olmak üzere iki bağımsız "ölüm" sebebi vardır.
Üreme, yüksek enerji ve sağlıklı yaş koşullarında mümkündür.

Tüm zamanlama organizmanın tik sayacı üzerindedir (state["ticks"]).

Yeni (Aşama: Yaşayan Deneyim):
  * bilgelik : 0.0..1.0 arası, deneyimden öğrenilen "aklincilik" puanı.
  * deneyim_kaydi : her eylemin (eylem, basarili, odur, tik) kaydı.
  * hedef_basarisiyari : hedef türüne göre başarı/başarısızlık sayacı.
  * miras_gecmisi : çoğalma sırasında anne'den cocuğa aktarılan bilgi.
"""

from __future__ import annotations

from typing import Any, Optional


class YasamDongusu:
    """Yaşam döngüsü motoru.

    Özellikler
    ----------
    dogum_tik : int
        Organizmanın doğduğu tik sayacı değeri.
    maks_yas_tik : int
        Maksimum yaş sınırı (tik). Şu an aktif ölüm sebebi değildir;
        organizma sadece kendi hatasıyla (enerji bitişi) ölür.
        Geriye dönük uyumluluk için saklanmıştır.
    cocuk_sayisi : int
        Şu ana kadar üretilen çocuk sayısı (maksimum 3).
    olum_bilgisi : dict | None
        Ölüm gerçekleştiyse {"sebep": str, "tik": int, "yas": int}.
    bilgelik : float
        0.0..1.0 arası, deneyimden öğrenilen "aklincilik" puanı.
    deneyim_kaydi : list[dict]
        Her eylemin (tik, eylem, basarili, odur) kaydı.
    hedef_basarisiyari : dict
        {"toplam": int, "basarili": int} — hedef başarı/başarısızlık sayacı.
    miras_gecmisi : list[dict]
        Çoğalma sırasında anne'den cocuğa aktarılan bilgi kaydı.
    """

    def __init__(self, maks_yas_tik: int = 10_000, dogum_tik: int = 0,
                 cocuk_siniri: int = 3) -> None:
        self.dogum_tik = int(dogum_tik)
        self.maks_yas_tik = int(maks_yas_tik)
        self.cocuk_siniri = int(cocuk_siniri)
        self.cocuk_sayisi = 0
        self.olum_bilgisi: Optional[dict[str, Any]] = None

        # Yeni: Yaşam deneyimi ve bilgelik
        self.bilgelik: float = 0.5  # başlangıçta nötr
        self.deneyim_kaydi: list[dict[str, Any]] = []
        self.hedef_basarisiyari: dict[str, int] = {"toplam": 0, "basarili": 0}
        self.miras_gecmisi: list[dict[str, Any]] = []

    # ------------------------------------------------------------------ durum

    def yas(self, simdiki_tik: int) -> int:
        """Organizmanın güncel yaşı (tik cinsinden)."""
        return max(0, int(simdiki_tik) - self.dogum_tik)

    def yaslaniyor_mu(self, simdiki_tik: int) -> bool:
        """Yaş sınırı artık ölüm sebebi değildir; organizma sadece kendi
        hatasıyla (enerji bitişi) ölür. Bu metod geriye dönük uyumluluk için
        tutulur ancak her zaman False döner."""
        return False

    def ureme_mumkun_mu(self, drives: Any, simdiki_tik: int) -> bool:
        """Üreme koşulları:
        * enerji yüksek (>80)
        * açlık düşük (<30)
        * yaş erkenleşmiş değildir (yas > 1000)
        * çocuk sınırına gelinmemiştir
        * bilgelik yeterli (>0.5) — bilginin yeterli olduğu varsayılır
        """
        energy = float(getattr(drives, "energy", 0.0))
        hunger = float(getattr(drives, "hunger", 100.0))
        return (
            energy > 80.0
            and hunger < 30.0
            and self.yas(simdiki_tik) > 1000
            and self.cocuk_sayisi < self.cocuk_siniri
            and self.bilgelik >= 0.5
        )

    def sonuclandi(self, drives: Any, simdiki_tik: int) -> str | None:
        """Ölüm sebebini döndürür; organizma hâlâ yaşıyorsa None.

        Sebepler:
        * "enerji_bitisi" — drives.energy <= 0 (metabolizma ölümlü, kendi hatası)

        Yaş sınırı artık ölüm sebebi değildir; organizma sadece kendi
        hatasıyla ölür.
        """
        if not getattr(drives, "alive", True):
            return "enerji_bitisi"
        return None

    def kaydet_olum(self, sebep: str, simdiki_tik: int) -> None:
        """Ölüm kaydını oluşturur (tek seferlik)."""
        if self.olum_bilgisi is None:
            self.olum_bilgisi = {
                "sebep": sebep,
                "tik": int(simdiki_tik),
                "yas": self.yas(int(simdiki_tik)),
                "cocuk_sayisi": self.cocuk_sayisi,
            }

    def arttir_cocuk(self, anne_oz_hedef: Any = None,
                     anne_deger_profili: Optional[dict] = None) -> int:
        """Üreme gerçekleştiğinde çağrılır; yeni cocuk_sayısını döner.

        Anne'den miras bilgilerini hazırlar ve miras_gecmisine ekler.
        """
        self.cocuk_sayisi += 1
        cocuk_no = self.cocuk_sayisi
        self.miras_hazirla(anne_oz_hedef, anne_deger_profili)
        return cocuk_no

    # ------------------------------------------------------------------ deneyim ve bilgelik

    def deneyim_kaydet(self, eylem: str, basarili: bool, odur: float,
                       tik: int) -> None:
        """Her eylem sonrası deneyimi kaydeder ve bilgeligi günceller.

        Parametreler
        ----------
        eylem : str
            Gerçekleştirilen eylem adı.
        basarili : bool
            Eylem başarılı mı?
        odur : float
            Elde edilen ödül değeri.
        tik : int
            Ana döngü tik sayacı.
        """
        self.deneyim_kaydi.append({
            "tik": int(tik),
            "eylem": eylem,
            "basarili": bool(basarili),
            "odur": float(odur),
        })

        # Bilgelik güncelleme: son 100 deneyimin ortalama başarı oranı
        son_100 = self.deneyim_kaydi[-100:]
        if son_100:
            basari_orani = sum(1.0 for d in son_100 if d["basarili"]) / len(son_100)
            # EMA yumuşatma: eski bilgelik %90, yeni deneyim %10
            self.bilgelik = 0.9 * self.bilgelik + 0.1 * basari_orani
            self.bilgelik = max(0.0, min(1.0, self.bilgelik))

    def hedef_basarisiyari_kaydet(self, hedef_id: str, basarili: bool) -> None:
        """Hedef başarı/başarısızlığını kaydeder."""
        self.hedef_basarisiyari["toplam"] += 1
        if basarili:
            self.hedef_basarisiyari["basarili"] += 1

    def hedef_secim_agirligi(self, hedef_tipi: str, simdiki_tik: int = 0) -> float:
        """Bilgelik ve geçmiş başarıya göre hedef seçiminde ağırlık döndürür.

        Yaşlı ve bilgelikli organizma daha dikkatli seçer; geçmişte
        başarılı olduğu hedef türlerine daha çok güvenir.
        """
        baz_agirlik = 1.0

        # Yaş etkisi: yaşlı organizma daha dikkatli (max +30%)
        yas_etkisi = min(1.0, self.yas(simdiki_tik) / 1000.0)

        # Bilgelik etkisi: daha bilgeli organizma daha iyi karar verir (+50%)
        bilgelik_etkisi = self.bilgelik

        # Geçmiş başarı oranı: başarılı olduğu türlere daha çok güven (+20%)
        if self.hedef_basarisiyari["toplam"] > 0:
            gecmis_basari = self.hedef_basarisiyari["basarili"] / self.hedef_basarisiyari["toplam"]
        else:
            gecmis_basari = 0.5

        return baz_agirlik * (1.0 + yas_etkisi * 0.3 + bilgelik_etkisi * 0.5 + gecmis_basari * 0.2)

    def yaslanma_etkisi(self, simdiki_tik: int = 0) -> dict[str, Any]:
        """Yaşlanmanın organizma üzerindeki etkilerini döndürür."""
        yas = self.yas(simdiki_tik)
        return {
            "yas": yas,
            "bilgelik": round(self.bilgelik, 3),
            "deneyim_sayisi": len(self.deneyim_kaydi),
            "hedef_basari_orani": round(
                self.hedef_basarisiyari["basarili"] / max(1, self.hedef_basarisiyari["toplam"]),
                3,
            ),
            "ureme_onerisi": yas > 500 and self.bilgelik > 0.7,
        }

    def rapor(self, simdiki_tik: int = 0) -> dict[str, Any]:
        return {
            "yas": self.yas(simdiki_tik),
            "dogum_tik": self.dogum_tik,
            "maks_yas_tik": self.maks_yas_tik,
            "cocuk_sayisi": self.cocuk_sayisi,
            "cocuk_siniri": self.cocuk_siniri,
            "olum_bilgisi": self.olum_bilgisi,
            # Yeni: Yaşam deneyimi ve bilgelik
            "bilgelik": round(self.bilgelik, 3),
            "deneyim_sayisi": len(self.deneyim_kaydi),
            "hedef_basarisiyari": dict(self.hedef_basarisiyari),
        }

    # ------------------------------------------------------------------ miras ve çoğalma

    def miras_hazirla(self, anne_oz_hedef: Any = None,
                      anne_deger_profili: Optional[dict] = None) -> dict[str, Any]:
        """Çocuk üretiminde anne'den aktarılacak miras bilgilerini hazırlar.

        Parametreler
        ----------
        anne_oz_hedef : Any
            Anne'nin oz_hedef nesnesi (kalıcı hedefler için).
        anne_deger_profili : dict | None
            Anne'nin değer profili.

        Döner
        -----
        dict : miras bilgisi sözlüğü.
        """
        miras = {
            "anne_dogum_tik": self.dogum_tik,
            "anne_bilgelik": self.bilgelik,
            "anne_basarili_hedefler": dict(self.hedef_basarisiyari),
            "anne_deger_profili": dict(anne_deger_profili) if anne_deger_profili else {},
            "dogum_tik": self.tik if hasattr(self, 'tik') else 0,
        }

        # Anne'nin başarılı hedeflerinden başlangıç hedefleri üret
        if anne_oz_hedef is not None:
            baslangic_hedefler = []
            kalici = getattr(anne_oz_hedef, "kalici", None)
            if kalici is not None:
                hedefler = getattr(kalici, "hedefler", {})
                for hid, hedef in hedefler.items():
                    if hedef.get("durum") == "tamamlandi":
                        baslangic_hedefler.append({
                            "baslik": f"MIRAS: {hedef.get('baslik', '')}",
                            "gerekce": (
                                f"Annemin başarılı hedefinden miras: "
                                f"{hedef.get('gerekce', '')[:60]}"
                            ),
                            "seviye": hedef.get("seviye", "ORTA"),
                            "metnik": hedef.get("metnik"),
                            "hedef_deger": hedef.get("hedef_deger"),
                        })
            miras["baslangic_hedefleri"] = baslangic_hedefler

        self.miras_gecmisi.append(dict(miras))
        return miras