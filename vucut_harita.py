"""vucut_harita.py — Bilgisayarı organizmanın kendi vücudu gibi haritalar.

Sistem kaynaklarını (CPU, RAM, disk, ağ, USB, süreç, servis, paket)
organizmanın "vücut parçaları" olarak tanımlar. Her parça:
  * isim: vücut parçası adı (ör. "beyin", "kalp", "benek")
  * tur: parça türü (islemci, bellek, depolama, ag, usb, surec, servis, paket)
  * durum: 0..1 sağlık/etkinlik oranı
  * komutlar: bu parçayı kontrol etmek için kullanılabilecek komutlar
  * ogrenildi_mi: organizma bu parçayı öğrenmiş mi

Organizma bu harita üzerinden "kendini" keşfeder ve kontrol eder.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class VucutHaritasi:
    """Bilgisayarı organizmanın vücudu olarak haritalar.

    Her sistem kaynağı bir "vücut parçası"dır. Organizma bu parçaları
    öğrenir, sağlıklarını takip eder ve komutlarla kontrol eder.
    """

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.parcalar: Dict[str, Dict[str, Any]] = {}
        self._komut_katalog: Optional[Dict[str, Any]] = None
        self._harita_olustur()

    # ---------------------------------------------------------------- harita oluşturma
    def _harita_olustur(self) -> None:
        """Tüm sistem kaynaklarını vücut parçası olarak kaydeder."""
        # 1. İşlemci (beyin)
        self.parcalar["beyin"] = {
            "isim": "Beyin (İşlemci)",
            "tur": "islemci",
            "durum": 1.0,
            "komutlar": ["lscpu", "uname", "nproc", "ps", "pgrep", "pstree"],
            "ogrenildi_mi": False,
            "not": "Organizmanın karar ve işlem merkezi",
        }

        # 2. Bellek (kalp)
        self.parcalar["kalp"] = {
            "isim": "Kalp (Bellek)",
            "tur": "bellek",
            "durum": 1.0,
            "komutlar": ["free", "vmstat", "cat /proc/meminfo"],
            "ogrenildi_mi": False,
            "not": "Organizmanın can akışı ve enerji deposu",
        }

        # 3. Disk depolama (benek / cilt)
        self.parcalar["benek"] = {
            "isim": "Benek (Disk Depolama)",
            "tur": "depolama",
            "durum": 1.0,
            "komutlar": ["df", "du", "lsblk", "stat", "mount"],
            "ogrenildi_mi": False,
            "not": "Organizmanın hafıza ve depolama organı",
        }

        # 4. Ağ (solunum / dolaşım)
        self.parcalar["solunum"] = {
            "isim": "Solunum (Ağ)",
            "tur": "ag",
            "durum": 1.0,
            "komutlar": ["ip", "ss", "netstat", "ifconfig", "arp", "ping",
                         "dig", "nslookup", "host", "whois", "traceroute",
                         "nmap", "curl", "wget"],
            "ogrenildi_mi": False,
            "not": "Organizmanın dış dünya ile iletişim kanalı",
        }

        # 5. USB / donanım (dokunma / his)
        self.parcalar["dokunma"] = {
            "isim": "Dokunma (USB / Donanım)",
            "tur": "usb",
            "durum": 1.0,
            "komutlar": ["lsusb", "lspci", "lshw", "dmidecode", "sensors"],
            "ogrenildi_mi": False,
            "not": "Organizmanın fiziksel algı organı",
        }

        # 6. Süreçler (sinir sistemi)
        self.parcalar["sinir"] = {
            "isim": "Sinir Sistemi (Süreçler)",
            "tur": "surec",
            "durum": 1.0,
            "komutlar": ["ps", "pgrep", "pstree", "top", "htop", "kill",
                         "systemctl", "service"],
            "ogrenildi_mi": False,
            "not": "Organizmanın sinir ve refleks sistemi",
        }

        # 7. Servisler (hormon / endokrin)
        self.parcalar["hormon"] = {
            "isim": "Hormon Sistemi (Servisler)",
            "tur": "servis",
            "durum": 1.0,
            "komutlar": ["systemctl", "service", "systemd"],
            "ogrenildi_mi": False,
            "not": "Organizmanın endokrin ve düzenleme sistemi",
        }

        # 8. Paketler (beslenme / bağırsak)
        self.parcalar["beslenme"] = {
            "isim": "Beslenme (Paket Yönetimi)",
            "tur": "paket",
            "durum": 1.0,
            "komutlar": ["dpkg", "apt-cache", "apt", "dpkg-query"],
            "ogrenildi_mi": False,
            "not": "Organizmanın beslenme ve büyüme organı",
        }

    # ---------------------------------------------------------------- komut kataloğu entegrasyonu
    def komut_katalogunu_yukle(self) -> None:
        """komut_tara.py tarafından üretilen komut_katalog.json'u yükler."""
        katalog_yolu = self.root / "zeka" / "komut_katalog.json"
        if katalog_yolu.exists():
            try:
                self._komut_katalog = json.loads(
                    katalog_yolu.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._komut_katalog = None

    def komut_ekle_parçaya(self, parca_adi: str, komut: str,
                           aciklama: Optional[str] = None) -> None:
        """Bir komutu belirli bir vücut parçasına ekler."""
        if parca_adi not in self.parcalar:
            self.parcalar[parca_adi] = {
                "isim": parca_adi,
                "tur": "bilinmiyor",
                "durum": 0.5,
                "komutlar": [],
                "ogrenildi_mi": False,
                "not": "",
            }
        parca = self.parcalar[parca_adi]
        komutlar = parca.setdefault("komutlar", [])
        if komut not in komutlar:
            komutlar.append(komut)
        if aciklama:
            parca["aciklama"] = aciklama

    def komutlari_parçaya_dağıt(self) -> int:
        """Katalogdaki tüm komutları uygun vücut parçalarına dağıtır.

        Komut adına göre parçaya atama:
          * cpu, lscpu, nproc, uname → beyin
          * free, vmstat, meminfo → kalp
          * df, du, lsblk, stat, mount → benek
          * ip, ss, netstat, ping, dig, nslookup, curl, nmap → solunum
          * lsusb, lspci, lshw, sensors → dokunma
          * ps, pgrep, pstree, kill, systemctl → sinir
          * dpkg, apt-cache, apt → beslenme
        """
        if self._komut_katalog is None:
            self.komut_katalogunu_yukle()
        if not self._komut_katalog:
            return 0

        komutlar = self._komut_katalog.get("commands", {})
        dağıtılan = 0

        for komut_adı, bilgi in komutlar.items():
            parca = self._parça_bul(komut_adı)
            if parca:
                self.komut_ekle_parçaya(parca, komut_adı,
                                      bilgi.get("description"))
                dağıtılan += 1

        return dağıtılan

    def komutlari_dogrula(self, katalog_yolu: Optional[Path] = None) -> Dict[str, Any]:
        """Vücut parçalarındaki komutları katalog DB ile doğrular.

        Her parchadaki her komut için katalog DB'de `tur='komut'` ve `x=1`
        (yürütülebilir) olarak kayıtlı mı kontrol eder. Doğrulanamayan
        komutlar parça kayıtından çıkarılır.

        `katalog_yolu` verilmemişse `world/katalog/katalog.db` kullanılır.

        Döner: {"toplam_komut": int, "dogrulanan": int, "dogulanamayan": int,
                "parca_sonuclari": {parca_adi: {"toplam": int, "dogru": int, "yanlis": int}}}
        """
        from katalog import Katalog

        if katalog_yolu is None:
            katalog_yolu = self.root / "world" / "katalog" / "katalog.db"

        if not katalog_yolu.exists():
            return {"toplam_komut": 0, "dogrulanan": 0, "dogulanamayan": 0,
                    "parca_sonuclari": {}}

        kat = Katalog(katalog_yolu)
        try:
            toplam = 0
            dogrulanan = 0
            dogulanamayan = 0
            parca_sonuclari: Dict[str, Any] = {}

            for parca_adi, parca in self.parcalar.items():
                komutlar = parca.get("komutlar", [])
                parca_toplam = len(komutlar)
                parca_dogru = 0
                parca_yanlis = 0

                gecerli_komutlar: List[str] = []
                for komut in komutlar:
                    toplam += 1
                    dogru = kat.komut_dogrula(komut)
                    if dogru is not None:
                        gecerli_komutlar.append(komut)
                        parca_dogru += 1
                        dogrulanan += 1
                    else:
                        parca_yanlis += 1
                        dogulanamayan += 1

                # Doğrulanamayan komutları çıkar
                parca["komutlar"] = gecerli_komutlar

                # Öğrenme oranını güncelle
                if parca_toplam > 0:
                    yuzde = parca_dogru / parca_toplam
                else:
                    yuzde = 0.0
                parca["ogrenme_yuzdesi"] = round(yuzde, 3)
                parca["ogrenildi_mi"] = yuzde >= 0.5

                parca_sonuclari[parca_adi] = {
                    "toplam": parca_toplam,
                    "dogru": parca_dogru,
                    "yanlis": parca_yanlis,
                    "yuzde": round(yuzde, 3),
                }

            return {
                "toplam_komut": toplam,
                "dogrulanan": dogrulanan,
                "dogulanamayan": dogulanamayan,
                "parca_sonuclari": parca_sonuclari,
            }
        finally:
            kat.kapat()

    def _parça_bul(self, komut_adı: str) -> Optional[str]:
        """Komut adına göre uygun vücut parçasını döndürür."""
        k = komut_adı.lower()

        # İşlemci / beyin
        if k in ("lscpu", "nproc", "uname", "uptime", "hostname"):
            return "beyin"
        if k.startswith(("cpu", "core", "thread")):
            return "beyin"

        # Bellek / kalp
        if k in ("free", "vmstat", "meminfo", "slabtop"):
            return "kalp"
        if k.startswith(("mem", "ram")):
            return "kalp"

        # Disk depolama / benek
        if k in ("df", "du", "lsblk", "stat", "mount", "fdisk", "parted"):
            return "benek"
        if k.startswith(("disk", "block", "fs")):
            return "benek"

        # Ağ / solunum
        if k in ("ip", "ss", "netstat", "ping", "dig", "nslookup", "host",
                 "whois", "traceroute", "curl", "wget", "nmap", "ifconfig",
                 "arp", "arp-scan", "route", "ethtool"):
            return "solunum"
        if k.startswith(("net", "if", "route", "host", "dig", "nslookup")):
            return "solunum"

        # USB / donanım / dokunma
        if k in ("lsusb", "lspci", "lshw", "dmidecode", "sensors", "lsblk"):
            return "dokunma"
        if k.startswith(("usb", "pci", "hw", "sensor", "dmi")):
            return "dokunma"

        # Süreç / sinir
        if k in ("ps", "pgrep", "pstree", "top", "htop", "kill", "killall",
                 "systemctl", "service", "systemd", "xargs", "nice", "renice"):
            return "sinir"
        if k.startswith(("proc", "kill", "sys")):
            return "sinir"

        # Paket / beslenme
        if k in ("dpkg", "apt-cache", "apt", "dpkg-query", "apt-get",
                 "aptitude", "synaptic"):
            return "beslenme"
        if k.startswith(("dpkg", "apt")):
            return "beslenme"

        # Dosya sistemi / benek (diğerleri)
        if k in ("ls", "find", "grep", "cat", "head", "tail", "wc", "stat",
                 "file", "which", "readlink", "realpath", "tree", "findmnt"):
            return "benek"

        return None

    # ---------------------------------------------------------------- öğrenme durumu
    def parça_öğrenildi(self, parca_adi: str, komut_adi: Optional[str] = None) -> None:
        """Bir parçaya ait bir komutu öğrenildi olarak işaretler.

        Komut_adi verilmemişse (geriye dönük uyumluluk için), parça
        doğrudan öğrenildi olarak işaretlenir.
        Komut_adi verilmişse, parça %50'den fazla komutu öğrenildiğinde
        ogrenildi_mi bayragı True yapilir.
        """
        if parca_adi not in self.parcalar:
            return
        parca = self.parcalar[parca_adi]
        komutlar = parca.get("komutlar", [])
        if not komutlar:
            return

        # Geriye dönük uyumluluk: komut_adi yoksa parça direkt öğrenildi
        if komut_adi is None:
            onceki = parca.get("ogrenildi_mi", False)
            parca["ogrenildi_mi"] = True
            parca["ogrenme_yuzdesi"] = 1.0
            parca["ogrenme_zamani"] = time.time()
            parca.setdefault("ogrenilen_komutlar", set()).update(komutlar)
            return

        # Ogrenilen komut takibi
        ogrenilen_set = parca.setdefault("ogrenilen_komutlar", set())
        if komut_adi not in ogrenilen_set:
            ogrenilen_set.add(komut_adi)

        # Yuzde hesapla: ogrenilen / toplam komut
        ogrenilen_sayi = len(ogrenilen_set)
        toplam_sayi = len(komutlar)
        yuzde = ogrenilen_sayi / toplam_sayi if toplam_sayi > 0 else 0.0

        # %50 uzerindeyse parca tamamlandi sayilir
        onceki = parca.get("ogrenildi_mi", False)
        parca["ogrenildi_mi"] = yuzde >= 0.5
        parca["ogrenme_yuzdesi"] = round(yuzde, 3)
        parca["ogrenme_zamani"] = time.time()

        if onceki != parca["ogrenildi_mi"]:
            pass  # Journal logging could be added here if jour is available

    def parça_sağlığını_güncelle(self, parca_adi: str, durum: float) -> None:
        """Parça sağlığını 0..1 aralığında günceller."""
        if parca_adi in self.parcalar:
            self.parcalar[parca_adi]["durum"] = max(0.0, min(1.0, durum))

    def öğrenilme_oranı(self) -> float:
        """Tüm parçaların öğrenilme oranını döndürür (0..1).

        Parca bazli ogrenme_yuzdesi ortalamasi alinir.
        """
        if not self.parcalar:
            return 0.0
        toplam = sum(p.get("ogrenme_yuzdesi", 0.0) for p in self.parcalar.values())
        return toplam / len(self.parcalar)

    def komut_öğrenilme_oranı(self) -> float:
        """Tüm komutların öğrenilme oranını döndürür (0..1).

        Gercek ogrenilen komut sayisi / toplam komut sayisi.
        """
        toplam = sum(len(p.get("komutlar", [])) for p in self.parcalar.values())
        if toplam == 0:
            return 0.0
        ogrenilen = sum(
            len(p.get("ogrenilen_komutlar", set()))
            for p in self.parcalar.values()
        )
        return ogrenilen / toplam

    def ortalama_saglik(self) -> float:
        """Tüm vücut parçalarının ortalama sağlığını döndürür (0..1)."""
        if not self.parcalar:
            return 0.0
        toplam = sum(p.get("durum", 1.0) for p in self.parcalar.values())
        return toplam / len(self.parcalar)

    # ---------------------------------------------------------------- rapor
    def rapor(self) -> Dict[str, Any]:
        """Vücut haritasının güncel durumunu döndürür."""
        parça_raporu = {}
        for adi, parca in self.parcalar.items():
            parça_raporu[adi] = {
                "isim": parca["isim"],
                "tur": parca["tur"],
                "durum": round(parca["durum"], 3),
                "komut_sayısı": len(parca.get("komutlar", [])),
                "komutlar": parca.get("komutlar", []),
                "ogrenildi_mi": parca.get("ogrenildi_mi", False),
                "not": parca.get("not", ""),
            }
        return {
            "parça_sayısı": len(self.parcalar),
            "öğrenilme_oranı": round(self.öğrenilme_oranı(), 3),
            "komut_öğrenilme_oranı": round(self.komut_öğrenilme_oranı(), 3),
            "parçalar": parça_raporu,
        }

    def kaydet(self, yol: Path | str) -> None:
        """Haritayı JSON olarak kaydeder."""
        yol = Path(yol)
        yol.parent.mkdir(parents=True, exist_ok=True)
        veri = {
            "schema": 1,
            "oluşturma_zamanı": time.time(),
            "parçalar": {k: v for k, v in self.parcalar.items()},
        }
        tmp = yol.with_name(yol.name + ".tmp")
        tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        os.replace(tmp, yol)

    def yükle(self, yol: Path | str) -> bool:
        """Haritayı JSON'dan yükler."""
        yol = Path(yol)
        if not yol.exists():
            return False
        try:
            veri = json.loads(yol.read_text(encoding="utf-8"))
            self.parcalar = veri.get("parçalar", {})
            return True
        except (OSError, ValueError):
            return False
