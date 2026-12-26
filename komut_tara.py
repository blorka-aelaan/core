"""Salt-okunur Debian komut envanteri.

Çalıştırılabilirleri dosya sistemi ve PATH'ten bulur; açıklamaları whatis,
paket sahiplerini dpkg'nin yerel dosya listelerinden okur. Bulunan komutları
hiçbir zaman çalıştırmaz.
"""

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent
KATALOG_ADI = "komut_katalog.json"
SISTEM_DIZINLERI = ("/usr/local/sbin", "/usr/local/bin", "/usr/sbin",
                    "/usr/bin", "/sbin", "/bin")
WHATIS_GRUP_BOYUTU = 64


def _dizinler(path_value=None):
    path_value = os.environ.get("PATH", "") if path_value is None else path_value
    dirs = list(SISTEM_DIZINLERI) + path_value.split(os.pathsep)
    sonuc = []
    gorulen = set()
    for raw in dirs:
        if not raw:
            continue
        yol = os.path.abspath(Path(raw).expanduser())
        if yol not in gorulen:
            gorulen.add(yol)
            sonuc.append(yol)
    return sonuc


def _komutlari_bul(path_value=None):
    komutlar = {}
    hatalar = []
    for dizin in _dizinler(path_value):
        try:
            with os.scandir(dizin) as entries:
                for entry in entries:
                    try:
                        if not entry.is_file(follow_symlinks=True) \
                                or not os.access(entry.path, os.X_OK):
                            continue
                        kayit = komutlar.setdefault(
                            entry.name, {"paths": set(), "real_paths": set(),
                                         "packages": set(),
                                         "description": None})
                        yol = os.path.abspath(entry.path)
                        kayit["paths"].add(yol)
                        kayit["real_paths"].add(os.path.realpath(yol))
                    except OSError as exc:
                        hatalar.append("%s: %s" % (entry.path, exc))
        except OSError as exc:
            hatalar.append("%s: %s" % (dizin, exc))
    return komutlar, hatalar


def _whatis_aciklamalari(adlar, path_value=None):
    exe = shutil.which("whatis", path=path_value)
    if not exe:
        return {}, ["whatis komutu bulunamadı"]

    aciklamalar = {}
    hatalar = []
    for baslangic in range(0, len(adlar), WHATIS_GRUP_BOYUTU):
        grup = adlar[baslangic:baslangic + WHATIS_GRUP_BOYUTU]
        try:
            result = subprocess.run(
                [exe, "--", *grup], stdin=subprocess.DEVNULL,
                capture_output=True, text=True, errors="replace",
                timeout=8, shell=False,
                env={"PATH": path_value or os.defpath, "LC_ALL": "C"})
        except subprocess.TimeoutExpired:
            hatalar.append("whatis zaman aşımı (grup %d)" % baslangic)
            continue
        except OSError as exc:
            hatalar.append("whatis çalıştırılamadı: %s" % exc)
            break
        if result.returncode not in (0, 1):
            hatalar.append("whatis çıkış kodu %d (grup %d)" %
                           (result.returncode, baslangic))
        for line in result.stdout.splitlines():
            match = re.match(r"^\s*(.*?)\s+\([^)]*\)\s+-\s+(.+?)\s*$",
                             line)
            if not match:
                continue
            desc = match.group(2).strip()
            for name in re.split(r",\s*", match.group(1).strip()):
                if name in grup and desc:
                    aciklamalar.setdefault(name, desc[:500])
    return aciklamalar, hatalar


def _paket_sahiplerini_bul(komutlar, info_dir=Path("/var/lib/dpkg/info")):
    sahipler = {}
    real_path_to_names = {}
    for name, entry in komutlar.items():
        for path in entry["paths"] | entry["real_paths"]:
            real_path_to_names.setdefault(path, set()).add(name)

    try:
        lists = sorted(info_dir.glob("*.list"))
    except OSError as exc:
        return sahipler, ["dpkg dosya listeleri okunamadı: %s" % exc]

    hatalar = []
    for list_file in lists:
        package = list_file.name[:-5]
        try:
            with list_file.open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    path = line.strip()
                    for name in real_path_to_names.get(path, ()):
                        sahipler.setdefault(name, set()).add(package)
        except OSError as exc:
            hatalar.append("%s: %s" % (list_file, exc))
    return sahipler, hatalar


def tarama_yap(root=ROOT, path_value=None):
    """Komut kataloğunu üretip atomik olarak saklar, katalog nesnesini döndürür."""
    root = Path(root)
    komutlar, hatalar = _komutlari_bul(path_value)
    adlar = sorted(komutlar)
    aciklamalar, whatis_hatalari = _whatis_aciklamalari(adlar, path_value)
    sahipler, paket_hatalari = _paket_sahiplerini_bul(komutlar)
    hatalar.extend(whatis_hatalari)
    hatalar.extend(paket_hatalari)

    kayitlar = {}
    for name in adlar:
        entry = komutlar[name]
        kayitlar[name] = {
            "paths": sorted(entry["paths"]),
            "packages": sorted(sahipler.get(name, ())),
            "description": aciklamalar.get(name),
        }
    katalog = {
        "schema": 1,
        "generated_at": time.time(),
        "search_dirs": _dizinler(path_value),
        "command_count": len(kayitlar),
        "commands": kayitlar,
        "errors": hatalar[:200],
    }

    directory = root / "zeka"
    directory.mkdir(parents=True, exist_ok=True)
    output = directory / KATALOG_ADI
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(json.dumps(katalog, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    os.replace(temporary, output)

    # Komut katalogunu SQLite katalog deposuna da yaz (entegrasyon)
    try:
        _komut_katalogunu_katalog_db_yaz(root, katalog)
    except Exception:
        # Katalog DB yazımı başarısız olsa da JSON katalog oluşturulmuş olur
        pass

    return katalog


def _komut_katalogunu_katalog_db_yaz(root: Path, katalog: Dict[str, Any]) -> None:
    """Komut katalog verisini SQLite katalog deposuna yazar.

    Bu sayede komutlar hem JSON (hızlı okuma) hem SQLite (sorgulanabilir)
    olarak saklanır. Katalog DB'de `tur='komut'` ile dosya kayıtlarından
    ayrıştırılır.
    """
    from katalog import Katalog

    katalog_yolu = root / "world" / "katalog" / "katalog.db"
    katalog_yolu.parent.mkdir(parents=True, exist_ok=True)
    kat = Katalog(katalog_yolu)
    try:
        komutlar = katalog.get("commands", {})
        sonuc = kat.komutlari_yaz(komutlar)
    finally:
        kat.kapat()


def katalog_yukle_veya_tara(root=ROOT, path_value=None, max_age=86400):
    root = Path(root)
    output = root / "zeka" / KATALOG_ADI
    try:
        katalog = json.loads(output.read_text(encoding="utf-8"))
    except FileNotFoundError:
        katalog = None
    except (OSError, ValueError):
        katalog = None
    if isinstance(katalog, dict) and katalog.get("schema") == 1:
        try:
            taze = time.time() - float(katalog.get("generated_at", 0)) < max_age
        except (TypeError, ValueError):
            taze = False
        if taze:
            return katalog
    return tarama_yap(root=root, path_value=path_value)


def main():
    katalog = tarama_yap()
    print("Komut kataloğu: %d komut, %d uyarı" %
          (katalog["command_count"], len(katalog["errors"])))
    print(str(ROOT / "zeka" / KATALOG_ADI))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
