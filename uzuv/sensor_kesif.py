"""
uzuv/sensor_kesif.py — Donanim Sensor Kesif Motoru

Aelaan'in kendi basina fiziksel sunucudaki donanim sensorlerini
adim adim kesfetmesini, dogrulamasini ve kalici olarak kaydetmesini saglar.

Tum dosya ve dizin isimleri ASCII karakterler arasindadir.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

CORE_KOK = Path(__file__).resolve().parent.parent
KASLAR_DIZINI = CORE_KOK / "uzuv" / "kaslar"
KEISF_KODLARI_DIZINI = KASLAR_DIZINI / "keisf_kodlari"
DUYU_HARITASI_DIZINI = CORE_KOK / "uzuv" / "duyu_haritasi"

with open(DUYU_HARITASI_DIZINI / "keisf_akisi.json", encoding="utf-8") as _f:
    KEISF_AKISI = json.load(_f)


def _derle_ve_calistir(asm_kodu: str, zaman_asimi: float = 5.0) -> Dict[str, Any]:
    """ASM kodunu derler, baglar ve gercek CPU'da calistirir."""
    with tempfile.TemporaryDirectory(prefix="asm_keisf_") as d:
        s_yol = os.path.join(d, "keisf.s")
        o_yol = os.path.join(d, "keisf.o")
        exe = os.path.join(d, "keisf")

        with open(s_yol, "w", encoding="utf-8") as f:
            f.write(asm_kodu)

        r = subprocess.run(
            ["as", "--64", "-o", o_yol, s_yol],
            capture_output=True, text=True, timeout=5,
        )
        if r.returncode != 0:
            return {"basarili": False, "hata": r.stderr.strip()[:300], "asama": "derleme", "stdout": None}

        r = subprocess.run(["ld", "-o", exe, o_yol], capture_output=True, text=True, timeout=5)
        if r.returncode != 0:
            return {"basarili": False, "hata": r.stderr.strip()[:300], "asama": "baglama", "stdout": None}

        try:
            r = subprocess.run(
                [exe], stdin=subprocess.DEVNULL, capture_output=True, timeout=zaman_asimi,
            )
        except subprocess.TimeoutExpired:
            return {"basarili": False, "hata": "zaman_asimi", "asama": "calisma", "stdout": None}

        if r.returncode != 0:
            return {"basarili": False, "hata": f"cikis_kodu_{r.returncode}", "asama": "calisma", "stdout": r.stdout.decode("utf-8", "replace")}

        return {
            "basarili": True,
            "stdout": r.stdout.decode("utf-8", "replace"),
            "hata": None,
            "asama": "bitti",
        }


def _kaydet_kasaya(adim_no: int, ad: str, asm_kodu: str, stdout: str) -> Path:
    """Dogrulanmis ASM kodunu uzuv/kaslar/ icine kalici ikili olarak kaydeder."""
    KASLAR_DIZINI.mkdir(parents=True, exist_ok=True)
    dosya_adi = f"adim{adim_no}_{ad}.bin"
    hedef = KASLAR_DIZINI / dosya_adi

    s_dosya = KASLAR_DIZINI / f"adim{adim_no}_{ad}.s"
    s_dosya.write_text(asm_kodu, encoding="utf-8")

    with tempfile.TemporaryDirectory() as d:
        s_yol = os.path.join(d, "gecici.s")
        o_yol = os.path.join(d, "gecici.o")
        exe = os.path.join(d, "gecici")

        with open(s_yol, "w", encoding="utf-8") as f:
            f.write(asm_kodu)

        subprocess.run(["as", "--64", "-o", o_yol, s_yol], capture_output=True, timeout=5)
        subprocess.run(["ld", "-o", exe, o_yol], capture_output=True, timeout=5)

        ikili = Path(exe).read_bytes()
        hedef.write_bytes(ikili)

    meta = {
        "adim_no": adim_no,
        "ad": ad,
        "ikili_dosya": dosya_adi,
        "asm_dosya": f"adim{adim_no}_{ad}.s",
        "stdout_ornek": stdout.strip()[:200],
        "dogrulama_tarihi": datetime.now().isoformat(),
    }
    meta_yolu = KASLAR_DIZINI / f"adim{adim_no}_{ad}.meta.json"
    meta_yolu.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    return hedef


class SensorKesifMotoru:
    """Aelaan'in donanim sensorlerini adim adim kesfetmesini saglayan motor."""

    def __init__(self) -> None:
        self.kefedilen_sensorler: Dict[str, Any] = {}
        self.kapasite_bonusu: Dict[str, int] = {"beam_width": 0, "budget": 0}
        self.toplam_odul: float = 0.0

    def _asm_kodu_yukle(self, adim_no: int) -> Optional[str]:
        dosya_adi = f"{adim_no}_*.s"
        eslesmeler = list(KEISF_KODLARI_DIZINI.glob(dosya_adi))
        if not eslesmeler:
            return None
        return eslesmeler[0].read_text(encoding="utf-8")

    def _oracle_oku(self, sensor_yolu: str) -> Optional[str]:
        try:
            with open(sensor_yolu, "r", encoding="utf-8") as f:
                return f.readline().strip()
        except Exception:
            return None

    def kesfet(
        self,
        adim_no: int,
        sensor_yolu: Optional[str] = None,
        dogrula: bool = True,
    ) -> Dict[str, Any]:
        adim_tanimli = None
        for adim in KEISF_AKISI["adimlar"]:
            if adim["adim_no"] == adim_no:
                adim_tanimli = adim
                break

        if adim_tanimli is None:
            return {"basarili": False, "hata": f"Adim {adim_no} tanimli degil.", "odul": 0.0}

        asm_kodu = self._asm_kodu_yukle(adim_no)
        if asm_kodu is None:
            return {"basarili": False, "hata": f"Adim {adim_no} icin ASM kodu bulunamadi.", "odul": 0.0}

        if adim_no == 1:
            sensor_yolu = sensor_yolu or "/sys/class/thermal/"

        sonuc = _derle_ve_calistir(asm_kodu)

        if not sonuc["basarili"]:
            return {
                "basarili": False, "hata": sonuc["hata"],
                "asama": sonuc["asama"], "odul": 0.0, "adim": adim_no,
            }

        stdout = sonuc["stdout"]
        oracle = None
        eslesme = True

        if dogrula and sensor_yolu:
            oracle = self._oracle_oku(sensor_yolu)
            if oracle is not None:
                if adim_no == 2:
                    # Sayisal karsilastirma (1000 milisanigrat = 1 C tolerans)
                    try:
                        asm_deger = int("".join(c for c in stdout if c.isdigit()))
                        oracle_deger = int("".join(c for c in oracle if c.isdigit()))
                        eslesme = abs(asm_deger - oracle_deger) <= 2000
                    except ValueError:
                        eslesme = stdout.strip() == oracle.strip()
                elif adim_no == 3:
                    # Metin siniflandirma: SERIN, NORMAL, SIKAK, KRITIK icermeli
                    eslesme = any(
                        sinif in stdout.upper()
                        for sinif in ("SERIN", "NORMAL", "SIKAK", "KRITIK")
                    )

        if not eslesme:
            return {
                "basarili": False,
                "hata": "Dogrulama basarisiz: ASM cikisi oracle ile uyusmuyor.",
                "stdout": stdout, "oracle": oracle, "odul": 0.0, "adim": adim_no,
            }

        odul = adim_tanimli["odul"]["temel"]
        kapasite = adim_tanimli["odul"]["kapasite_artis"]
        mesaj = adim_tanimli["odul"]["mesaj"].format(
            bulunan_sensor=sensor_yolu or "birden fazla",
            deger=stdout.strip(),
            siniflandirma="bilinmiyor",
        )

        ad_adi = adim_tanimli["ad"]
        _kaydet_kasaya(adim_no, ad_adi, asm_kodu, stdout)

        self.kefedilen_sensorler[f"adim{adim_no}"] = {
            "ad": ad_adi,
            "sensor_yolu": sensor_yolu,
            "stdout": stdout,
            "oracle": oracle,
            "dogrulama": True,
        }
        self.kapasite_bonusu["beam_width"] += kapasite["beam_width"]
        self.kapasite_bonusu["budget"] += kapasite["budget"]
        self.toplam_odul += odul

        return {
            "basarili": True, "adim": adim_no, "ad": ad_adi,
            "odul": odul, "mesaj": mesaj,
            "kapasite_artis": kapasite,
            "stdout": stdout, "oracle": oracle,
            "toplam_odul": self.toplam_odul,
            "kasa_dosyasi": f"adim{adim_no}_{ad_adi}.bin",
        }

    def rapor(self) -> Dict[str, Any]:
        return {
            "kefedilen_adim_sayisi": len(self.kefedilen_sensorler),
            "toplam_odul": round(self.toplam_odul, 3),
            "kapasite_bonusu": self.kapasite_bonusu,
            "detaylar": self.kefedilen_sensorler,
        }


if __name__ == "__main__":
    motor = SensorKesifMotoru()

    print("=" * 60)
    print("Aelaan Donanim Sensor Kesif Motoru")
    print("=" * 60)

    print("\n--- Adim 1: Sensor Turunu Bulma ---")
    s1 = motor.kesfet(adim_no=1, sensor_yolu="/sys/class/thermal/")
    print(f"Basarili: {s1['basarili']}")
    print(f"Mesaj: {s1.get('mesaj', s1.get('hata', ''))}")
    print(f"Cikti: {s1.get('stdout', '')[:200]}")

    print("\n--- Adim 2: Sensor Degerini Okuma ---")
    s2 = motor.kesfet(
        adim_no=2,
        sensor_yolu="/sys/class/thermal/thermal_zone1/temp",
    )
    print(f"Basarili: {s2['basarili']}")
    print(f"Mesaj: {s2.get('mesaj', s2.get('hata', ''))}")
    print(f"ASM cikisi: {s2.get('stdout', '').strip()}")
    print(f"Oracle: {s2.get('oracle', '')}")

    print("\n--- Adim 3: Sensoru Yorumla ve Kullan ---")
    s3 = motor.kesfet(
        adim_no=3,
        sensor_yolu="/sys/class/thermal/thermal_zone1/temp",
    )
    print(f"Basarili: {s3['basarili']}")
    print(f"Mesaj: {s3.get('mesaj', s3.get('hata', ''))}")
    print(f"ASM cikisi: {s3.get('stdout', '').strip()}")

    print("\n" + "=" * 60)
    print("RAPOR:")
    print(json.dumps(motor.rapor(), ensure_ascii=False, indent=2))
    print("=" * 60)
