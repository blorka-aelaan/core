"""Gerçek host dosyalarına erişen ASM doğrulayıcısı henüz etkin değildir."""

from typing import Any, Dict


def dene_beden(
    kod: str,
    hedef_yol: str = "/proc/self/stat",
    zaman_asimi: float = 2.0,
) -> Dict[str, Any]:
    """Güvenli, dosya-köküyle sınırlandırılmış sandbox oluşana dek fail-closed."""
    return {
        "tamam": False,
        "asama": "devre_disi",
        "hata": "gerçek beden doğrulaması güvenli sandbox hazır olana dek kapalı",
        "stdout": None,
        "oracle": None,
        "eslesme": None,
    }


def karsilastir_beden(tahmin: str, sonuc: Dict[str, Any]) -> Dict[str, Any]:
    if not sonuc.get("tamam"):
        return {
            "eslesme": False,
            "fark": "çalışma devre dışı: %s" % sonuc.get("hata", "bilinmiyor"),
            "detay": sonuc,
        }
    eslesme = sonuc.get("eslesme", False)
    fark = None if eslesme else (
        "tahmin: %r\ngerçek: %r\nstdout: %r"
        % (tahmin, sonuc.get("oracle"), sonuc.get("stdout"))
    )
    return {"eslesme": eslesme, "fark": fark, "detay": sonuc}


if __name__ == "__main__":
    sonuc = dene_beden(kod="")
    print("tamam:", sonuc["tamam"])
    print("asama:", sonuc["asama"])
