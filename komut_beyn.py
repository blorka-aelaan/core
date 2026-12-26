"""komut_beyn.py — Komut seçimi ve öğrenme için ayrı sinir organı.

Komut_ogrenme.py 3444 komutu öğrenmiş (açıklama, güvenlik, vücut parçası),
ama bu bilgi noral_beyn'e gitmiyor. KomutBeyn bu veriyi alır, komutları
kategorilere ayırır ve bir intent'e göre en uygun komutu seçer.

Ayrı süreçte (ProcessPoolExecutor) çalışır; ana tick döngüsünü bloklamaz.
Kalıcılık: zeka/komut_beyn.json (komut skorları + kategori eşlemeleri).
"""

from __future__ import annotations

import json
import math
import os
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ------------------------------------------------------------------ Komut kategorileri
# Komut açıklaması ve paket adlarına göre anahtar kelime eşlemesi.
KATEGORI_ANAHTARLARI: Dict[str, Tuple[str, ...]] = {
    "dosya": (
        "list", "directory", "dosya", "dosyaları", "listele", "göster",
        "concatenate", "print", "yazdır", "oku", "okuma", "arama", "ara",
        "bul", "search", "stat", "file", "dosya türü", "bağlantı",
        "okunabilir", "yazılabilir", "çalıştırılabilir", "boyut", "disk",
        "kullanım", "dizin", "klasör", "hiyerarşi", "ağaç", "tree",
        "bağlama", "mount", "blok", "cihaz",
    ),
    "ağ": (
        "ağ", "network", "net", "ip", "ping", "traceroute", "trace",
        "dns", "host", "whois", "curl", "wget", "nmap", "scan", "tarama",
        "port", "soket", "socket", "bağlantı", "connection", "interface",
        "araç", "netstat", "lsof", "resolve", "arp", "ethtool", "route",
        "yönlendirme", "paket", "http", "ftp", "ssh", "telnet",
    ),
    "sistem": (
        "sistem", "system", "servis", "service", "paket", "package",
        "dpkg", "apt", "yum", "dnf", "rpm", "kurulu", "yükle", "kaldır",
        "güncelle", "upgrade", "install", "remove", "cpu", "bellek",
        "memory", "disk", "donanım", "hardware", "çekirdek", "kernel",
        "sıcaklık", "sensor", "sensorler", "donanım bilgisi", "lscpu",
        "lspci", "lsusb", "lshw", "dmidecode", "checksum", "md5", "sha",
        "hexdump", "xxd", "zcat", "sıkıştırma", "arşiv", "tar", "zip",
        "gzip", "bzip2", "xz", "7z", "uname", "hostname", "date", "saat",
        "zaman", "uptime", "free", "top", "vmstat", "iostat", "dmesg",
        "journalctl", "log", "kayıt",
    ),
    "işlem": (
        "işlem", "process", "proc", "ps", "pgrep", "pstree", "top",
        "kill", "killall", "pkill", "sinyal", "signal", "durdur",
        "sonlandır", "iştah", "nice", "renice", "nohup", "setsid",
        "disown", "arka plan", "background", "ön plan", "foreground",
        "bekle", "wait", "uyu", "sleep",
    ),
    "dizin": (
        "dizin", "directory", "klasör", "tree", "ağaç", "hiyerarşi",
        "blok", "cihaz", "mount", "bağlama", "lsblk", "findmnt",
    ),
    "diğer": (),  # kalan tüm komutlar
}

# Komut → kategori eşleştirmesi için komut ismi önekleri
KOMUT_ONEK_KATEGORI: Dict[str, str] = {
    "ls": "dosya", "cat": "dosya", "grep": "dosya", "find": "dosya",
    "head": "dosya", "tail": "dosya", "wc": "dosya", "stat": "dosya",
    "file": "dosya", "readlink": "dosya", "realpath": "dosya", "du": "dosya",
    "which": "dosya", "cp": "dosya", "mv": "dosya", "rm": "dosya",
    "mkdir": "dosya", "rmdir": "dosya", "touch": "dosya", "ln": "dosya",
    "chmod": "dosya", "chown": "dosya", "chgrp": "dosya", "diff": "dosya",
    "patch": "dosya", "tar": "dosya", "zip": "dosya", "unzip": "dosya",
    "gzip": "dosya", "gunzip": "dosya", "bzip2": "dosya", "xz": "dosya",
    "7z": "dosya", "rar": "dosya",
    "tree": "dizin", "lsblk": "dizin", "mount": "dizin", "umount": "dizin",
    "findmnt": "dizin", "df": "dizin",
    "ip": "ağ", "ss": "ağ", "ping": "ağ", "dig": "ağ", "nslookup": "ağ",
    "traceroute": "ağ", "curl": "ağ", "wget": "ağ", "nmap": "ağ",
    "ifconfig": "ağ", "arp": "ağ", "netstat": "ağ", "lsof": "ağ",
    "resolveip": "ağ", "nstat": "ağ", "lnstat": "ağ", "host": "ağ",
    "whois": "ağ", "route": "ağ", "ethtool": "ağ",
    "systemctl": "sistem", "service": "sistem", "dpkg": "sistem",
    "apt-cache": "sistem", "apt": "sistem", "lscpu": "sistem",
    "lspci": "sistem", "lsusb": "sistem", "lshw": "sistem",
    "dmidecode": "sistem", "sensors": "sistem", "md5sum": "sistem",
    "sha256sum": "sistem", "hexdump": "sistem", "xxd": "sistem",
    "zcat": "sistem", "uname": "sistem", "hostname": "sistem",
    "date": "sistem", "whoami": "sistem", "id": "sistem", "uptime": "sistem",
    "free": "sistem", "top": "sistem", "vmstat": "sistem",
    "iostat": "sistem", "dmesg": "sistem", "journalctl": "sistem",
    "ps": "işlem", "pgrep": "işlem", "pstree": "işlem",
    "kill": "işlem", "killall": "işlem", "pkill": "işlem",
    "xargs": "işlem", "nice": "işlem", "renice": "işlem",
}


def _komutu_kategorize_et(komut_adi: str, bilgi: Dict[str, Any]) -> str:
    """Bir komutun kategori'ni döndürür."""
    # Önce komut ismi öneğine bak
    ad = komut_adi.lower()
    if ad in KOMUT_ONEK_KATEGORI:
        return KOMUT_ONEK_KATEGORI[ad]

    # Açıklama ve paketlerden anahtar kelime eşlemesi
    metin = " ".join([
        bilgi.get("description", ""),
        " ".join(bilgi.get("packages", [])),
        komut_adi,
    ]).lower()

    en_iyi_kategori = "diğer"
    en_iyi_skor = 0
    for kategori, anahtarlar in KATEGORI_ANAHTARLARI.items():
        skor = sum(1 for anahtar in anahtarlar if anahtar in metin)
        if skor > en_iyi_skor:
            en_iyi_skor = skor
            en_iyi_kategori = kategori

    return en_iyi_kategori


class KomutBeyn:
    """Komut seçimi ve öğrenme organı (ayrı süreçte çalışır)."""

    def __init__(self, root: Path | str, seed: int = 7,
                 komut_tehlike: Any = None,
                 drives: Any = None):
        self.root = Path(root)
        self.rng = random.Random(seed)
        self.epsilon_base = 0.10  # temel keşif oranı
        self.epsilon = 0.10       # güncel keşif oranı (dinamik)
        self.komut_tehlike = komut_tehlike
        self.drives = drives

        # Komut kataloğu (komut_ogrenme.json'dan)
        self.komut_katalog: Dict[str, Any] = {}
        self.komut_bilgileri: Dict[str, Dict[str, Any]] = {}

        # Kategori → komut listesi
        self.kategori_komutlari: Dict[str, List[str]] = {
            "dosya": [], "ağ": [], "sistem": [], "işlem": [], "dizin": [], "diğer": []
        }

        # Komut skorları: komut_adi -> skor (0.0 .. 1.0)
        self.komut_skorlari: Dict[str, float] = {}

        # Intent → komut → skor (intent-özel öğrenme)
        self.intent_komut_skorlari: Dict[str, Dict[str, float]] = {}

        # Komut kullanım geçmişi: komut_adi -> {"son_kullanim": float, "basarili": int, "basarisiz": int, "son_intent": str}
        self.komut_kullanim_gecmisi: Dict[str, Dict[str, Any]] = {}

        # İstatistikler
        self.toplam_komut = 0
        self.toplam_secim = 0
        self.basarili_secim = 0
        self.basarisiz_secim = 0

        self._yukle()

    # ---------------------------------------------------------------- yükleme / kaydetme
    def _yukle(self) -> None:
        """komut_ogrenme.json'u yükler ve komutları kategorilere ayırır."""
        ogrenme_yolu = self.root / "zeka" / "komut_ogrenme.json"
        katalog_yolu = self.root / "zeka" / "komut_katalog.json"

        # Öğrenme verilerini yükle
        if ogrenme_yolu.exists():
            try:
                veri = json.loads(ogrenme_yolu.read_text(encoding="utf-8"))
                self.komut_bilgileri = veri.get("ogrenilen_komutlar", {})
                self.toplam_secim = int(veri.get("basarili_ogrenme", 0)) + \
                    int(veri.get("basarisiz_ogrenme", 0))
                self.basarili_secim = int(veri.get("basarili_ogrenme", 0))
                self.basarisiz_secim = int(veri.get("basarisiz_ogrenme", 0))
            except (OSError, ValueError):
                self.komut_bilgileri = {}

        # Katalog bilgilerini yükle (description, packages)
        if katalog_yolu.exists():
            try:
                kat = json.loads(katalog_yolu.read_text(encoding="utf-8"))
                self.komut_katalog = kat.get("commands", {})
            except (OSError, ValueError):
                self.komut_katalog = {}

        # Komutları kategorilere ayır
        tum_komutlar = set(self.komut_bilgileri.keys()) | set(self.komut_katalog.keys())
        for komut in tum_komutlar:
            bilgi = self.komut_bilgileri.get(komut, {})
            if not bilgi:
                bilgi = self.komut_katalog.get(komut, {})
            kategori = _komutu_kategorize_et(komut, bilgi)
            self.kategori_komutlari[kategori].append(komut)

            # Başlangıç skoru: başarılıysa 0.6, başarısızsa 0.3, bilinmiyorsa 0.5
            durum = bilgi.get("durum", "bilinmiyor")
            if durum == "basarili":
                self.komut_skorlari[komut] = 0.6
            elif durum == "basarisiz":
                self.komut_skorlari[komut] = 0.3
            else:
                self.komut_skorlari[komut] = 0.5

        # Kalıcı skorları yükle (varsa)
        kalici_yolu = self.root / "zeka" / "komut_beyn.json"
        if kalici_yolu.exists():
            try:
                kalici = json.loads(kalici_yolu.read_text(encoding="utf-8"))
                kayitli_skorlar = kalici.get("komut_skorlari", {})
                for komut, skor in kayitli_skorlar.items():
                    if komut in self.komut_skorlari:
                        self.komut_skorlari[komut] = float(skor)
                self.epsilon_base = float(kalici.get("epsilon_base", self.epsilon_base))
                self.epsilon = float(kalici.get("epsilon", self.epsilon))
                self.toplam_secim = int(kalici.get("toplam_secim", self.toplam_secim))
                self.basarili_secim = int(kalici.get("basarili_secim", self.basarili_secim))
                self.basarisiz_secim = int(kalici.get("basarisiz_secim", self.basarisiz_secim))
                # Intent-komut skorları
                iks = kalici.get("intent_komut_skorlari", {})
                if isinstance(iks, dict):
                    self.intent_komut_skorlari = {
                        intent: {k: float(v) for k, v in komutlar.items() if isinstance(v, (int, float))}
                        for intent, komutlar in iks.items() if isinstance(komutlar, dict)
                    }
                # Komut kullanım geçmişi
                kg = kalici.get("komut_kullanim_gecmisi", {})
                if isinstance(kg, dict):
                    self.komut_kullanim_gecmisi = kg
            except (OSError, ValueError):
                pass

        # Toplam komut sayısını güncelle (skor tablosundan)
        self.toplam_komut = len(self.komut_skorlari)

        # İlk kaydet: dosya yoksa oluştur (web panelinin okuyabilmesi için)
        self.kaydet()

    def kaydet(self) -> None:
        """Komut skorlarını ve istatistikleri diske yazar."""
        kalici_yolu = self.root / "zeka" / "komut_beyn.json"
        kalici_yolu.parent.mkdir(parents=True, exist_ok=True)
        veri = {
            "schema": 1,
            "komut_skorlari": self.komut_skorlari,
            "epsilon_base": self.epsilon_base,
            "epsilon": self.epsilon,
            "toplam_komut": self.toplam_komut,
            "toplam_secim": self.toplam_secim,
            "basarili_secim": self.basarili_secim,
            "basarisiz_secim": self.basarisiz_secim,
            "intent_komut_skorlari": self.intent_komut_skorlari,
            "komut_kullanim_gecmisi": self.komut_kullanim_gecmisi,
            "kategori_sayilari": {
                k: len(v) for k, v in self.kategori_komutlari.items()
            },
            "zaman": time.time(),
        }
        tmp = kalici_yolu.with_name(kalici_yolu.name + ".tmp")
        tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, kalici_yolu)

    # ---------------------------------------------------------------- komut seçimi
    def kategori_icin_uygun_komutlar(self, kategori: str) -> List[str]:
        """Belirli kategori için uygun (salt-okunur/güvenli) komutları döndürür."""
        komutlar = self.kategori_komutlari.get(kategori, [])
        # Güvenli komutları öncelikle
        guvenli = [k for k in komutlar
                   if self.komut_bilgileri.get(k, {}).get("guvenli_mi", True)]
        tehlikeli = [k for k in komutlar
                     if not self.komut_bilgileri.get(k, {}).get("guvenli_mi", True)]
        return guvenli + tehlikeli

    def _epsilon_guncelle(self) -> None:
        """Drives durumuna göre epsilon'ı dinamik ayarlar.

        Tehlikede/acıkken keşif azalır (hayatta kalma öncelikli),
        rahatlamada keşif artar.
        """
        if self.drives is None:
            self.epsilon = self.epsilon_base
            return
        try:
            energy = float(getattr(self.drives, "energy", 50.0))
            in_danger = bool(getattr(self.drives, "in_danger", False))
            pain = float(getattr(self.drives, "pain", 0.0))
            if callable(getattr(self.drives, "pain", None)):
                pain = float(self.drives.pain())
        except (TypeError, ValueError):
            energy, in_danger, pain = 50.0, False, 0.0

        # Temel epsilon
        eps = self.epsilon_base
        # Tehlikede çok az keşif
        if in_danger or pain > 0.5:
            eps *= 0.3
        # Düşük enerjide de az keşif
        elif energy < 30.0:
            eps *= 0.5
        elif energy < 60.0:
            eps *= 0.75
        self.epsilon = max(0.02, min(0.60, eps))

    def _komut_tehlikeli_mi(self, komut: str) -> bool:
        """Komut_tehlike modeline göre komut tehlikeli mi?"""
        if self.komut_tehlike is None:
            return False
        try:
            skor = self.komut_tehlike.tahmin(
                komut=komut,
                zarar_tipi=getattr(self.komut_tehlike, "_zarar_tipi", lambda k: "bilinmeyen")(komut) if hasattr(self.komut_tehlike, "_zarar_tipi") else "bilinmeyen",
                enerji_etkisi=getattr(self.komut_tehlike, "_enerji_etkisi", lambda k: 0)(komut) if hasattr(self.komut_tehlike, "_enerji_etkisi") else 0,
                olum_olasiligi=getattr(self.komut_tehlike, "_olum_olasiligi", lambda k: 0.0)(komut) if hasattr(self.komut_tehlike, "_olum_olasiligi") else 0.0,
            )
            return skor >= 0.80
        except Exception:
            return False

    def komut_sec(self, intent: str, stim: Optional[List[float]] = None) -> Optional[Dict[str, Any]]:
        """Bir intent için en uygun komutu seçer.

        Döner: {"komut": str, "kategori": str, "skor": float, "argv": List[str]}
        veya None (uygun komut yoksa).
        """
        # Epsilon'ı dinamik ayarla
        self._epsilon_guncelle()

        # Intent'e kategori eşlemesi
        kategori = self._intent_den_kategoriye(intent)
        uygun = self.kategori_icin_uygun_komutlar(kategori)
        if not uygun:
            # Diğer kategoriden dene
            uygun = self.kategori_icin_uygun_komutlar("diğer")
        if not uygun:
            return None

        # Tehlikeli komutları filtrele (komut_tehlike varsa)
        if self.komut_tehlike is not None:
            guvenli_uygun = [k for k in uygun if not self._komut_tehlikeli_mi(k)]
            if guvenli_uygun:
                uygun = guvenli_uygun
            else:
                # Tüm komutlar tehlikeli → seçilebilir komut yok
                return None

        # Intent-özel skorları kullan (varsa), yoksa genel skor
        def _skor_oku(k: str) -> float:
            intent_skorlari = self.intent_komut_skorlari.get(intent, {})
            if k in intent_skorlari:
                return float(intent_skorlari[k])
            return self.komut_skorlari.get(k, 0.5)

        # Keşif: epsilon oranında rastgele
        if self.rng.random() < self.epsilon:
            secilen = self.rng.choice(uygun)
        else:
            # En yüksek skorlu komutu seç
            skorlar = [(k, _skor_oku(k)) for k in uygun]
            max_skor = max(s for _, s in skorlar)
            adaylar = [k for k, s in skorlar if s >= max_skor - 0.01]
            secilen = self.rng.choice(adaylar)

        # Kullanım geçmişini güncelle
        simdi = time.time()
        self.komut_kullanim_gecmisi[secilen] = {
            "son_kullanim": simdi,
            "son_intent": intent,
            "basarili": self.komut_kullanim_gecmisi.get(secilen, {}).get("basarili", 0),
            "basarisiz": self.komut_kullanim_gecmisi.get(secilen, {}).get("basarisiz", 0),
        }

        bilgi = self.komut_bilgileri.get(secilen, {})
        katalog_bilgi = self.komut_katalog.get(secilen, {})
        paths = katalog_bilgi.get("paths", [])

        self.toplam_secim += 1

        return {
            "komut": secilen,
            "kategori": kategori,
            "skor": round(_skor_oku(secilen), 4),
            "genel_skor": round(self.komut_skorlari.get(secilen, 0.5), 4),
            "intent_skor": round(
                self.intent_komut_skorlari.get(intent, {}).get(secilen, 0.0), 4
            ),
            "durum": "var",
            "aciklama": bilgi.get("aciklama", katalog_bilgi.get("description", "")),
            "guvenli_mi": bilgi.get("guvenli_mi", True),
            "vucut_parcasi": bilgi.get("vucut_parcasi", "bilinmiyor"),
            "paths": paths,
            "argv": [secilen],  # varsayılan argv, kullan.py özelleştirebilir
            "epsilon": round(self.epsilon, 4),
        }

    def _intent_den_kategoriye(self, intent: str) -> str:
        """Intent string'inden kategori tahmini."""
        intent_lower = intent.lower()
        # Önce belirli intent kalıpları
        if intent_lower in ("ag_tara", "ag_ara", "network_scan", "net_tara"):
            return "ağ"
        if intent_lower in ("dosya_bul", "dosya_ara", "file_find", "file_search"):
            return "dosya"
        if intent_lower in ("sistem_sor", "sistem_bilgi", "system_info",
                            "system_query"):
            return "sistem"
        if intent_lower in ("islem_sor", "islem_bilgi", "process_info",
                            "process_query"):
            return "işlem"
        # Genel anahtar kelime eşlemesi
        if any(k in intent_lower for k in ("ağ", "network", "net ", " ip ",
                                            " ping ", " traceroute ",
                                            " dns ", " curl ", " wget ",
                                            " nmap ", " port ", " scan")):
            return "ağ"
        if any(k in intent_lower for k in ("dosya", "file", "dizin", "directory",
                                            "klasör", "listele", " bul ",
                                            " ara ", " okuma", " oku ",
                                            " yazdır", " stat ")):
            return "dosya"
        if any(k in intent_lower for k in ("sistem", "system", "paket", "package",
                                            "dpkg", "apt", "servis", "service",
                                            "cpu", "bellek", "donanım", "kernel")):
            return "sistem"
        if any(k in intent_lower for k in ("işlem", "process", " ps ",
                                            " pgrep ", " pstree ", " top ",
                                            " kill ", " killall ", " pkill ")):
            return "işlem"
        return "diğer"

    # ---------------------------------------------------------------- öğrenme
    def ogren(self, komut: str, basarili: bool, odul: float,
              intent: str = "") -> None:
        """Komut skorunu sonuçtan günceller.

        Genel skor yanı sıra intent-özel skor ve kullanım geçmişi de
        güncellenir. Böylece "bu komut bu intent için ne kadar başarılı?"
        sorusuna yanıt verilebilir.
        """
        # Genel skor güncelleme
        eski = self.komut_skorlari.get(komut, 0.5)
        lr = 0.15
        if basarili:
            yeni = eski + lr * (1.0 - eski)
            self.basarili_secim += 1
        else:
            yeni = eski - lr * (max(0.0, eski) + abs(odul) * 0.1)
            self.basarisiz_secim += 1
        self.komut_skorlari[komut] = max(0.0, min(1.0, yeni))

        # Intent-özel skor güncelleme
        if intent:
            intent_skorlari = self.intent_komut_skorlari.setdefault(intent, {})
            eski_i = intent_skorlari.get(komut, 0.5)
            if basarili:
                yeni_i = eski_i + lr * (1.0 - eski_i)
            else:
                yeni_i = eski_i - lr * (max(0.0, eski_i) + abs(odul) * 0.1)
            intent_skorlari[komut] = max(0.0, min(1.0, yeni_i))

        # Kullanım geçmişi güncelleme
        gecmis = self.komut_kullanim_gecmisi.setdefault(komut, {
            "son_kullanim": time.time(),
            "son_intent": intent or "",
            "basarili": 0,
            "basarisiz": 0,
        })
        gecmis["son_kullanim"] = time.time()
        if intent:
            gecmis["son_intent"] = intent
        if basarili:
            gecmis["basarili"] = int(gecmis.get("basarili", 0)) + 1
        else:
            gecmis["basarisiz"] = int(gecmis.get("basarisiz", 0)) + 1

        self.kaydet()

    def rapor(self) -> Dict[str, Any]:
        """Komut beyni durumu raporu."""
        ortalama_skor = (
            sum(self.komut_skorlari.values()) / max(1, len(self.komut_skorlari))
            if self.komut_skorlari else 0.0
        )
        return {
            "toplam_komut": len(self.komut_skorlari),
            "kategori_sayilari": {
                k: len(v) for k, v in self.kategori_komutlari.items()
            },
            "ortalama_skor": round(ortalama_skor, 4),
            "toplam_secim": self.toplam_secim,
            "basarili_secim": self.basarili_secim,
            "basarisiz_secim": self.basarisiz_secim,
            "basari_orani": round(
                self.basarili_secim / max(1, self.toplam_secim), 4
            ),
            "epsilon": self.epsilon,
        }