"""uzuv-usb — organizmanın USB cihazlarını öğrenme organı.

CORE, bu bilgisayara takılan USB cihazlarını kernel seviyesinde
(/sys/bus/usb/devices) algılar ve bu kayit dosyasina yazar.
Bu sayede organizma cihaz laidini hatirlayabilir, tekrar takilan
cihazlari taniyabilir ve uzerinden ogrenebilir.

Klasik "uzuv" (Assembly) organi gibi, burada da orgamsal bir
ogrenme döngüsü var: algila -> kaydet -> karsilastir -> ogren.
"""

import os
import json
import time
from pathlib import Path

KAYIT_DIZINI = Path(__file__).resolve().parent
KAYIT_DOSYASI = KAYIT_DIZINI / "usb_cihazlar.jsonl"
ONBELLI_DOSYASI = KAYIT_DIZINI / "onbelli_cihazlar.json"

# USB sinif kodlari (biraz daha anlamli isimler icin)
USB_SINIFLAR = {
    "00": "cihaza_ozel",
    "02": "comunikasyon",
    "03": "kisial_bilgisayar (HID)",
    "06": "görüntü",
    "07": "yazıcı",
    "08": "depolama (masa depolama)",
    "09": "USB hub",
    "0a": "akış cihazı",
    "0b": "akıllı kart",
    "0d": "içerik güvenliği",
    "0e": "video",
    "0f": "işsel kişisel sağlık",
    "dc": "araç",
    "e0": "kablosuz",
    "ef": "divers",
    "fe": "uygulama özel",
    "ff": "satıcı özel",
}


def _sinif_ismi(kod: str) -> str:
    return USB_SINIFLAR.get(kod.lower(), "bilinmeyen(%s)" % kod)


def usb_cihaz_kaydet(cihazlar: list[dict]):
    """Algılanan USB cihazlarını kayit dosyasına yazar."""
    KAYIT_DIZINI.mkdir(parents=True, exist_ok=True)
    zaman = time.strftime("%Y-%m-%d %H:%M:%S")
    satirlar = []
    for c in cihazlar:
        kayit = {
            "zaman": zaman,
            "adres": c.get("adres", "?"),
            "vendor": c.get("vendor", "?"),
            "product": c.get("product", "?"),
            "manufacturer": c.get("manufacturer", ""),
            "interfaces": c.get("interfaces", ""),
            "sinif": c.get("sinif", "bilinmeyen"),
        }
        satirlar.append(json.dumps(kayit, ensure_ascii=False))
    with open(KAYIT_DOSYASI, "a", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")


def usb_cihazlari_oku(son_n: int = 50) -> list[dict]:
    """Son N USB cihaz kaydını okur."""
    if not KAYIT_DOSYASI.exists():
        return []
    sonuc = []
    with open(KAYIT_DOSYASI, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                sonuc.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return sonuc[-son_n:]


def onbelli_cihaz_ekle(vendor: str, product: str, isim: str, not_: str = ""):
    """Organizmanın önceden bildiği bir USB cihazını kaydeder."""
    veriler = {}
    if ONBELLI_DOSYASI.exists():
        try:
            with open(ONBELLI_DOSYASI, encoding="utf-8") as f:
                veriler = json.load(f)
        except json.JSONDecodeError:
            veriler = {}
    anahtar = "%s:%s" % (vendor, product)
    veriler[anahtar] = {
        "isim": isim,
        "not": not_,
        "eklenme": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(ONBELLI_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(veriler, f, ensure_ascii=False, indent=2)


def onbelli_cihaz_bul(vendor: str, product: str) -> dict | None:
    """Bilinmeyen bir cihaz daha önce kaydedilmiş mi?"""
    if not ONBELLI_DOSYASI.exists():
        return None
    try:
        with open(ONBELLI_DOSYASI, encoding="utf-8") as f:
            veriler = json.load(f)
    except json.JSONDecodeError:
        return None
    anahtar = "%s:%s" % (vendor, product)
    return veriler.get(anahtar)


def cihaz_karsilastir(cihaz: dict) -> dict:
    """Yeni bir cihazın daha önce görülüp görülmediğini kontrol eder."""
    onceki = usb_cihazlari_oku(son_n=200)
    benzeticiler = []
    for o in onceki:
        if (o.get("vendor") == cihaz.get("vendor")
                and o.get("product") == cihaz.get("product")):
            benzeticiler.append(o)
    onbelli = onbelli_cihaz_bul(
        cihaz.get("vendor", "?"), cihaz.get("product", "?"))
    return {
        "yeni_mi": len(benzeticiler) == 0 and onbelli is None,
        "onceki_gorulme": len(benzeticiler),
        "onbelli": onbelli,
    }