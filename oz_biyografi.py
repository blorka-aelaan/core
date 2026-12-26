"""oz_biyografi.py — Öz-biyografi (self-narrative) organı.

Journal'deki geçmiş deneyimleri okur ve organizmanın kendi hakkında
salt-okunur bir öznaratif üretir: "Ben kimim, ne başardım, ne öğrendim,
ne zaman死地ye girdim?" Davranışı değiştirmez; sadece yansıtır.

Her 1000 tikte bir organism.py tarafından çağrılabilir.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any


class OzBiyografi:
    """
    Journal'i tarayarak eylem dağılımı, ödül özeti ve hedef ilerleme
    raporu üretir. `zeka/oz_biyografi.md` dosyasına yazar.
    """

    def __init__(self, journal_yolu: Path, cikis_yolu: Path | None = None) -> None:
        self.journal_yolu = Path(journal_yolu)
        self.cikis_yolu = Path(cikis_yolu) if cikis_yolu else self.journal_yolu.parent / "oz_biyografi.md"

    def rapor_uret(
        self,
        simdiki_tik: int,
        oz_durum: dict[str, Any] | None = None,
    ) -> str:
        """
        Geçmiş journal kayıtlarını okuyup insan-okunabilir bir Markdown raporu döndürür.
        Aynı zamanda `self.cikis_yolu`'na da yazar.
        """
        satirlar: list[str] = ["# Öz-Biyografi", "",
                               f"Tik: {simdiki_tik} · {time.strftime('%Y-%m-%d %H:%M')}",
                               ""]

        eylemler: Counter[str] = Counter()
        oduller: list[float] = []
        basarilar = 0
        hatalar = 0
        yeni_cihaz = 0
        tarama_olayi = 0

        try:
            with open(self.journal_yolu, encoding="utf-8") as f:
                for satir in f:
                    satir = satir.strip()
                    if not satir:
                        continue
                    try:
                        kayit = json.loads(satir)
                    except ValueError:
                        continue

                    kind = kayit.get("kind")
                    if kind in ("act", "learn"):
                        eylemler[str(kayit.get("action", "?"))] += 1

                    if kind == "learn":
                        r = float(kayit.get("R", 0.0))
                        oduller.append(r)
                        if r > 0:
                            basarilar += 1
                        elif r < 0:
                            hatalar += 1

                    if kayit.get("kind") == "usb_yeni_cihaz":
                        yeni_cihaz += 1
                    if kayit.get("kind") in ("ag_tara_override_calisti", "ag_tara_override_sessiz"):
                        tarama_olayi += 1
        except OSError:
            pass

        satirlar.append("## Eylem Dağılımı")
        for eylem, sayi in eylemler.most_common(10):
            satirlar.append(f"- {eylem}: {sayi}")
        satirlar.append("")

        satirlar.append("## Keşif Özeti")
        satirlar.append(f"- Yeni USB cihaz keşfedildi: {yeni_cihaz}")
        satirlar.append(f"- Ağ tarama olayı: {tarama_olayi}")
        satirlar.append("")

        if oduller:
            ort = sum(oduller) / len(oduller)
            satirlar.append("## Ödül Özeti")
            satirlar.append(f"- Toplam öğrenme kaydı: {len(oduller)}")
            satirlar.append(f"- Ortalama ödül: {ort:+.2f}")
            satirlar.append(f"- Başarılı: {basarilar} · Hatalı: {hatalar}")
            satirlar.append("")

        if oz_durum:
            satirlar.append("## Kalıcı Hedefler")
            for h in oz_durum.get("planlar", [])[:8]:
                satirlar.append(
                    f"- {h['baslik']}: %{h['ilerleme']:.0f} · {h['durum']}"
                )
            satirlar.append("")

            kalici = oz_durum.get("kalici", {})
            if kalici:
                satirlar.append("## Hedef Deposu")
                satirlar.append(
                    f"- Tohum: {kalici.get('tohum', 0)} · Kendi: {kalici.get('kendi', 0)} · "
                    f"Aktif: {kalici.get('aktif', 0)}"
                )
                satirlar.append("")

        satirlar.append("")
        satirlar.append("*Bu rapor otomatik üretilmiştir; organizmanın davranışını etkilemez.*")

        metin = "\n".join(satirlar)

        try:
            self.cikis_yolu.parent.mkdir(parents=True, exist_ok=True)
            self.cikis_yolu.write_text(metin, encoding="utf-8")
        except OSError:
            pass

        return metin

    # ---------------------------------------------------------------- değer / mizac ayarları
    def deger_ayarlari(self) -> Dict[str, Any]:
        """
        Journal'den okunan deneyime dayalı olarak, `noral_beyn.NöralUstBeyn`
       'deki `deger_profili` ve `mizac` alanlarında önerilen değişiklikleri döndürür.

        Değerler [-1, +1] aralığında bir "işaret" verir: pozitif = artırılmalı,
        negatif = azaltılmalı, sıfır = değişiklik yok. Çağıran, bu işaretleri
        küçük bir öğrenme oranıyla (ör. 0.01) mevcut değerlere uygular.

        Döner:
            {
              "deger_profili": {"hayatta_kalma": +0.1, "kesif": -0.05, ...},
              "mizac": {"temkin": +0.05, "merak": -0.02, ...},
              "not": "insan okunur açıklama",
            }
        """
        notlar: list[str] = []
        deger_delta: Dict[str, float] = {}
        mizac_delta: Dict[str, float] = {}

        # --- Verileri topla (rapor_uret ile aynı journal tarama) ---
        eylemler: Counter[str] = Counter()
        oduller: list[float] = []
        basarilar = 0
        hatalar = 0
        yeni_cihaz = 0
        tarama_olayi = 0
        tehlike_tik = 0
        toplam_tik = 0

        try:
            with open(self.journal_yolu, encoding="utf-8") as f:
                for satir in f:
                    satir = satir.strip()
                    if not satir:
                        continue
                    try:
                        kayit = json.loads(satir)
                    except ValueError:
                        continue

                    toplam_tik += 1
                    kind = kayit.get("kind")
                    if kind in ("act", "learn"):
                        eylemler[str(kayit.get("action", "?"))] += 1

                    if kind == "learn":
                        r = float(kayit.get("R", 0.0))
                        oduller.append(r)
                        if r > 0:
                            basarilar += 1
                        elif r < 0:
                            hatalar += 1

                    if kayit.get("kind") == "usb_yeni_cihaz":
                        yeni_cihaz += 1
                    if kayit.get("kind") in ("ag_tara_override_calisti", "ag_tara_override_sessiz"):
                        tarama_olayi += 1
                    if kayit.get("kind") == "hata":
                        tehlike_tik += 1
        except OSError:
            return {
                "deger_profili": {},
                "mizac": {},
                "not": "journal okunamadı, ayarlanmadı",
            }

        n = max(1, len(oduller))
        ort_odul = sum(oduller) / n
        basari_oran = basarilar / n if n else 0.0
        hata_oran = hatalar / n if n else 0.0
        keşif_oran = (yeni_cihaz + tarama_olayi) / max(1, toplam_tik)

        # --- Değer profili ayarları ---
        # hayatta_kalma: hata/tehlike oranı yüksekse artar
        if hata_oran > 0.30:
            deger_delta["hayatta_kalma"] = min(0.1, hata_oran * 0.2)
            notlar.append(f"hata oranı yüksek ({hata_oran:.2f}) → hayatta_kalma değeri artırılıyor")
        elif ort_odul > 0.2 and hata_oran < 0.10:
            deger_delta["hayatta_kalma"] = -0.02
            notlar.append("istikrarlı başarılı dönem → hayatta_kalma değeri hafif azaltılıyor")

        # kanit: başarı oranı yüksekse artar
        if basari_oran > 0.70:
            deger_delta["kanit"] = min(0.1, (basari_oran - 0.7) * 0.5)
            notlar.append(f"yüksek başarı oranı ({basari_oran:.2f}) → kanit değeri artırılıyor")
        elif basari_oran < 0.30:
            deger_delta["kanit"] = -min(0.1, (0.3 - basari_oran) * 0.5)
            notlar.append(f"düşük başarı oranı ({basari_oran:.2f}) → kanit değeri azaltılıyor")

        # kesif: yeni keşif varsa artar, yoksa azalır
        if keşif_oran > 0.05:
            deger_delta["kesif"] = min(0.1, keşif_oran * 0.5)
            notlar.append(f"etkin keşif ({keşif_oran:.2f}) → kesif değeri artırılıyor")
        elif keşif_oran < 0.01 and ort_odul > 0:
            deger_delta["kesif"] = -0.03
            notlar.append("keşif yetersiz → kesif değeri hafif azaltılıyor")

        # otonomi: kendi hedef sayısı yüksekse artar
        kendi_hedef = sum(1 for v in eylemler.values() if v > 0)
        if kendi_hedef > 10:
            deger_delta["otonomi"] = min(0.05, 0.01)
            notlar.append("çoğaltılmış eylem yelpazesi → otonomi değeri artırılıyor")

        # --- Mizac ayarları ---
        # temkin: hata/tehlike yüksekse artar
        if hata_oran > 0.25:
            mizac_delta["temkin"] = min(0.05, hata_oran * 0.1)
            notlar.append(f"tehlikeli ortam → temkin mizacı artırılıyor")
        elif ort_odul > 0.3 and hata_oran < 0.05:
            mizac_delta["temkin"] = -0.02
            notlar.append("güvenli ve başarılı ortam → temkin mizacı hafif azaltılıyor")

        # merak: keşif aktifse artar, sıkıntı varsa azalır
        if keşif_oran > 0.05 and ort_odul > 0:
            mizac_delta["merak"] = min(0.05, keşif_oran * 0.3)
            notlar.append(f"keşif odaklı ve başarılı → merak mizacı artırılıyor")
        elif hata_oran > 0.40:
            mizac_delta["merak"] = -min(0.05, hata_oran * 0.1)
            notlar.append(f"çoklu hata → merak mizacı azaltılıyor (güvenlik öncelikli)")

        # sebat: istikrarlı başarılı dönemde artar
        if ort_odul > 0.2 and hata_oran < 0.10:
            mizac_delta["sebat"] = min(0.03, 0.02)
            notlar.append("istikrarlı başarılı dönem → sebat mizacı artırılıyor")

        not_str = "; ".join(notlar) if notlar else "değer/mizac değişikliği önerilmedi"
        return {
            "deger_profili": deger_delta,
            "mizac": mizac_delta,
            "not": not_str,
            "_debug": {
                "ort_odul": round(ort_odul, 3),
                "basari_oran": round(basari_oran, 3),
                "hata_oran": round(hata_oran, 3),
                "keşif_oran": round(keşif_oran, 3),
                "toplam_kayit": toplam_tik,
            },
        }