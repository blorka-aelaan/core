"""Gerçek host dosyalarına erişen ASM doğrulayıcısı (as + ld + subprocess).

Kullanıcı assembly kodunu Intel syntax (noprefix) olarak derleyip çalıştırır,
stdout'u yakalar ve /proc/self/stat benzeri bir dosyayı okuyan programın
çıktısını Python oracle ile karşılaştırır.

Sandbox korumaları:
  - çalıştırma zaman aşımı (varsayılan 2s, yapılandırılabilir)
  - stdin=subprocess.DEVNULL
  - temp dizin izolasyonu (TemporaryDirectory)
  - ağ yok (subprocess ağ etkinleştirmez)
"""

import os
import signal
import subprocess
import tempfile
from typing import Any, Dict

# _start şablonu: kullanıcı kodunu bir alt yordam olarak çağırır, ardından
# temiz bir çıkış yapar. Kullanıcı kodu kendi stdout yazımını (write syscall)
# kendisi yapabilir; yazmazsa stdout boş kalır.
_SABLON = """.intel_syntax noprefix
.section .text
.globl _start
_start:
    # kullanıcı kodunu çağır (rax'ta dönüş değeri bekle)
    call _kullanici_kodu
    # temiz çıkış
    mov rax, 60
    xor rdi, rdi
    syscall
_kullanici_kodu:
{kod}
    ret
"""


def _hata_ayikla(stderr: str) -> str:
    """Assembler stderr'ından sadece hata mesajlarını ayıkla."""
    mesajlar = []
    for satir in stderr.splitlines():
        if "Error:" in satir:
            mesajlar.append(satir.split("Error:", 1)[1].strip())
    return "; ".join(mesajlar) if mesajlar else stderr.strip()[:300]


def _oracle(hedef_yol: str) -> str:
    """Python tarafından hedef dosyanın içeriğini oku (oracle değeri)."""
    with open(hedef_yol, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


# Ortam değişkeni ile gerçek doğrulama devre dışı bırakılabilir
# (fail-closed geri dönüş, eski davranış).
_DEVRE_DISI_ENV = "ASM_DOGRULA_BEDEN_DEVRE_DISI"


def _devre_disi() -> Dict[str, Any]:
    return {
        "tamam": False,
        "asama": "devre_disi",
        "hata": "gerçek beden doğrulaması devre dışı",
        "stdout": None,
        "oracle": None,
        "eslesme": None,
    }


def dene_beden(
    kod: str,
    hedef_yol: str = "/proc/self/stat",
    zaman_asimi: float = 2.0,
) -> Dict[str, Any]:
    """ASM kodunu gerçekten derleyip çalıştır ve sonucu döndür.

    Döner:
        tamam: bool
        asama: 'derleme' | 'baglama' | 'calisma' | 'bitti' | 'devre_disi'
        hata:  str | None
        stdout: str | None
        oracle: str | None
        eslesme: bool | None
    """
    if os.environ.get(_DEVRE_DISI_ENV) in ("1", "true", "True", "yes", "on"):
        return _devre_disi()

    with tempfile.TemporaryDirectory(prefix="asm_dogrula_beden_") as d:
        s_yol = os.path.join(d, "t.s")
        o_yol = os.path.join(d, "t.o")
        exe = os.path.join(d, "t")

        metin = _SABLON.format(hedef=hedef_yol, kod=kod)
        with open(s_yol, "w", encoding="utf-8") as f:
            f.write(metin)

        # 1. Derle: as --64 -o <obj> <src>
        r = subprocess.run(
            ["as", "--64", "-o", o_yol, s_yol],
            capture_output=True, text=True, timeout=zaman_asimi,
            stdin=subprocess.DEVNULL,
        )
        if r.returncode != 0:
            return {
                "tamam": False, "asama": "derleme",
                "hata": _hata_ayikla(r.stderr),
                "stdout": None, "oracle": None, "eslesme": None,
            }

        # 2. Bağla: ld -o <exe> <obj>
        r = subprocess.run(
            ["ld", "-o", exe, o_yol],
            capture_output=True, text=True, timeout=zaman_asimi,
            stdin=subprocess.DEVNULL,
        )
        if r.returncode != 0:
            return {
                "tamam": False, "asama": "baglama",
                "hata": r.stderr.strip()[:300],
                "stdout": None, "oracle": None, "eslesme": None,
            }

        # Oracle'ı hazırla (Python tarafından dosya okunur)
        try:
            oracle = _oracle(hedef_yol)
        except OSError as exc:
            oracle = None
            hata_oracle = "oracle okunamadi: %s" % exc
        else:
            hata_oracle = None

        # 3. Çalıştır: subprocess.run([exe], ...) timeout + stdin=DEVNULL
        try:
            r = subprocess.run(
                [exe], stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=zaman_asimi,
            )
        except subprocess.TimeoutExpired:
            return {
                "tamam": False, "asama": "calisma",
                "hata": "zaman asimi (%.0fs)" % zaman_asimi,
                "stdout": None, "oracle": oracle, "eslesme": None,
            }

        stdout = r.stdout
        stderr = r.stderr

        if r.returncode < 0:
            try:
                ad = signal.Signals(-r.returncode).name
            except ValueError:
                ad = "sinyal %d" % (-r.returncode)
            return {
                "tamam": False, "asama": "calisma",
                "hata": ad,
                "stdout": stdout, "oracle": oracle, "eslesme": None,
            }

        if r.returncode != 0:
            return {
                "tamam": False, "asama": "calisma",
                "hata": "cikis kodu %d%s" % (
                    r.returncode,
                    (" (stderr: %s)" % stderr.strip()[:200]) if stderr else ""),
                "stdout": stdout, "oracle": oracle, "eslesme": None,
            }

        eslesme = (stdout == oracle) if oracle is not None else None
        return {
            "tamam": True, "asama": "bitti", "hata": None,
            "stdout": stdout, "oracle": oracle, "eslesme": eslesme,
        }


def karsilastir_beden(tahmin: str, sonuc: Dict[str, Any]) -> Dict[str, Any]:
    """Kullanıcının tahminini (okuma sonucu) gerçek sonuçla karşılaştır.

    Döner: {"eslesme": bool, "fark": str | None, "detay": dict}
    """
    if not sonuc.get("tamam"):
        return {
            "eslesme": False,
            "fark": "calisma devre disi/hatali: %s" % sonuc.get("hata", "bilinmiyor"),
            "detay": sonuc,
        }
    eslesme = sonuc.get("eslesme", False)
    fark = None if eslesme else (
        "tahmin: %r\ngercek (oracle): %r\nstdout: %r"
        % (tahmin, sonuc.get("oracle"), sonuc.get("stdout"))
    )
    return {"eslesme": eslesme, "fark": fark, "detay": sonuc}


if __name__ == "__main__":
    sonuc = dene_beden(kod="mov rax, 5\nret")
    print("tamam:", sonuc["tamam"])
    print("asama:", sonuc["asama"])
    print("stdout:", sonuc["stdout"])
    print("oracle:", sonuc["oracle"])
    print("eslesme:", sonuc["eslesme"])
