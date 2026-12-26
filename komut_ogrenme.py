"""komut_ogrenme.py — Organizmanın sistemdeki TÜM komutları öğrenme organı.

Komut kataloğundaki (komut_katalog.json) her komutu sırasıyla öğrenir:
  1. Komutun --help çıktısını okur (body.help())
  2. Komutun ne işe yaradığını anlar (description alanı)
  3. Hangi vücut parçasına bağlandığını kaydeder (vucut_harita.py)
  4. Başarılı/başarısız deneyimlerini kaydeder

Öğrenme salt-okunurdır: komutlar çalıştırılmaz, yalnızca --help
ve açıklama okunur. Bu sayede organizma sistemdeki TÜM komutları
"bilir" ama çalıştırmadan önce güvenlik beyni onay vermesi gerekir.

Öğrenme tamamlandığında organizma:
  * Hangi komutu ne işe yarar için bilir
  * Hangi vücut parçasını kontrol eder
  * Hangi komutları güvenli çalıştırabilir
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class KomutOgrenme:
    """Sistemdeki tüm komutları sırasıyla öğrenen organ.

    Öğrenme sırası:
      1. Önce "temel" komutlar (ls, cat, grep, find, ps, df, free, uname)
      2. Sonra "araç" komutlar (which, file, stat, du, stat, readlink)
      3. Sonra "ağ" komutlar (ip, ss, ping, dig, nslookup, curl, nmap)
      4. Sonra "sistem" komutlar (systemctl, service, dpkg, apt-cache)
      5. Sonra "diğer" tüm komutlar

    Her komut için:
      * --help çıktısı okunur
      * Açıklama kaydedilir
      * Vücut parçası bağlantısı kurulur
      * Öğrenme durumu raporlanır
    """

    # Öğrenme önceliği grupları
    ÖNCELİK_GRUPLARI = {
        "temel": ("ls", "cat", "grep", "find", "ps", "df", "free",
                  "uname", "which", "file", "stat", "du", "pwd", "whoami",
                  "date", "wc", "head", "tail", "readlink", "realpath"),
        "arac": ("which", "file", "stat", "du", "readlink", "realpath",
                 "tree", "findmnt", "mount", "lsblk", "xargs"),
        "ag": ("ip", "ss", "netstat", "ping", "dig", "nslookup", "host",
               "whois", "traceroute", "curl", "wget", "nmap", "ifconfig",
               "arp", "arp-scan", "route", "ethtool", "lsof", "netstat",
               "nstat", "lnstat", "resolveip"),
        "sistem": ("systemctl", "service", "systemd", "dpkg", "apt-cache",
                   "apt", "dpkg-query", "lscpu", "lspci", "lsusb", "lshw",
                   "dmidecode", "sensors", "lsblk", "md5sum", "sha256sum",
                   "hexdump", "xxd", "zcat", "nstat", "lnstat",
                   "pstree", "lsof", "resolveip"),
        "diğer": (),  # kalan tüm komutlar
    }

    def __init__(self, root: Path | str,
                 body: Optional[Any] = None,
                 vucut_harita: Optional[Any] = None,
                 guvenlik: Optional[Any] = None,
                 komut_tehlike: Optional[Any] = None) -> None:
        self.root = Path(root)
        self.body = body
        self.vucut_harita = vucut_harita
        self.guvenlik = guvenlik
        self.komut_tehlike = komut_tehlike

        # Komut kataloğu
        self.komut_katalog: Dict[str, Any] = {}

        # Öğrenme durumu
        self.öğrenilen_komutlar: Dict[str, Dict[str, Any]] = {}
        self.öğrenme_sırası: List[str] = []
        self.geçerli_komut_indeksi = 0
        self.öğrenme_tamamlandı_mi = False
        self.başlangıç_zamanı: Optional[float] = None
        self.bitiş_zamanı: Optional[float] = None

        # İstatistikler
        self.toplam_komut = 0
        self.başarılı_öğrenme = 0
        self.başarısız_öğrenme = 0

    # ---------------------------------------------------------------- kataloğu yükle
    def kataloğu_yükle(self) -> bool:
        """komut_katalog.json'u yükler ve öğrenme sırasını oluşturur."""
        katalog_yolu = self.root / "zeka" / "komut_katalog.json"
        if not katalog_yolu.exists():
            return False

        try:
            self.komut_katalog = json.loads(
                katalog_yolu.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False

        komutlar = self.komut_katalog.get("commands", {})
        self.toplam_komut = len(komutlar)

        # Öğrenme sırasını oluştur: önce öncelikli gruplar, sonra diğerleri
        sıralı: List[str] = []
        kullanılan = set()

        for grup_adı, grup_komutlari in self.ÖNCELİK_GRUPLARI.items():
            for komut in grup_komutlari:
                if komut in komutlar and komut not in kullanılan:
                    sıralı.append(komut)
                    kullanılan.add(komut)

        # Kalan komutları ekle (alfabetik)
        for komut in sorted(komutlar.keys()):
            if komut not in kullanılan:
                sıralı.append(komut)

        self.öğrenme_sırası = sıralı
        self.geçerli_komut_indeksi = 0
        self.öğrenme_tamamlandı_mi = False
        self.başlangıç_zamanı = time.time()

        return True

    # ---------------------------------------------------------------- tek komut öğren
    def bir_komutu_öğren(self) -> Optional[Dict[str, Any]]:
        """Sıradaki komutu öğrenir ve sonucu döndürür.

        Döner:
            {"komut": str, "durum": "basarili|basarisiz|zaten_ogrenildi",
             "aciklama": str, "vucut_parcasi": str, "zaman": float}
            veya None (öğrenilecek komut kalmadıysa)
        """
        if self.öğrenme_tamamlandı_mi:
            return None

        if self.geçerli_komut_indeksi >= len(self.öğrenme_sırası):
            self.öğrenme_tamamlandı_mi = True
            self.bitiş_zamanı = time.time()
            return None

        komut_adı = self.öğrenme_sırası[self.geçerli_komut_indeksi]
        self.geçerli_komut_indeksi += 1

        # Zaten öğrenilmişse atla
        if komut_adı in self.öğrenilen_komutlar:
            return self.bir_komutu_öğren()

        # Tüm komutlar öğrenildiyse işaretle
        if self.geçerli_komut_indeksi >= len(self.öğrenme_sırası):
            self.öğrenme_tamamlandı_mi = True

        # Komut kataloğundan bilgiyi al
        komut_bilgisi = self.komut_katalog.get("commands", {}).get(
            komut_adı, {})
        açıklama = komut_bilgisi.get("description", "")
        paketler = komut_bilgisi.get("packages", [])

        # Vücut parçasını bul
        vucut_parçası = "bilinmiyor"
        if self.vucut_harita is not None:
            vucut_parçası = self.vucut_harita._parça_bul(komut_adı) or "bilinmiyor"
            if vucut_parçası != "bilinmiyor":
                self.vucut_harita.komut_ekle_parçaya(
                    vucut_parçası, komut_adı, açıklama)

        # --help çıktısını okuma (body üzerinden)
        help_çıktısı = ""
        başarı = False
        if self.body is not None:
            try:
                help_sonuc = self.body.help(komut_adı)
                if isinstance(help_sonuc, dict):
                    help_çıktısı = help_sonuc.get("obs", "")
                    başarı = "hata" not in help_sonuc.get("obs", "").lower()
                elif isinstance(help_sonuc, str):
                    help_çıktısı = help_sonuc
                    başarı = True
            except Exception:
                help_çıktısı = ""
                başarı = False

        # Güvenlik kontrolü (varsa)
        güvenli_mi = True
        güvenlik_notu = ""
        if self.guvenlik is not None:
            try:
                güvenli_mi, güvenlik_notu = self._güvenlik_kontrol(komut_adı)
            except Exception:
                güvenli_mi = True
                güvenlik_notu = "guvenlik_kontrolu_yapilamadi"

        # Öğrenme kaydı
        kayıt = {
            "komut": komut_adı,
            "durum": "basarili" if başarı else "basarisiz",
            "aciklama": açıklama,
            "help_cikti": help_çıktısı[:500],
            "paketler": paketler,
            "vucut_parcasi": vucut_parçası,
            "guvenli_mi": güvenli_mi,
            "guvenlik_notu": güvenlik_notu,
            "zaman": time.time(),
            "ogrenme_sirasi": self.geçerli_komut_indeksi - 1,
        }

        self.öğrenilen_komutlar[komut_adı] = kayıt

        if başarı:
            self.başarılı_öğrenme += 1
        else:
            self.başarısız_öğrenme += 1

        # Vücut haritasında işaretle (komut bazli)
        if self.vucut_harita is not None and başarı:
            self.vucut_harita.parça_öğrenildi(vucut_parçası, komut_adı)

        # --help ogrenmesini komut_tehlike.help_aciklamalar ile senkronize et
        if başarı and self.komut_tehlike is not None:
            try:
                help_acik = self.komut_tehlike.help_acıkla
                if komut_adı not in help_acik:
                    # help_ogren metodunu cagirmak yerine direkt ekle
                    # (zaten ogrenilmis, sadece bilgi paylasimi)
                    help_acik[komut_adı] = {
                        "aciklama": açıklama,
                        "ikinci_satır": help_çıktısı[:200],
                        "tip": "READ",
                    }
                    self.komut_tehlike.save()
            except Exception:
                pass

        return kayıt

    def _güvenlik_kontrol(self, komut_adı: str) -> tuple[bool, str]:
        """Komutun güvenli çalıştırılabilir olup olmadığını kontrol eder."""
        # Salt-okunur komutlar her zaman güvenlidir
        salt_okunur = ("ls", "cat", "grep", "find", "ps", "df", "free",
                       "uname", "which", "file", "stat", "du", "pwd",
                       "whoami", "date", "wc", "head", "tail", "readlink",
                       "realpath", "free", "lscpu", "uname", "nproc",
                       "lsusb", "lspci", "lsblk", "dpkg", "apt-cache",
                       "ip", "ss", "ping", "dig", "nslookup", "host",
                       "whois", "systemctl", "service", "stat", "mount",
                       "lsblk", "md5sum", "sha256sum", "hexdump", "xxd",
                       "zcat", "tree", "findmnt", "readlink", "realpath",
                       "lshw", "dmidecode", "sensors", "pstree", "lsof",
                       "resolveip", "nstat", "lnstat", "netstat",
                       "ifconfig", "arp", "arp-scan", "traceroute",
                       "dig", "nslookup", "host", "whois", "curl", "wget",
                       "nmap", "dig", "nslookup")

        if komut_adı in salt_okunur:
            return True, "salt_okunur"

        # Yazma yetkisi gerektiren komutlar tehlikelidir
        yazma_komutları = ("rm", "mv", "cp", "chmod", "chown", "mkdir",
                           "rmdir", "dd", "mkfs", "fdisk", "parted",
                           "apt-get", "apt", "yum", "dnf", "pacman",
                           "systemctl", "service", "systemd",
                           "iptables", "ufw", "firewall",
                           "useradd", "usermod", "userdel", "groupadd",
                           "passwd", "chpasswd", "su", "sudo")

        if komut_adı in yazma_komutları:
            return False, "yazma_yetkisi_gerekli"

        return True, "bilinmiyor_ama_güvenli_varsayildi"

    # ---------------------------------------------------------------- ilerleme
    def ilerleme(self) -> Dict[str, Any]:
        """Öğrenme ilerleme raporu döndürür."""
        toplam = self.toplam_komut
        öğrenilen = len(self.öğrenilen_komutlar)
        yüzde = (öğrenilen / toplam * 100) if toplam > 0 else 0.0

        return {
            "toplam_komut": toplam,
            "ogrenilen": öğrenilen,
            "basarili": self.başarılı_öğrenme,
            "basarisiz": self.başarısız_öğrenme,
            "yuzde": round(yüzde, 2),
            "tamamlandi_mi": self.öğrenme_tamamlandı_mi,
            "gecerli_komut": (self.öğrenme_sırası[self.geçerli_komut_indeksi]
                              if self.geçerli_komut_indeksi < len(
                                  self.öğrenme_sırası) else None),
            "baslangic_zamani": self.başlangıç_zamanı,
            "bitis_zamani": self.bitiş_zamanı,
            "sure_sn": round((self.bitiş_zamanı or time.time())
                             - (self.başlangıç_zamanı or time.time()), 2),
        }

    def öğrenilen_komut_listesi(self) -> List[Dict[str, Any]]:
        """Öğrenilen tüm komutların listesini döndürür."""
        return list(self.öğrenilen_komutlar.values())

    def komutu_bul(self, komut_adı: str) -> Optional[Dict[str, Any]]:
        """Belirli bir komutun öğrenme kaydını döndürür."""
        return self.öğrenilen_komutlar.get(komut_adı)

    def kaydet(self, yol: Path | str) -> None:
        """Öğrenme durumunu JSON olarak kaydeder."""
        yol = Path(yol)
        yol.parent.mkdir(parents=True, exist_ok=True)
        veri = {
            "schema": 1,
            "toplam_komut": self.toplam_komut,
            "basarili_ogrenme": self.başarılı_öğrenme,
            "basarisiz_ogrenme": self.başarısız_öğrenme,
            "ogrenme_tamamlandi_mi": self.öğrenme_tamamlandı_mi,
            "gecerli_komut_indeksi": self.geçerli_komut_indeksi,
            "ogrenme_sirasi": self.öğrenme_sırası,
            "ogrenilen_komutlar": self.öğrenilen_komutlar,
            "baslangic_zamani": self.başlangıç_zamanı,
            "bitis_zamani": self.bitiş_zamanı,
        }
        tmp = yol.with_name(yol.name + ".tmp")
        tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        os.replace(tmp, yol)

    def yükle(self, yol: Path | str) -> bool:
        """Öğrenme durumunu JSON'dan yükler."""
        yol = Path(yol)
        if not yol.exists():
            return False
        try:
            veri = json.loads(yol.read_text(encoding="utf-8"))
            self.toplam_komut = veri.get("toplam_komut", 0)
            self.başarılı_öğrenme = veri.get("basarili_ogrenme", 0)
            self.başarısız_öğrenme = veri.get("basarisiz_ogrenme", 0)
            self.öğrenme_tamamlandı_mi = veri.get(
                "ogrenme_tamamlandi_mi", False)
            self.geçerli_komut_indeksi = veri.get(
                "gecerli_komut_indeksi", 0)
            self.öğrenme_sırası = veri.get("ogrenme_sirasi", [])
            self.öğrenilen_komutlar = veri.get("ogrenilen_komutlar", {})
            self.başlangıç_zamanı = veri.get("baslangic_zamani")
            self.bitiş_zamanı = veri.get("bitis_zamani")
            return True
        except (OSError, ValueError):
            return False
