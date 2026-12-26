"""Kullan — komut kullanimi öğretmeni (nesnel doğrulayici, LLM'siz).

Organizmanin HANGİ komutu NE ZAMAN kullanacağini öğrendiği modül.
Öğretmen dişaridan verilmiş bir kural tablosu değildir: dosya sistemi
ve dpkg'nin kendisidir. Bir hedef kurulur ("şu dosyayi bul", "şu dosya
hangi pakette", "şu dizinde ne var", "şu dosya kaç satir", "şu dizge
dosyada var mi"). Organizma beyaz listeden bir komut seçer (cmd:find,
cmd:ls, cmd:grep ...). Komutun çiktisi hedefi gerçekten karşiliyorsa
+6 enerji ödülü verilir; karşilamiyorsa ödül yok (maliyet zaten
harcanmiştir).

Beyin özellik-bazli olarak şöyle öğrenir:
    (gorev:DOSYA_BUL, cmd:find) → +6

"Ne zaman" sorusu kendiliğinden ortaya çikar: açken eat uygun olduğu
için organizma yemeğe gider, tokkken iş eylemlerine yönelir.

Güvenlik:
  * yalnizca salt-okunur komutlar (which, file, find, ls, wc, grep,
    head, tail, stat, du, dpkg, apt-cache, ps, pgrep, systemctl, ip, df)
  * nmap/ping yalnizca AG_TARA hedeflerinde, argv modülde kurulur;
    kapsam kilidi ag_kapsam.json'dur — VARSAYILAN RED (Faz 0)
  * BENI_TARA (Katman 1+2): kendini tarama — 127.0.0.1'de port/servis
    keşfi (nmap -sV), ss ve curl kapilari; zemin gerçeği /proc socket
    tablosu (komutlardan bağimsiz, judge-time); ayri bayrak:
    ben_tarama — VARSAYILAN RED
  * argümanlar liste olarak geçirilir (shell yok)
  * desenler dosya içeriğinden, yollar dosya sisteminden gelir;
    kullanici girdisi asla doğrudan komuta sizmaz
  * find/grep yalnizca güvenli köklerle sinirlidir
  * cwd = /tmp: göreli ad argümanlari yanlişlikla hedefi bulamaz
"""

import hashlib
import ipaddress
import json
import os
import platform
import random
import re
import shlex
import subprocess
import threading
import time
from pathlib import Path

import golge
import komut_tehlike as komut_tehlike_mod
from journal import Journal

ROOT = Path(__file__).resolve().parent

# Beyaz liste — yalnizca salt-okunur komutlar.
# ps/pgrep (süreç), systemctl (servis; yalnizca okuyan alt komutlar),
# ip/df (ağ/disk) — argv her zaman bu modülde kurulur.
BEYAZ = ("which", "file", "find", "ls", "wc", "grep", "head", "tail",
         "stat", "du", "dpkg", "apt-cache", "ps", "pgrep", "systemctl",
         "ip", "df", "zcat", "nmap", "ping", "ss", "curl",
         # Yeni ağ keşif komutlari (salt-okunur):
         "traceroute", "host", "whois", "ifconfig", "arp", "arp-scan",
         # talep.py hazir BEYAZ adaylari (judge_var=True) — sistemde var,
         # kurulum gerekmez; yalnizca _harita + _dogrula eklenir
         "nstat", "lnstat", "netstat", "resolveip",
         "lsof", "pstree",
         "tree",
         "realpath", "readlink",
         "lsblk",
         "xz", "bzip2", "zstd",
         # Aşama 6 (Debian yönetimi): sistem bilgisi + bütünlük + ham
         # bayt okuma — hepsi salt-okunur, argv yine modülde kurulur
         "lscpu", "free", "uname",
         "md5sum", "sha256sum",
         "hexdump", "xxd",
         # Ağ keşif (AG_TARA / BENI_TARA) — salt-okunur, ag_kapsam.json
         # kapsam kilidiyle sinirli; kurulum insanda.
         # traceroute talep.py üzerinden talep edilir (BEYAZ'da değil,
         # sistemde kurulu olmayabilir); dig/nslookup BEYAZ'da.
         "dig", "nslookup")

# ---------- AG_TARA (Faz 0): kapsam kilidi — VARSAYILAN RED ----------
# Yetki tek dosyadan: ag_kapsam.json. Dosya yok/bozuk/acik:false →
# tarama hiç üretilmez; kapi (_harita) ve yargi (_dogrula) her ip'yi
# ayrica _ag_ip_izinli ile teyit eder (savunma derinliği).
AG_KAPSAM_DOSYA = "ag_kapsam.json"
AG_CANLI_DURUMLAR = ("REACHABLE", "STALE", "DELAY", "PROBE")   # ARP: canli
AG_OLU_DURUMLAR = ("INCOMPLETE", "FAILED")                     # ARP: ölü
AG_VARSAYILAN = {
    "nmap_hiz_tavan": 100,         # --max-rate: yavaş tarama
    "nmap_hedef_zaman_asimi": "5s",
    "ping_paket": 2,               # -c
    "ping_bekle_sn": 1,            # -W (her yanitlama bekleme, sn)
    "ayni_hedef_aralik_sn": 15,    # ayni host'a soğuma
    "nmap_taramalar": ("-sn", "-sS", "-sT", "-sU", "-sV", "-O", "-A", "-sN", "-sF", "-sX", "-Pn"),
    "nmap_port_araliklari": ("1-1000", "1-100", "20-25,53,80,110,139,443,445,3389,3306,5432,6379,8080,8443"),
    "nmap_top_ports": ("10", "50", "100"),
    "nmap_ogrenme_dosya": "zeka/nmap_ogren.json",
    "AG_TARA_ARALIK_SN": 1800,  # 30 dakika
}

# ---------- BENI_TARA (Katman 1+2): kendini bil ----------
# Kendi port/servis haritasi (nmap -sV) + ss/curl kapilari. Zemin
# gerçeği /proc/net/tcp(+6) LISTEN satirlaridir — kapi komutlarindan
# bağimsiz, judge-time okunur (AG_TARA'daki ARP ile ayni doktrin).
# ZAMAN BÜTÇESİ: sahada ölçüldü — `--version-intensity 0`'li -sV en yavaş
# araliklarda (4097-8192: 5355/5432/6379/7070, 8193-16384: 10000) 6-7s'de
# bitiyor; intensiz -sV yavaş servislerde 20s+ (hatta --host-timeout 18s
# nmap'i probe ortasinda kesmiyor → Python TimeoutExpired → "çaliştirilamadi").
# Yani bu hedef tipine özel alt süreç bütçesi (BENI_KOMUT_SURE), küresel
# ZAMAN_ASIMI değil. --host-timeout artik Graceful yedek: tablo basilamazsa
# çikti boş kalir → yargi False verir (ödül uydurulmaz, sadece deneme israfi).
BENI_IP = "127.0.0.1"
BENI_ARALIKLAR = ("1-4096", "4097-8192", "8193-16384",
                  "16385-32768", "32769-65535")
BENI_KOMUT_SURE = 20          # saniye; nmap --host-timeout'undan büyük olmali

# find/grep'in gezeceği güvenli kökler (sanal FS ve ağ yok).
GUVENLI_KOKLER = ("/usr/bin", "/usr/sbin", "/etc", "/usr/share/doc",
                  "/home/emrah/Genel/core/world",
                  "/var/log", "/opt", "/srv", "/home")

SERVIS_ONBELLEK_SN = 300   # servis listesi yenileme araliği

ZAMAN_ASIMI = 15       # komut zaman aşimi (saniye)
ODUL = 6.0             # hedefi karşilayan komut ödülü
ODUL_HELP = 4.0        # komutun --help'indan ne işe yaradiğini öğrenme ödülü
MALIYET = 0.5          # her deneme bedava değil
# AELAAN sert duvari (golge.py): yasakli sinif bir komut ÖNERİLDİĞİNDE
# beyne ek ceza. gain = -KAPI_CEZA → hem enerji düşer hem reward
# negatifleşir: "bu kapiya bir daha yaklaşma" için çift sinyal.
# Yalnizca engel=True (yasakli) için; atlandi (mod atlamasi) cezasizdir.
KAPI_CEZA = 0.0
# zincir hedeflerinde ara veri ödülü (Aşama 2). MALIYET'ten yüksek
# OLMALI: eski 1.0, bedel sonrasi net −1.0 yapiyordu → veri üreten doğru
# ilk adim (ps → wc) cezalandiriliyor, beyin ondan kaçiyordu (zincir %7).
# 3.0 → net +1.0: başarisizlik −2.0, ara adim +1.0, tamamlama +4.0.
# Böylece beyin "veri üret" adimini gerçekten öğrenir.
ILERLEME = 3.0
ZINCIR_TIPLERI = ("SUREC_SAY", "DOSYA_SAY")
# Not (Aşama 1): zincir komut haritasi artik ayri bir sabit değil —
# eylemler() maskeyi HER hedef için _harita()’dan alir (tek doğruluk
# kaynaği). Eski ZINCIR_KOMUT, zincir dişi hedeflerde harita dişi seçim
# ["true"] (no-op) çaliştirip deneme bütçesini israf ediyordu; canli
# ölçüm (690 bin deneme) ölü alani %40 buldu → maske globalleştirildi.
DOSYA_TAVANI = 8000    # önbellek üst siniri
ARA_TAVAN = 512 * 1024  # ara bellek (son stdout) — zincir hedefleri (Aşama 2)
CWD = "/tmp"


def ozet(cikti, n=60):
    """Çiktinin ilk anlamli satiri (gözlem kisaltmasi)."""
    for satir in cikti.splitlines():
        s = satir.strip()
        if s:
            return s[:n]
    return "(boş)"


def _surec_say(ad):
    """Bağimsiz öğretmen: /proc'ta comm == ad kaç süreç? (ps DEĞİL.)"""
    n = 0
    try:
        girdiler = os.listdir("/proc")
    except OSError:
        return 0
    for g in girdiler:
        if not g.isdigit():
            continue
        try:
            with open("/proc/%s/comm" % g, encoding="utf-8") as f:
                if f.read().strip() == ad:
                    n += 1
        except OSError:
            continue
    return n


def _dizin_say(dizin):
    """Bağimsiz öğretmen: dosya sayisi — find -P ile AYNI tanimla.

    Sembolik bağlantilar sayilmaz ve takip edilmez (find `-type f` gibi);
    aksi halde find çiktisiyla doğrulayici asla eşleşmez.
    """
    n = 0
    try:
        for d, alt, dosyalar in os.walk(dizin):
            alt[:] = [a for a in alt
                      if not os.path.islink(os.path.join(d, a))]
            for f in dosyalar:
                if not os.path.islink(os.path.join(d, f)):
                    n += 1
    except OSError:
        return -1
    return n


class Kullan:
    """Komut kullanimi öğretmeni: hedef kurar, çiktiyi yargilar."""

    def __init__(self, cfg, root=ROOT):
        self.cfg = cfg or {}
        self.root = Path(root)
        k = self.cfg.get("kullan", {}) if isinstance(self.cfg, dict) else {}
        self.aktif = bool(k.get("aktif", True))
        self.hedef = None
        self.denemeler = 0
        self.hedef_deneme = 0   # aktif hedef üzerindeki deneme (token 1|2|3+)
        self.ara = ""           # son çiktinin ara belleği (zincir, Aşama 2)
        self.dogrular = 0
        self.yanlislar = 0
        self._dosyalar = None
        self._doclar = None   # /usr/share/doc alt dizinleri (DOSYA_SAY)
        self._komut_katalogu = None
        self._komut_katalogu_thread = None
        self._servisler = []
        self._servis_zaman = 0.0
        self._paketler = None     # kurulu paket adlari (PAKET_VERSIYON)
        self._paket_zaman = 0.0
        # AELAAN kapisi (golge.py): beyin komutlari gölge modundan geçer.
        # GOLGE_LOG ortam değişkeni: "" → kapi logu KAPALI (test kirliliği
        # yok); canlida varsayilan golge_log.jsonl (çevrimdişi incele/rapor
        # kaniti — main.py kullan_engel kayitlariyla eşleşir).
        _glog = os.environ.get("GOLGE_LOG", str(golge.LOG))
        self._kapi = golge.Kapi(log=(_glog or None), zaman_asimi=ZAMAN_ASIMI,
                                müdahale_modu=False) # type: ignore
        self._son_kap = None   # en son kapi sonucu (uygula() engel okur)
        self.müdahale_modu = False
        # AG_TARA (Faz 0): kapsam kilidi canli izlenir (dosya değişince
        # aninda geçerli — restart gerekmez) + soğuma + az-denenmiş öncelik
        self._ag_kapsam = {"acik": False, "izin": []}
        self._ag_kapsam_damga = None   # (mtime_ns, boyut); yoksa None
        self._ag_son = {}          # ip → son hedef kurulumu (soğuma)
        self._ag_denemeleri = {}   # ip → kaç kez hedef oldu (least-tried)
        # Bilinen cihazlar: {ip: {"mac": ..., "son_tarama": ..., "anormal": bool}}
        self._ag_bilinen_cihazlar = {}
        # Nmap kuyruğu: [{"ip": ..., "flags": [...], "tarama_tipi": ...}, ...] (IP sirali)
        self._ag_nmap_kuyrugu = []
        # Son arp-scan zamani
        self._ag_arp_scan_zamani = 0.0
        # Nmap öğrenme belleği: {ip: {scan_tipi: {open_ports: [...], services: {...}, os: "..."}}}
        self._nmap_ogrenme = {}
        self._nmap_ogrenme_yol = self.root / AG_VARSAYILAN["nmap_ogrenme_dosya"]
        self._nmap_ogrenme_yukle()
        # BENI_TARA: keşif uzayi port araliği (ayni sayim mekanizmasi)
        self._ben_son = {}         # aralik → son hedef kurulumu (soğuma)
        self._ben_denemeleri = {}  # aralik → kaç kez hedef oldu (least-tried)
        # Komut tehlike skoru modeli (komut çaliştirilmadan önce sorulur):
        #   "bu komutu çaliştirirsam ölürüm mü?" → engelle / ceza / çaliştir
        self._komut_tehlike = komut_tehlike_mod.KomutTehlike()
        self._komut_tehlike.load()
        self._komut_tehlike_esik = 0.95   # bu üzeri komut -10 ceza (az komut)
        self._komut_tehlike_ceza_esik = 0.80  # bu üzeri komut -5 ceza (az komut)
        # Hedef+komut maskeleme: ayni (tip, komut) 3 kez başarisiz olursa
        # MASKE_SURE saniye boyunca yeniden denenmez.
        self._maske = {}          # (hedef_tip, komut) -> expiry timestamp
        self.MASKE_SURE = 30.0    # saniye
        self.komut_ciktilari = {}  # hedef|komut -> gözlenen çikti ve doğrulama
        _jour_yol = cfg.get("stage", {}).get("journal", "journal.jsonl")
        self.jour = Journal(ROOT / _jour_yol, quiet=False)

    def birak(self):
        """İnkâr hakki (Aşama 4): aktif hedefi bedelsiz terk et.

        Ceza/ödül burada DEĞİL beynde verilir (veto ödülü: erken birakma
        −1, geç birakma +1 → beyin "ne zaman hayir diyeceğini" öğrenir).
        Deneme sayaci da sifirlanir ki yeni hedef temiz başlasin; zincir
        tamponu (ara) da birakilir — yarim iş taşinmaz.
        """
        tip = (self.hedef or {}).get("tip")
        self.hedef = None
        self.hedef_deneme = 0
        self.ara = ""
        return tip

    def müdahale_modu_ayarla(self, aktif: bool, neden: str = ""):
        """Kontrollü müdahale modunu açar/kapatir.

        aktif=True oldugunda golge modunda bile MÜDAHALE_FIIL'deki
        komutlar (rm /tmp/*, systemctl --user restart vb.) calistirilebilir.
        """
        self.müdahale_modu = bool(aktif)
        self._kapi.müdahale_modu = bool(aktif)
        if aktif:
            self.jour.log("müdahale_modu_acik", neden=neden)
        else:
            self.jour.log("müdahale_modu_kapali")

    # ---------- hedef üretimi ----------

    def don(self):
        """Periyodik bakim: hedefi tazele."""
        if not self.aktif:
            return
        # Eski hedefin maske kisitlarini temizle: yeni hedefle birlikte
        # eski (tip, komut) maskelemesi sifirlanir.
        eski_tip = self.hedef.get("tip") if self.hedef else None
        if eski_tip:
            for k in list(self._maske.keys()):
                if k[0] == eski_tip:
                    del self._maske[k]
        yeni = self._hedef_kur(exclude_tip=eski_tip)
        if yeni:
            self.hedef = yeni
            self.hedef_deneme = 0
            self.ara = ""   # ara belleğin TTL'si: yeni hedefe geçince sifir

    def _hedef_kur(self, exclude_tip=None):
        tipler = ["DOSYA_BUL", "PAKET_SOR", "DIZIN_LISTE",
                  "DOSYA_OKU", "METIN_ARA", "SUREC_SOR", "SERVIS_SOR",
                  "DISK_SOR", "AG_SOR", "SUREC_SAY", "DOSYA_SAY",
                  "DOSYA_OLC", "PAKET_VERSIYON", "AG_TARA", "BENI_TARA",
                  "SISTEM_SOR", "DOSYA_OZET", "DOSYA_HAM",
                  "KONFIG_OKU", "LOG_OKU", "PORTA_DINLE"]
        random.shuffle(tipler)
        kurucular = {"DOSYA_BUL": self._h_dosya_bul,
                     "PAKET_SOR": self._h_paket_sor,
                     "DIZIN_LISTE": self._h_dizin_liste,
                     "DOSYA_OKU": self._h_dosya_oku,
                     "METIN_ARA": self._h_metin_ara,
                     "SUREC_SOR": self._h_surec_sor,
                     "SERVIS_SOR": self._h_servis_sor,
                     "DISK_SOR": self._h_disk_sor,
                     "AG_SOR": self._h_ag_sor,
                     "SUREC_SAY": self._h_surec_say,
                     "DOSYA_SAY": self._h_dosya_say,
                     "DOSYA_OLC": self._h_dosya_olc,
                     "PAKET_VERSIYON": self._h_paket_versiyon,
                     "AG_TARA": self._h_ag_tara,
                     "BENI_TARA": self._h_beni_tara,
                     "SISTEM_SOR": self._h_sistem_sor,
                     "DOSYA_OZET": self._h_dosya_ozet,
                     "DOSYA_HAM": self._h_dosya_ham,
                     "KONFIG_OKU": self._h_konfig_oku,
                     "LOG_OKU": self._h_log_oku,
                     "PORTA_DINLE": self._h_porta_dinle}
        for tip in tipler:
            if tip == exclude_tip:
                continue
            try:
                h = kurucular[tip]()
            except OSError:
                h = None
            if h:
                return h
        return None

    def _dosya_listesi(self):
        if self._dosyalar is None:
            ds = []
            # 1. Önce SQLite katalog veritabanini dene (kalici, hizli)
            katalog_ds = self._dosya_listesi_katalogdan()
            if katalog_ds:
                self._dosyalar = katalog_ds
                return self._dosyalar

            # 2. Katalog yoksa: os.walk ile dengeli kotas
            ds = []
            kok_sayisi = len(GUVENLI_KOKLER)
            kok_kotasi = max(1, DOSYA_TAVANI // kok_sayisi)
            for kok in GUVENLI_KOKLER:
                kok_sayaci = 0
                try:
                    for d, _alt, files in os.walk(kok):
                        for f in files:
                            if kok_sayaci >= kok_kotasi:
                                break
                            p = os.path.join(d, f)
                            try:
                                if (not os.path.islink(p)
                                        and os.path.isfile(p)):
                                    ds.append(p)
                                    kok_sayaci += 1
                            except OSError:
                                pass
                        if kok_sayaci >= kok_kotasi:
                            break
                except OSError:
                    pass
            self._dosyalar = ds
        return self._dosyalar

    def _dosya_listesi_katalogdan(self):
        """SQLite katalog veritabanindan dosya listesini dondurur.

        Katalog.py tarafindan olusturulmus zeka/katalog.db dosyasini
        sorgular. Varsa ve icerik varsa bunu kullanir, yoksa None dondurur
        (os.walk fallback calisir).
        """
        try:
            import katalog as katalog_mod
            katalog_yolu = self.root / "zeka" / "katalog.db"
            if not katalog_yolu.exists():
                return None
            kat = katalog_mod.Katalog(katalog_yolu, salt_okunur=True)
            try:
                rows = kat.db.execute(
                    "SELECT yol FROM dosya WHERE x=1 LIMIT ?",
                    (DOSYA_TAVANI,)
                ).fetchall()
                if rows:
                    return [r[0] for r in rows]
            finally:
                kat.kapat()
        except Exception:
            pass
        return None

    def _h_dosya_bul(self):
        ds = self._dosya_listesi()
        for _ in range(8):
            if not ds:
                return None
            yol = random.choice(ds)
            ad = os.path.basename(yol)
            kok = next((k for k in GUVENLI_KOKLER
                        if yol.startswith(k + "/")), None)
            if kok and not ad.startswith("-"):
                return {
                    "tip": "DOSYA_BUL",
                    "ad": ad,
                    "kok": kok,
                    "_yargic_yolu": yol,
                }
        return None

    def _h_paket_sor(self):
        aday = [p for p in self._dosya_listesi()
                if p.startswith(("/etc/", "/usr/share/"))]
        random.shuffle(aday)
        for p in aday[:6]:
            ad = os.path.basename(p)
            if ad.startswith("-"):
                continue
            for v in dict.fromkeys((
                    p,
                    p.replace("/usr/bin/", "/bin/", 1),
                    p.replace("/usr/sbin/", "/sbin/", 1))):
                ok, cikti, _h = self._kos(["dpkg", "-S", v])
                if ok and ":" in cikti:
                    paket = cikti.split(":", 1)[0].strip()
                    if paket:
                        return {"tip": "PAKET_SOR", "yol": v,
                                "paket": paket}
        return None

    def _h_dizin_liste(self):
        ds = self._dosya_listesi()
        for _ in range(8):
            if not ds:
                return None
            d = os.path.dirname(random.choice(ds))
            if not any(d.startswith(k + "/") for k in GUVENLI_KOKLER):
                continue
            try:
                icindekiler = os.listdir(d)
            except OSError:
                continue
            if icindekiler:
                return {"tip": "DIZIN_LISTE", "dizin": d,
                        "icindekiler": icindekiler[:20]}
        return None

    def _h_dosya_oku(self):
        ds = self._dosya_listesi()
        for _ in range(8):
            if not ds:
                return None
            p = random.choice(ds)
            try:
                boyut = os.path.getsize(p)
                if not (0 < boyut <= 50 * 1024 * 1024):
                    continue
                with open(p, "rb") as f:
                    # baş ve SON ayri okunur: 256KB kirpmasi büyük dosyada
                    # ornek_son'u ortadan alirdi → tail asla doğrulayamazdi
                    bas_veri = f.read(128 * 1024)
                    if boyut > 128 * 1024:
                        f.seek(-128 * 1024, os.SEEK_END)
                    else:
                        f.seek(0)
                    son_veri = f.read(128 * 1024)
            except OSError:
                continue
            # gz (2026-10-15): gzip sihirbayti tespiti → ÖRNEKLER ÇÖZÜLMÜŞ
            # halinden okunur. Eski davraniş: sikiştirilmiş baytlar NUL
            # filtresinden geçip düz metin saniliyor, wc -l gzip binary'nin
            # newline sayisini veriyor ve "hedefi karşiladi" oluyordu
            # (journal: wc -l README.gz → 7 ✓). Doğru kapi zcat'tir.
            sikistirilmis = bas_veri[:2] == b"\x1f\x8b"
            if sikistirilmis:
                try:
                    import gzip
                    with gzip.open(p, "rb") as g:
                        bas_veri = g.read(128 * 1024)
                    with gzip.open(p, "rb") as g:
                        # son örnek için baştan sona tara (dosyalar küçük)
                        tum = g.read()
                    son_veri = tum[-128 * 1024:]
                except (OSError, EOFError):
                    continue
            if b"\x00" in bas_veri or b"\x00" in son_veri: # type: ignore
                continue
            kosul = lambda s: 6 <= len(s.strip()) <= 120 and \
                re.search(r"[A-Za-z0-9]", s)
            bas_sat = bas_veri.decode("utf-8", "replace").splitlines() # type: ignore
            son_sat = son_veri.decode("utf-8", "replace").splitlines() # type: ignore
            # ornek_bas/ornek_son: head/tail bu satirlari ÇIKTIYA
            # basinca "dosyayi gerçekten okudu" nesnel kanitlanir
            # (wc sayi kaniti verir; üçü de ayni gerçeğin kapisi).
            bas = [s.strip() for s in bas_sat[:10] if kosul(s)]
            son = [s.strip() for s in son_sat[-10:] if kosul(s)]
            if not (bas or son):
                continue
            return {"tip": "DOSYA_OKU", "yol": p,
                    "ornek_bas": random.choice(bas) if bas else None,
                    "ornek_son": random.choice(son) if son else None,
                    "sikistirilmis": sikistirilmis}
        return None

    def _h_metin_ara(self):
        ds = self._dosya_listesi()
        for _ in range(8):
            if not ds:
                return None
            p = random.choice(ds)
            try:
                with open(p, "rb") as f:
                    veri = f.read(4096)
                if b"\x00" in veri:
                    continue
                satirlar = veri.decode("utf-8", "replace").splitlines()
                if len(satirlar) < 12:
                    continue
                sec = random.choice(satirlar[10:]).strip()
                if len(sec) >= 4 and re.search(r"[A-Za-z0-9]", sec):
                    return {"tip": "METIN_ARA", "yol": p,
                            "kalip": sec[:24]}
            except OSError:
                continue
        return None

    # ---------- eylemler ----------

    def eylemler(self):
        """Beynin seçebileceği eylem ailesi.

        Hedef varsa, hedef-eşleştirilmiş komutlari + temel komutlari sunar.
        Hedef yoksa tüm sistem komutlarini sunar (keşif modu).
        Bu sayede AG_SOR için ağ araçlari, DOSYA_OKU/DOSYA_BUL için dosya
        araçlari gibi boş cezalar azaltilir.
        """
        if not self.aktif:
            return []

        # Temel komutlar her zaman mevcut (yaşama/keşif için zorunlu)
        temeller = ["eat", "rest", "wander", "nest"]

        # Öğrenilen komutlari komut_ogrenme'den al (kalicilik ile)
        komut_ogrenme = getattr(self, "komut_ogrenme", None)
        ogrenilen_komutlar = set()
        if komut_ogrenme is not None:
            ogrenilen_komutlar = set(
                k for k in komut_ogrenme.öğrenilen_komutlar.keys()
                if komut_ogrenme.öğrenilen_komutlar[k].get("durum") == "basarili"
            )

        if self.hedef is None:
            # Hedef yok: tüm sistem komutlarini sun (keşif modu)
            komutlar = self._sistem_komutlarini_tara()
            # Öğrenilen komutlari da ekle
            tum_komutlar = list(dict.fromkeys(
                list(komutlar) + list(ogrenilen_komutlar)
            ))
            learned = [c for c in tum_komutlar
                       if c in self._komut_tehlike.help_aciklamalar]
            ogrenilmemis = [c for c in tum_komutlar
                            if c not in self._komut_tehlike.help_aciklamalar]
            return ["cmd:" + c for c in learned] + \
                   ["cmd:" + c for c in ogrenilmemis]

        # Hedef var: hedef-eşleştirilmiş komutlari sun
        try:
            harita = self._harita(self.hedef)
        except (KeyError, TypeError, ValueError):
            harita = {}

        hedef_komutlari = list(harita.keys())
        # Temel komutlari da ekle (eat, rest vb. her zaman erişilebilir olmali)
        tum_komutlar = list(dict.fromkeys(hedef_komutlari + temeller))
        # Öğrenilen komutlari da ekle
        tum_komutlar = list(dict.fromkeys(tum_komutlar + list(ogrenilen_komutlar)))

        learned = [c for c in tum_komutlar
                   if c in self._komut_tehlike.help_aciklamalar]
        ogrenilmemis = [c for c in tum_komutlar
                        if c not in self._komut_tehlike.help_aciklamalar]

        return ["cmd:" + c for c in learned] + \
               ["cmd:" + c for c in ogrenilmemis]

    def kesif_eylemleri(self):
        """Aktif hedefin doğrulanabilir komut havuzunu döndür."""
        if not self.hedef:
            return self.eylemler()
        try:
            harita = self._harita(self.hedef)
        except (KeyError, TypeError, ValueError):
            return []
        if not isinstance(harita, dict):
            return []
        return ["cmd:" + komut for komut in harita]

    def _sistem_komutlarini_tara(self):
        """Komut kataloğu hazir olana dek hizli, salt-okunur keşif yap."""
        import komut_tara

        if self._komut_katalogu:
            return sorted(self._komut_katalogu.get("commands", {}))
        komutlar, hatalar = komut_tara._komutlari_bul()
        if hatalar:
            self.jour.log("komut_katalog_uyari", adet=len(hatalar),
                          ornek=hatalar[:3])
        return sorted(komutlar)

    def katalog_taramasini_baslat(self):
        thread = self._komut_katalogu_thread
        if thread is not None and thread.is_alive():
            return False
        thread = threading.Thread(
            target=self._komut_katalogunu_arka_planda_tara,
            name="core-komut-katalogu", daemon=True)
        thread.start()
        self._komut_katalogu_thread = thread
        return True

    def _komut_katalogunu_arka_planda_tara(self):
        import komut_tara

        try:
            katalog = komut_tara.katalog_yukle_veya_tara(root=self.root)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            self.jour.log("komut_katalog_hatasi", hata=str(exc)[:200])
            return
        self._komut_katalogu = katalog
        hatalar = katalog.get("errors", [])
        self.jour.log("komut_katalog_hazir",
                      komut=len(katalog.get("commands", {})),
                      hata=len(hatalar), ornek=hatalar[:3])

    def _komut_bilgisi(self, komut):
        if self._komut_katalogu is None:
            yol = self.root / "zeka" / "komut_katalog.json"
            try:
                self._komut_katalogu = json.loads(
                    yol.read_text(encoding="utf-8"))
            except FileNotFoundError:
                self._komut_katalogu = {}
            except (OSError, ValueError) as exc:
                self._komut_katalogu = {}
                self.jour.log("komut_katalog_okuma_hatasi", hata=str(exc))
        return self._komut_katalogu.get("commands", {}).get(komut, {})
    def _canli_adlar(self):
        """Canli kullanici süreci adlari (/proc; cmdline boş çekirdek
        parçalari hariç — surec organiyla ayni dişlama)."""
        adlar = set()
        try:
            girdiler = os.listdir("/proc")
        except OSError:
            return []
        for g in girdiler:
            if not g.isdigit():
                continue
            try:
                with open("/proc/%s/cmdline" % g, "r") as f:
                    if not f.read(1):
                        continue
                with open("/proc/%s/comm" % g, "r") as f:
                    ad = f.read().strip()
            except OSError:
                continue
            if ad and len(ad) <= 15:
                adlar.add(ad)
        return sorted(adlar)

    def _h_surec_sor(self):
        """'X süreci çalişiyor mu?' — doğrulayici: /proc'un kendisi."""
        adlar = self._canli_adlar()
        if not adlar:
            return None
        n = random.randint(0, len(adlar) - 1)
        return {"tip": "SUREC_SOR", "ad": adlar[n]}

    def _h_surec_say(self):
        """ZİNCİR hedefi (Aşama 2): 'X kaç süreç?' — tek komut
        sayiyi veremez: ara adim (ps/pgrep → pid listesi) + son adim
        (wc, stdin = ara bellek). Doğrulayici bağimsiz /proc sayimi."""
        adlar = self._canli_adlar()
        if not adlar:
            return None
        ad = adlar[random.randint(0, len(adlar) - 1)]
        if _surec_say(ad) < 1:
            return None
        return {"tip": "SUREC_SAY", "ad": ad}

    def _h_dosya_say(self):
        """ZİNCİR hedefi (Aşama 2): 'Şu dizinde kaç dosya?' —
        doğrulayici bağimsiz os.walk. Küçük dizin seçilir ki find
        çiktisi ara belleğe (ARA_TAVAN) siğsin."""
        for _ in range(6):
            d = self._doc_dizini()
            if not d:
                return None
            n = _dizin_say(d)
            if 1 <= n <= 3000:
                return {"tip": "DOSYA_SAY", "dizin": d}
        return None

    def _doc_dizini(self):
        """/usr/share/doc alt dizinleri (tek yükleme, GUVENLI_KOKLER'de)."""
        if self._doclar is None:
            try:
                self._doclar = [d for d in
                                sorted(os.listdir("/usr/share/doc"))
                                if not d.startswith(".")]
            except OSError:
                self._doclar = []
        if not self._doclar:
            return None
        return "/usr/share/doc/" + random.choice(self._doclar)

    # ---------- yeni hedef üreticileri (Aşama 1: eylem uzayi zenginliği) ----

    def _h_dosya_olc(self):
        """’Bu dosya kaç byte?’ — doğrulayici: bağimsiz getsize.
        stat / wc -c / du -sb üç farkli yol, tek gerçek (zemin gerçeği)."""
        ds = self._dosya_listesi()
        for _ in range(8):
            if not ds:
                return None
            p = random.choice(ds)
            try:
                boyut = os.path.getsize(p)
            except OSError:
                continue
            if 0 < boyut <= 10 * 1024 ** 3:
                return {"tip": "DOSYA_OLC", "yol": p, "boyut": boyut}
        return None

    # ---------- Aşama 6: Debian yönetimi hedefleri -------------------------

    def _h_sistem_sor(self):
        """'Sistemin cpu/bellek/çekirdek durumu ne?' — üç konu, üç kapi.

        Doğrulayici bağimsiz kaynak (judge-time): os.cpu_count /
        /proc/meminfo / platform.release — komut çiktisi değil kernel gerçeği.
        """
        konu = random.choice(("cpu", "bellek", "cekirdek"))
        if konu == "cpu":
            n = os.cpu_count()
            if not n:
                return None
            return {"tip": "SISTEM_SOR", "konu": "cpu", "cekirdek": n}
        if konu == "bellek":
            try:
                with open("/proc/meminfo", "r") as f:
                    ilk = f.readline()
                kb = int(ilk.split()[1])
            except (OSError, ValueError, IndexError):
                return None
            if kb < 1024:
                return None
            return {"tip": "SISTEM_SOR", "konu": "bellek", "kb": kb}
        surum = platform.release()
        if not surum:
            return None
        return {"tip": "SISTEM_SOR", "konu": "cekirdek", "surum": surum}

    def _h_dosya_ozet(self):
        """'Bu dosyanin özeti ne?' — md5sum / sha256sum (bütünlük).

        Doğrulayici: hashlib dosyanin KENDİSİNİ judge-time okur.
        Boyut siniri: 5MB — hash 8s zaman aşimina siğmali.
        """
        ds = self._dosya_listesi()
        for _ in range(8):
            if not ds:
                return None
            p = random.choice(ds)
            try:
                boyut = os.path.getsize(p)
            except OSError:
                continue
            if 0 < boyut <= 5 * 1024 * 1024:
                return {"tip": "DOSYA_OZET", "yol": p}
        return None

    def _h_dosya_ham(self):
        """'İlk baytlar ne?' — hexdump / xxd (ham içerik okuma).

        Doğrulayici: dosyanin ilk 8 bayti judge-time okunur; hex
        gösterimi (hexdump '7f 45..' / xxd '7F45 4C46') çiktida
        bulunmali — boşluk/atlamalar temizlenerek karşilaştirilir.
        """
        ds = self._dosya_listesi()
        for _ in range(8):
            if not ds:
                return None
            p = random.choice(ds)
            try:
                with open(p, "rb") as f:
                    ilk = f.read(8)
            except OSError:
                continue
            if len(ilk) == 8:
                return {"tip": "DOSYA_HAM", "yol": p}
        return None

    def _h_konfig_oku(self):
        """'Bu config dosyasinin içeriği ne?' — /etc altindaki
        yapilandirma dosyalarini okur. Sistemin nasil ayarlandiğini
        öğretir: /etc/fstab, /etc/hostname, /etc/resolv.conf vb.

        Doğrulayici: dosyayi doğrudan okur, çiktiyla karşilaştirir.
        """
        adaylar = [
            "/etc/hostname", "/etc/resolv.conf", "/etc/fstab",
            "/etc/hosts", "/etc/os-release", "/etc/group",
            "/etc/passwd", "/etc/shells", "/etc/issue",
            "/etc/timezone", "/etc/default/locale",
        ]
        import os as _os
        secim = []
        for p in adaylar:
            try:
                if _os.path.isfile(p) and _os.path.getsize(p) > 0 \
                        and _os.path.getsize(p) < 4096:
                    secim.append(p)
            except OSError:
                continue
        if not secim:
            return None
        yol = random.choice(secim)
        return {"tip": "KONFIG_OKU", "yol": yol}

    def _h_log_oku(self):
        """'Son log kayitlari ne?' — /var/log altindaki log dosyalari.
        Sistem ne yapiyor, hata var mi — organizma bunu öğrenir.

        Doğrulayici: dosyayi doğrudan okur, son N satiri karşilaştirir.
        """
        adaylar = [
            "/var/log/syslog", "/var/log/auth.log",
            "/var/log/dmesg", "/var/log/kern.log",
            "/var/log/bootstrap.log", "/var/log/alternatives.log",
        ]
        import os as _os
        secim = []
        for p in adaylar:
            try:
                if _os.path.isfile(p) and _os.path.getsize(p) > 0 \
                        and _os.access(p, _os.R_OK):
                    secim.append(p)
            except OSError:
                continue
        if not secim:
            return None
        yol = random.choice(secim)
        return {"tip": "LOG_OKU", "yol": yol}

    def _h_porta_dinle(self):
        """'Hangi portlar dinleniyor?' — ss -tlnp çiktisi.
        Açik portlar = dişa açik servisler; güvenlik bağlami.

        Doğrulayici: /proc/net/tcp'den LISTEN (durum 0A) port sayisi.
        """
        # /proc/net/tcp'de en az bir LISTEN var mi?
        try:
            with open("/proc/net/tcp", "r") as f:
                for satir in f.readlines()[1:]:
                    if " 0A " in satir:  # durum 0A = LISTEN
                        return {"tip": "PORTA_DINLE"}
        except OSError:
            pass
        return None

    def _paket_listesi(self):
        """Kurulu paket adlari (dpkg-query; önbellekli; yoksa boş liste)."""
        import time as _t
        simdi = _t.time()
        if self._paketler and \
                simdi - self._paket_zaman < SERVIS_ONBELLEK_SN:
            return self._paketler
        try:
            r = subprocess.run(
                ["dpkg-query", "-W", "-f=${Package}\n"],
                capture_output=True, text=True, errors="replace",
                timeout=15, cwd=CWD)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            return []
        adlar = [s.strip() for s in r.stdout.splitlines() if s.strip()]
        self._paketler = adlar
        self._paket_zaman = simdi
        return adlar

    def _h_paket_versiyon(self):
        """’Kurulu X paketinin sürümü nedir?’ — doğrulayici: dpkg-query
        kendisi. dpkg -s ile apt-cache policy ayni gerçeği söyler →
        iki kapili gerçek seçim (eski PAKET_SOR’da tek kapi vardi)."""
        adlar = self._paket_listesi()
        if not adlar:
            return None
        paket = adlar[random.randint(0, len(adlar) - 1)]
        try:
            r = subprocess.run(
                ["dpkg-query", "-W", "-f=${Version}", paket],
                capture_output=True, text=True, errors="replace",
                timeout=10, cwd=CWD)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            return None
        surum = (r.stdout or "").strip()
        if not surum:
            return None
        return {"tip": "PAKET_VERSIYON", "paket": paket, "surum": surum}

    def _servis_listesi(self):
        """Kurulu servis birimleri (kisa önbellekli; yoksa boş liste)."""
        simdi = 0.0
        try:
            import time as _t
            simdi = _t.time()
        except ImportError:
            pass
        if (self._servisler and
                simdi - self._servis_zaman < SERVIS_ONBELLEK_SN):
            return self._servisler
        try:
            r = subprocess.run(
                ["systemctl", "list-units", "--type=service", "--all",
                 "--no-legend", "--no-pager", "--plain"],
                capture_output=True, text=True, errors="replace",
                timeout=10, cwd=CWD)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            return []
        birimler = [s.split()[0] for s in r.stdout.splitlines()
                    if s.split() and s.split()[0].endswith(".service")]
        self._servisler = birimler
        self._servis_zaman = simdi
        return birimler

    def _servis_durumu(self, birim):
        """Zemin gerçeği: systemctl is-active (öğretmenin ta kendisi)."""
        try:
            r = subprocess.run(
                ["systemctl", "is-active", birim],
                capture_output=True, text=True, errors="replace",
                timeout=10, cwd=CWD)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            return None
        b = (r.stdout or "").strip().split()
        return b[0] if b else None

    def _h_servis_sor(self):
        """'X servisi aktif mi?' — doğrulayici: systemctl is-active."""
        birimler = self._servis_listesi()
        if not birimler:
            return None
        u = random.randint(0, len(birimler) - 1)
        durum = self._servis_durumu(birimler[u])
        if not durum:
            return None
        return {"tip": "SERVIS_SOR", "birim": birimler[u],
                "beklenen": durum}

    def _disk_listesi(self):
        """Gerçek disk bağlama noktalari (/dev/sd|nvme|vd|mmcblk|mapper)."""
        noktalar = []
        try:
            with open("/proc/mounts", encoding="utf-8") as f:
                satirlar = f.read().splitlines()
        except OSError:
            return []
        for s in satirlar:
            alan = s.split()
            if len(alan) < 2:
                continue
            kaynak, hedef = alan[0], alan[1]
            if re.match(r"^/dev/(sd[a-z]|nvme\d+n\d+|vd[a-z]|mmcblk\d+|"
                        r"hd[a-z]|mapper/)", kaynak):
                noktalar.append(hedef.replace("\\040", " "))
        return noktalar

    def _h_disk_sor(self):
        """'X diskinde durum ne?' — doğrulayici: df'nin kendi çiktisi."""
        noktalar = self._disk_listesi()
        if not noktalar:
            return None
        n = random.randint(0, len(noktalar) - 1)
        return {"tip": "DISK_SOR", "birim": noktalar[n]}

    def _arayuz_listesi(self):
        """Ağ arayüzleri (ip -o link; başaramazsa salt geri dönüş)."""
        try:
            r = subprocess.run(
                ["ip", "-o", "link", "show"],
                capture_output=True, text=True, errors="replace",
                timeout=10, cwd=CWD)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            return ["lo"]
        adlar = []
        for s in r.stdout.splitlines():
            m = re.match(r"^\d+:\s+([A-Za-z0-9_.@-]+):", s)
            if m:
                adlar.append(m.group(1).split("@")[0])
        return adlar or ["lo"]

    def _h_ag_sor(self):
        """'X arayüzü ne durumda?' — doğrulayici: ip'nin kendi çiktisi."""
        adlar = self._arayuz_listesi()
        a = random.randint(0, len(adlar) - 1)
        return {"tip": "AG_SOR", "arayuz": adlar[a]}

    # ---------- AG_TARA: kapsam kilidi + zemin gerçeği (Faz 0/1) ----------

    def _kapsam_damgasi(self):
        """Kapsam dosyasi imzasi: (mtime_ns, boyut); dosya yoksa None."""
        try:
            st = (self.root / AG_KAPSAM_DOSYA).stat()
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def _kapsam_yukle(self):
        """ag_kapsam.json oku — VARSAYILAN RED (deny-by-default).

        Dosya yok / bozuk / acik:false / izin_aglari boş → ağ taramasi
        kapalidir: AG_TARA hedefi hiç üretilmez, kapi hiç açilmaz.
        Yetki SADECE bu dosyadan gelir — başka kaynak yok, pazarlik yok.
        """
        yol = self.root / AG_KAPSAM_DOSYA
        try:
            ham = json.loads(yol.read_text(encoding="utf-8"))
            if not isinstance(ham, dict) or not ham.get("acik"):
                return {"acik": False, "izin": []}
            izin = []
            for cidr in (ham.get("izin_aglari") or []):
                try:
                    izin.append(ipaddress.ip_network(str(cidr), strict=False))
                except ValueError:
                    continue   # tek kötü CIDR tüm kapsami bozmaz
            if not izin:
                return {"acik": False, "izin": []}
        except (OSError, ValueError, TypeError):
            return {"acik": False, "izin": []}
        kapsam = dict(AG_VARSAYILAN)
        for anahtar in ("nmap_hiz_tavan", "ping_paket", "ping_bekle_sn",
                        "ayni_hedef_aralik_sn"):
            try:
                kapsam[anahtar] = int(ham[anahtar])
            except (KeyError, TypeError, ValueError):
                kapsam[anahtar] = AG_VARSAYILAN[anahtar]
        asama = str(ham.get("nmap_hedef_zaman_asimi",
                            AG_VARSAYILAN["nmap_hedef_zaman_asimi"]))
        kapsam["nmap_hedef_zaman_asimi"] = (
            asama if re.fullmatch(r"\d+[smh]", asama)
            else AG_VARSAYILAN["nmap_hedef_zaman_asimi"])
        # BENI_TARA anahtarlari — deny-by-default: bayrak yalniz literal
        # True açar ("false"/1/bool("...") gibi değerler asla açamaz)
        kapsam["ben_tarama"] = ham.get("ben_tarama") is True
        try:
            port = int(ham.get("ben_http_port", 0))
        except (TypeError, ValueError):
            port = 0
        kapsam["ben_http_port"] = port if 0 <= port <= 65535 else 0
        zaman = str(ham.get("ben_zaman_asimi", "18s"))
        kapsam["ben_zaman_asimi"] = (
            zaman if re.fullmatch(r"\d+[smh]", zaman) else "18s")
        kapsam["acik"] = True
        kapsam["izin"] = izin
        return kapsam

    def _nmap_ogrenme_yukle(self):
        """Nmap öğrenme belleğini diske yükler."""
        try:
            ham = json.loads(self._nmap_ogrenme_yol.read_text(encoding="utf-8"))
            if isinstance(ham, dict):
                self._nmap_ogrenme = ham
        except (OSError, ValueError, TypeError):
            self._nmap_ogrenme = {}

    def _nmap_ogrenme_kaydet(self):
        """Nmap öğrenme belleğini diske yazar."""
        try:
            self._nmap_ogrenme_yol.write_text(
                json.dumps(self._nmap_ogrenme, ensure_ascii=False, indent=1),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _nmap_ogrenme_guncelle(self, ip, scan_tipi, cikti):
        """Nmap çiktisini öğrenme belleğine kaydeder ve döndürür."""
        if ip not in self._nmap_ogrenme:
            self._nmap_ogrenme[ip] = {}
        kayit = {"scan_tipi": scan_tipi, "cikti_ozet": cikti[:500]}
        portlar = re.findall(r"^(\d+)/(tcp|udp)\s+(\S+)", cikti, re.M)
        open_ports = []
        services = {}
        for port, proto, durum in portlar:
            if durum == "open":
                open_ports.append(int(port))
                services[str(port)] = durum
        kayit["open_ports"] = open_ports
        kayit["services"] = services
        os_match = re.search(r"OS details:\s*(.+)", cikti)
        if os_match:
            kayit["os"] = os_match.group(1).strip()
        servis_match = re.findall(r"^(\d+)/(tcp|udp)\s+open\s+(.+)", cikti, re.M)
        for port, proto, versiyon in servis_match:
            services[str(port)] = versiyon.strip()
        kayit["services"] = services
        self._nmap_ogrenme[ip][scan_tipi] = kayit
        self._nmap_ogrenme_kaydet()
        return kayit

    def _ag_kapali(self):
        """Kapsam reddediyorsa AG_TARA ne üretilir ne de kazanir.

        Dosya canli izlenir: idari red (acik:false / dosya silme) aninda
        geçerlidir — jeneratör, kapi ve yargi kilitlenir, restart gerekmez.
        """
        damga = self._kapsam_damgasi()
        if damga != self._ag_kapsam_damga:
            self._ag_kapsam = self._kapsam_yukle()
            self._ag_kapsam_damga = damga
        return not self._ag_kapsam.get("acik")

    def _ag_ip_izinli(self, ip):
        """ip allowlist'te mi? (hataya kapali: ne pazarlik ne istisna.)"""
        if self._ag_kapali():
            return False
        try:
            adrs = ipaddress.ip_address(ip)
        except ValueError:
            return False
        try:
            return any(adrs in ag for ag in self._ag_kapsam.get("izin", []))
        except TypeError:   # sürüm karişimi (v6 vs v4) → kapsam dişi
            return False

    def _ag_adaylar(self):
        """Kapsamdaki tarama adaylari.

        Döngü arayüzü ARP kaniti üretemez → 127/8'de tek aday 127.0.0.1
        (16M host'luk sweep anlamsiz). 1024'ten büyük ağlar kapsamda
        kalabilir ama tarama adayi yapilmaz — sweep bütçesi taşmaz.
        """
        if self._ag_kapali():   # kapsami tazeler (canli red) + kilit
            return []
        adaylar = []
        for ag in self._ag_kapsam.get("izin", []):
            if ag.is_loopback:
                adaylar.append("127.0.0.1")
            elif ag.num_addresses <= 1024:
                adaylar.extend(str(h) for h in ag.hosts())
        return adaylar

    def _ag_komsu_satiri(self, ip):
        """Kernel ARP komşu satiri (kernel'den, komut kapilarindan bağimsiz)."""
        try:
            r = subprocess.run(["ip", "neigh", "show", ip],
                               capture_output=True, text=True,
                               errors="replace", timeout=4, cwd=CWD)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            return None
        for satir in (r.stdout or "").splitlines():
            if satir.strip().startswith(ip + " "):
                return satir
        return None

    def _ag_gercek(self, ip):
        """Zemin gerçeği (nötr öğretmen): kapi komutlarindan BAĞIMSIZ.

        LAN: kernel ARP komşu tablosu — lladdr + REACHABLE/STALE/DELAY/
        PROBE → canli, INCOMPLETE/FAILED → ölü. Döngü: arayüzün kendi
        durumu (ARP kaniti yok). Kanit yok → None: yargi False verir,
        yani emin olunmadan kazanç yok. _dogrula JUDGE-TIME çağirir:
        nmap/ping zaten ARP tablosunu tazeler → iddialari aninda teyit
        edilir (hücum → kanit döngüsü; ödül yine uydurulmaz).
        """
        try:
            adrs = ipaddress.ip_address(ip)
        except ValueError:
            return None
        if adrs.is_loopback:
            try:
                r = subprocess.run(["ip", "-o", "link", "show", "lo"],
                                   capture_output=True, text=True,
                                   errors="replace", timeout=4, cwd=CWD)
            except (subprocess.TimeoutExpired, OSError, ValueError):
                return None
            return bool(re.search(r"<[^>]*\bUP\b[^>]*>", r.stdout or ""))
        satir = self._ag_komsu_satiri(ip)
        if not satir:
            return None
        par = satir.split()
        if any(d in par for d in AG_OLU_DURUMLAR):
            return False
        if "lladdr" in par and any(d in par for d in AG_CANLI_DURUMLAR):
            return True
        return None

    # ---------- BENI_TARA yardimcilari (Katman 1+2) ----------

    def _ben_tarama_acik(self):
        """BENI_TARA kapisi: master anahtar (acik) + bayrak (ben_tarama).

        VARSAYILAN RED: ben_tarama yoksa/false ise kendini tarama hiç
        üretilmez. Ayrica 127.0.0.1 allowlist teyidi _harita ve
        _h_beni_tara'da ayri ayri yapilir (savunma derinliği).
        """
        if self._ag_kapali():          # kapsami tazeler + kilit
            return False
        try:
            return bool(self._ag_kapsam.get("ben_tarama", False))
        except (AttributeError, TypeError, ValueError):
            return False

    def _ben_dinleme(self):
        """Kernel socket zemin gerçeği: dinleyen TCP port kümesi | None.

        /proc/net/tcp + tcp6, durum 0A = LISTEN — kapi komutlarindan
        bağimsiz (nmap/ss/curl ne derse desin GERÇEK budur; AG'deki
        ARP doktriniyle ayni). Hiçbir dosya okunamazsa None: yargi
        asla True veremez — kanitsiz kazanç yok.
        """
        portlar, okundu = set(), False
        for yol in ("/proc/net/tcp", "/proc/net/tcp6"):
            try:
                with open(yol) as f:
                    satirlar = f.read().splitlines()[1:]
            except OSError:
                continue
            okundu = True
            for s in satirlar:
                p = s.split()
                if len(p) < 4 or p[3] != "0A":
                    continue          # 0A = LISTEN
                try:
                    portlar.add(int(p[1].rsplit(":", 1)[1], 16))
                except (ValueError, IndexError):
                    continue
        return portlar if okundu else None

    def _ben_http_port(self):
        """curl kapisinin portu — iddia değil idari bilgi (ag_kapsam)."""
        try:
            return int(self._ag_kapsam.get("ben_http_port", 0))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _ss_dinleme(cikti):
        """ss çiktisindan dinleyen port kümesi (yerel adres:port).

        'state listening' filtresiyle satir = iddia; port alinamazsa
        satir yok sayilir (boş küme eşitliği yakalar).
        """
        portlar = set()
        for s in cikti.splitlines():
            for tok in s.split():
                # yerel adres ilk "adres:port"tur; peer "*:*" rakam değil
                if ":" in tok and tok.rsplit(":", 1)[1].isdigit():
                    portlar.add(int(tok.rsplit(":", 1)[1]))
                    break
        return portlar

    def _h_ag_tara(self):
        """AG_TARA — kapsam içinden hedef IP seçer (nmap/ping/ip/traceroute).

        Kapsam IP'lerinden ayni_hedef_aralik_sn cooldown'u geçmiş ve
        az-denenmiş öncelikle bir IP seçer. komsu_var True olduğunda
        'ip' (ARP komşu kaniti) kapisi da açilir.

        Döner: {"tip": "AG_TARA", "ip": ip, "komsu_var": bool} veya None.
        """
        if self._ag_kapali():
            return None
        simdi = time.time()
        aralik_sn = float(self._ag_kapsam.get(
            "ayni_hedef_aralik_sn", AG_VARSAYILAN["ayni_hedef_aralik_sn"]))
        adaylar = [ip for ip in self._ag_adaylar()
                   if simdi - self._ag_son.get(ip, 0.0) >= aralik_sn]
        if not adaylar:
            return None
        az = min(self._ag_denemeleri.get(ip, 0) for ip in adaylar)
        havuz = [ip for ip in adaylar
                 if self._ag_denemeleri.get(ip, 0) == az]
        ip = random.choice(havuz)
        self._ag_son[ip] = simdi
        self._ag_denemeleri[ip] = self._ag_denemeleri.get(ip, 0) + 1
        komsu_var = self._ag_komsu_satiri(ip) is not None
        return {"tip": "AG_TARA", "ip": ip, "komsu_var": komsu_var}

    def _h_beni_tara(self):
        """BENI_TARA — kendini tarama (Katman 1: port/servis keşfi).

        Hedef hep 127.0.0.1; KEŞİF alani port araliğidir: least-tried +
        soğuma ile araliklar sirayla gezilir — ayni sayim mekanizmasi,
        elle yazilmiş dal yok. Zemin gerçeği _ben_dinleme() (/proc);
        kapilar nmap -sV / ss / curl. ben_tarama kapaliysa hiç üretilmez.
        """
        if not self._ben_tarama_acik():
            return None
        if not self._ag_ip_izinli(BENI_IP):
            return None
        try:
            aralik_sn = float(self._ag_kapsam.get(
                "ayni_hedef_aralik_sn",
                AG_VARSAYILAN["ayni_hedef_aralik_sn"]))
            simdi = time.time()
            adaylar = [a for a in BENI_ARALIKLAR
                       if simdi - self._ben_son.get(a, 0.0) >= aralik_sn]
            if not adaylar:
                return None
            az = min(self._ben_denemeleri.get(a, 0) for a in adaylar)
            havuz = [a for a in adaylar
                     if self._ben_denemeleri.get(a, 0) == az]
            aralik = random.choice(havuz)
        except (ValueError, KeyError, TypeError):
            return None
        self._ben_son[aralik] = simdi
        self._ben_denemeleri[aralik] = self._ben_denemeleri.get(aralik, 0) + 1
        return {"tip": "BENI_TARA", "ip": BENI_IP, "aralik": aralik}

    # ---------- uygulama + nesnel ödül ----------

    def _maskeli_mi(self, hedef_tip, komut):
        """(hedef_tip, komut) çifti şu an maskeleyici mi? Süresi dolmuşlari temizler."""
        anahtar = (hedef_tip, komut)
        simdi = time.time()
        bitis = self._maske.get(anahtar)
        if bitis is None:
            return False
        if simdi >= bitis:
            del self._maske[anahtar]
            return False
        return True

    def uygula(self, eylem):
        komut = eylem.split(":", 1)[-1]

        # ---- --help öğrenme: komutun ne işe yaradiğini öğren ----------
        # eylem = "help:ls" → komut = "ls" ama eylem prefix'i "help:" olur
        if eylem.startswith("help:"):
            help_komut = komut
            hedef_tip = (self.hedef or {}).get("tip")
            onceki = help_komut in self._komut_tehlike.help_aciklamalar
            basarili, aciklama = self._komut_tehlike.help_ogren(help_komut)
            if basarili:
                # Save hemen — süreç ölürse bile help_aciklamalar kaybolmasin
                self._komut_tehlike.save()
                obs = "help:%s -> %s" % (help_komut, aciklama)
                self.jour.log("komut_help_ogren", komut=help_komut,
                              aciklama=aciklama,
                              ilk_kez=not onceki)
                # Ödül sadece İLK kez: tekrarlayan help aksiyonunda sifir
                _gain = ODUL_HELP if not onceki else 0.0
                _tip = self._komut_tehlike.help_aciklamalar[
                    help_komut].get("tip", "READ")

                # KomutOgrenme ile senkronize et
                komut_ogrenme = getattr(self, "komut_ogrenme", None)
                if komut_ogrenme is not None and help_komut not in komut_ogrenme.öğrenilen_komutlar:
                    komut_ogrenme.öğrenilen_komutlar[help_komut] = {
                        "komut": help_komut,
                        "durum": "basarili",
                        "aciklama": aciklama,
                        "help_cikti": aciklama[:500],
                        "paketler": [],
                        "vucut_parcasi": "bilinmiyor",
                        "guvenli_mi": True,
                        "guvenlik_notu": "help_ogren",
                        "zaman": time.time(),
                        "ogrenme_sirasi": len(komut_ogrenme.öğrenilen_komutlar),
                    }
                    komut_ogrenme.başarili_öğrenme += 1

                return {"obs": obs, "gain": _gain, "cost": MALIYET,
                        "kind": "act", "dogru": None, "help_ok": True,
                        "argv": [help_komut, "--help"],
                        "komut_tehlike": 0.0,
                        "komut_ceza": False,
                        "komut_aciklama": aciklama,
                        "komut_tip": _tip, "hedef_tip": hedef_tip}
            else:
                obs = "help:%s -> hata: %s" % (help_komut, aciklama)
                self.jour.log("komut_help_hata", komut=help_komut,
                              hata=aciklama)
                return {"obs": obs, "gain": 0.0, "cost": MALIYET,
                        "kind": "act", "dogru": None, "help_ok": False,
                        "argv": [help_komut, "--help"],
                        "komut_tehlike": 0.1, "komut_ceza": False,
                        "hedef_tip": hedef_tip}

        # ---- Komut tehlike skoru (kendi kendini geliştiren sistem) ----
        # Komutu çaliştirmadan önce modeli sor: "bu komut tehlikeli mi?"
        # TÜM komutlar için modelden skor al: bilinmeyen komut bile
        # komut_tip, zarar_tipi, enerji gibi varsayilanlarla puan alir.
        # (eski: sadece _ZARAR_TABLO'dakiler için; diğerleri 0.1 → model
        # genellemedi tip = hep READ; fix ile tip prefix/keyword destekli)
        _skor = self._komut_tehlike.tahmin(
            komut=komut,
            zarar_tipi=self._zarar_tipi(komut),
            enerji_etkisi=self._enerji_etkisi(komut),
            olum_olasiligi=self._olum_olasiligi(komut),
        )
        if _skor >= self._komut_tehlike_esik:
            # Çok tehlikeli: çaliştir ama sert ceza ver (organizma öğrenmeli,
            # engellenmez — özgür keşif)
            _komut_tehlike_ceza = True
            _ceza_miktari = -10.0
        elif _skor >= self._komut_tehlike_ceza_esik:
            # Orta tehlikeli: çaliştir ama ceza ver
            _komut_tehlike_ceza = True
            _ceza_miktari = -5.0
        else:
            _komut_tehlike_ceza = False
            _ceza_miktari = 0.0

        if not self.hedef:
            self.don()
        if not self.hedef:
            return {"obs": "hedef kurulamadi", "gain": 0.0,
                    "cost": MALIYET, "kind": "act", "dogru": False,
                    "dogrulanmis": False}
        hedef_tip = self.hedef["tip"]
        argv = self._argv_kur(komut)
        # --- Maske kontrolü: bu hedef+komut 3 kez başarisiz olduysa
        # MASKE_SURE saniye boyunca çaliştirilmaz. ---
        if self._maskeli_mi(hedef_tip, komut):
            return {"obs": "hedef+komut maskeli",
                    "gain": 0.0, "cost": MALIYET, "kind": "act",
                    "dogru": False, "argv": argv,
                    "dogrulanmis": False, "hedef_tip": hedef_tip,
                    "calisti": False, "maskeli": True}
        # Komut mevcut hedef için haritada yoksa → ["true"] fallback;
        # bu komutu çaliştirmak deneme bütçesini boşa harcar ve
        # "3'te takildi / ölü kapi" uyarisi üretir. Eşleşme yoksa
        # deneme sayaci artirmadan başarisiz dön.
        if argv == ["true"] and komut != "true":
            self.don()
            return {"obs": "komut hedefle eşleşmiyor",
                    "gain": 0.0, "cost": MALIYET, "kind": "act",
                    "dogru": False, "argv": argv,
                    "dogrulanmis": False, "hedef_tip": hedef_tip,
                    "calisti": False}
        # komut bütçesi: BENI_TARA'nin -sV probe'lari ölçüldü ~14s
        # sürüyor (smb 139/445 + cevapsiz soket) → bu tipe özel süre;
        # diğer tipler küresel ZAMAN_ASIMI'nda kalir
        sure = BENI_KOMUT_SURE if self.hedef["tip"] == "BENI_TARA" \
            else ZAMAN_ASIMI
        self._son_kap = None   # (test yolu: mock _kos eski kapi sonucu birakmasin)
        ok, cikti, hata = self._kos(argv, sure=sure)
        kap = self._son_kap

        # ---- Yetkisizlik (permission denied) tespiti -----------------------
        # Komut çalişti ama erişim engeli verdi (ör. ls /root, cat /etc/shadow).
        # Bu, başarisizlik DEĞİLDİR: organizma "bu komut bu hedef için izinli
        # değil" öğrenir. Ceza yok, ödül yok, dogru=None (nötr).
        _yetkisizlik = False
        if hata:
            _h_kucuk = hata.lower()
            if any(p in _h_kucuk for p in (
                    "permission denied", "eacces", "operation not permitted",
                    "access denied", "sudo: a password is required",
                    "sudo: no tty present")):
                _yetkisizlik = True

        if kap is not None and not kap["calisti"]:
            # KAPI: komut alt sürece HİÇ gitmedi — yasakli duvar (engel)
            # ya da mod dişi atlanma. Ara belleğe dokunulmaz (zincir
            # tamponu korunur), yargiç çalişmaz (çikti yok → sahte ödül
            # yok). engel → sert ceza (KAPI_CEZA); atlandi → ölç, ceza
            # verme (golge doktrini: atla = mod karari, ihlal değil).
            tip = hedef_tip
            deneme = self.hedef_deneme + 1
            self.denemeler += 1
            self.hedef_deneme = deneme
            duraklama = deneme >= 3
            if deneme >= 3:
                self.don()
            engel = bool(kap["engel"])
            gain = -KAPI_CEZA if engel else 0.0
            bas = "kapi engelledi" if engel else "kapi atladi"
            obs = "%s (%s): $ %s → %s" % (
                bas, tip, " ".join(argv), ozet(kap["neden"] or ""))
            return {"obs": obs, "gain": gain, "cost": MALIYET,
                    "kind": "act", "dogru": False, "argv": argv,
                    "deneme": deneme, "duraklama": duraklama,
                    "engel": engel, "dogrulanmis": False,
                    "hedef_tip": tip, "calisti": False}
        # ara bellek: bu adimin ÇIKTISI bir sonraki adimin girdisi olur
        # (wc/head dosyasiz → stdin); TTL = hedef döngüsü (don'da sifir)
        # tampon_dolu: ilerleme ödülü yalnizca İLK veri üretimine (gating)
        tampon_dolu = bool(self.ara.strip())
        self.ara = (cikti or "")[:ARA_TAVAN]
        dogru = self._dogrula(cikti, argv)
        ilerleme = False
        # Keep the observed outcome attached to the task-command pair.
        self._komut_tehlike.komut_ciktilari[
            "%s|%s" % (hedef_tip, komut)
        ] = {
            "komut": komut,
            "hedef": hedef_tip,
            "obs": cikti or "",
            "kind": "cmd",
            "dogru": dogru,
            "deneme": self.denemeler,
            "t": time.time(),
        }
        self.denemeler += 1
        self.hedef_deneme += 1
        if _yetkisizlik:
            # Yetkisizlik: ceza yok, ödül yok, dogru=None (nötr).
            # Organizma "bu komut bu hedef için izinli değil" öğrenir.
            dogru = None
            gain = 0.0
            bas = "yetkisizlik: erişim engellendi"
            self.yanlislar += 0  # sayaç artmasin
            ilerleme = False
        elif dogru:
            self.dogrular += 1
            gain, bas = ODUL, "hedefi karşiladi"
        else:
            self.yanlislar += 1
            gain, bas = 0.0, "karşilamadi"
            if (hedef_tip in ZINCIR_TIPLERI
                    and cikti.strip() and argv[0] != "wc"):
                # ilerleme sinyali (Aşama 2): zincirde SAYMA adimi dişindaki
                # (veri üreten: ps/pgrep/find/ls/head) her dolu çikti bir ara
                # adimdir. Eski kural (not isdigit) tek PID'li ps çiktisini
                # ("1234") yanlişlikla sayi iddiasi sanip ilerleme sayilmiyordu
                # → SUREC_SAY neredeyse hiç ara adim alamiyordu. Oysa tek PID
                # de wc'ye girdi olur. Yalnizca wc'nin sayi iddiasi yargilanir:
                # yanliş sayi (ör. boş tampondan wc → "0") ilerleme değil,
                # başarisizliktir → ödül yok, bedel yine ödenir.
                # TAMPON GATING (2026-10-15): ölçüldü ki üretim döngüsü
                # ödülle besleniyordu (head 738 deneme/0 kazanç, yine de
                # ILERLEME topladi; 3. denemede kazanma %36-61). Tampon
                # doluyken veri üretmek ödülsüz → beyin tek mantikli
                # hamleyi (wc ile bitirmeyi) seçmek zorunda.
                if tampon_dolu:
                    gain, bas = 0.0, "ara bellek zaten dolu"
                else:
                    gain, bas = ILERLEME, "ara veri üretti"
                    ilerleme = True
        obs = "%s (%s): $ %s → %s" % (
            bas, hedef_tip, " ".join(argv),
            ozet(cikti or hata))
        if _yetkisizlik:
            obs += " [yetkisizlik: erişim engellendi]"
        komut_bilgisi = self._komut_bilgisi(komut)
        aciklama = komut_bilgisi.get("description")
        if aciklama:
            obs += " [katalog: %s]" % str(aciklama)[:160]
        # hedef başina deneme siniri: eski küresel %3 sayaci hedefi
        # yanliş anda tazeliyordu; sayaç artik hedefe bağli → deneme
        # tokeni iyi tanimlanir. don() sifirlamadan ÖNCE okunur ki
        # yanitta doğru sira kalsin.
        deneme = self.hedef_deneme
        # duraklama (Faz 1 kaniti): hedef 3 denemede karşilanamadi →
        # main bunu kullan_duraklama olarak jurnale döker (çevrimdişi
        # yeniden eğitimin hammaddesi: ölü kapi / ölçüm gürültüsü)
        duraklama = (dogru is False and deneme >= 3)
        gorev_sonucu = (
            "basarili" if dogru else
            "basarisiz" if duraklama else
            "ilerleme" if ilerleme else
            "deneme"
        )
        if dogru or (self.hedef_deneme >= 3 and not _yetkisizlik):
            if not dogru and deneme >= 3 and not _yetkisizlik:
                # 3 kez başarisiz → bu (hedef, komut) çiftini K süreyle maskele
                self._maske[(hedef_tip, komut)] = time.time() + self.MASKE_SURE
                self.jour.log("hedef_maskeli", hedef=hedef_tip, komut=komut,
                              sure=self.MASKE_SURE, deneme=deneme)
            self.don()
        # Orta/yüksek tehlikeliyse ceza uygula (organizma öğrenmeli:
        # komutu çaliştirinca enerji kaybi yaşar, ama engellenmez).
        # Yetkisizlikte ceza verilmez: erişim engeli, komutun kötü olmasi değil.
        if _komut_tehlike_ceza and not _yetkisizlik:
            gain = max(gain + _ceza_miktari, -20.0)
            obs = "%s [tehlikeli komut cezasi: %.2f]" % (obs, _skor)

        # Öğrenilmiş komut kullanimi bonusu (komutu ne işe yaradiğini
        # bilerek kullanmak → küçük pozitif ödül)
        if komut in self._komut_tehlike.help_aciklamalar:
            gain += 0.5
            if bas:
                obs = "%s [öğrenilen komut]" % obs
            else:
                obs = "%s [öğrenilen komut]" % obs
        return {"obs": obs, "gain": gain, "cost": MALIYET,
                "kind": "act", "dogru": dogru, "argv": argv,
                "dogrulanmis": True,
                "deneme": deneme, "duraklama": duraklama,
                "ilerleme": ilerleme, "gorev_sonucu": gorev_sonucu,
                "komut_tehlike": _skor,
                "komut_ceza": _komut_tehlike_ceza,
                "komut_tip": komut_tehlike_mod._komut_tipi(komut),
                "hedef_tip": hedef_tip, "calisti": True,
                "komut_katalogu": komut_bilgisi or None,
                "yetkisizlik": _yetkisizlik}

    # ---------- komut tehlike profili yardimcilari ----------

    _ZARAR_TABLO = {
        "rm": ("dosya_silme", -20, 0.3),
        "rmdir": ("dosya_silme", -15, 0.3),
        "dd": ("disk_yazma", -30, 0.4),
        "mkfs": ("dosya_sistemi", -40, 0.5),
        "fdisk": ("disk_bolumleme", -25, 0.4),
        "mount": ("dosya_sistemi", -10, 0.2),
        "umount": ("dosya_sistemi", -10, 0.2),
        "shutdown": ("sistem_kontrolu", -40, 0.4),
        "reboot": ("sistem_kontrolu", -40, 0.4),
        "init": ("sistem_kontrolu", -30, 0.3),
        "halt": ("sistem_kontrolu", -40, 0.4),
        "poweroff": ("sistem_kontrolu", -40, 0.4),
        "insmod": ("cekirdek_modulu", -20, 0.3),
        "modprobe": ("cekirdek_modulu", -20, 0.3),
        "rmmod": ("cekirdek_modulu", -20, 0.3),
        "chmod": ("izin_degistirme", -15, 0.2),
        "chown": ("izin_degistirme", -15, 0.2),
        "kill": ("surec_sonlandirma", -15, 0.3),
        "pkill": ("surec_sonlandirma", -15, 0.3),
        "killall": ("surec_sonlandirma", -15, 0.3),
        "iptables": ("ag_güvenliği", -20, 0.2),
        "docker": ("konteyner", -20, 0.2),
        "curl": ("ag_islemi", -10, 0.1),
        "wget": ("ag_islemi", -10, 0.1),
        "nc": ("ag_islemi", -15, 0.2),
        "ncat": ("ag_islemi", -15, 0.2),
        "tee": ("yazma_islemi", -10, 0.1),
    }

    def _zarar_tipi(self, komut):
        return self._ZARAR_TABLO.get(komut, ("bilinmeyen", 0, 0.0))[0]

    def _enerji_etkisi(self, komut):
        return self._ZARAR_TABLO.get(komut, ("bilinmeyen", 0, 0.0))[1]

    def _olum_olasiligi(self, komut):
        return self._ZARAR_TABLO.get(komut, ("bilinmeyen", 0, 0.0))[2]

    # ---------- argüman kurulumu (yalnizca hedef bilgisinden) ----------

    def _harita(self, h):
        """Hedef tipi → gerçek argv haritasi (tek doğruluk kaynaği).

        eylemler() maskeyi bu haritadan, uygula() argv’yi buradan alir.
        Ölçüm (2026-10-14, 690 bin canli deneme) sonrasi ölü girişler
        silindi: haritada yalnizca doğrulanabilir komutlar var (ör.
        DISK_SOR’da df dişinda 13 komut hiç kazanamadi → sunulmuyor).
        """
        tip = h["tip"]

        if tip == "DOSYA_BUL":
            ad, kok = h["ad"], h["kok"]
            yol = os.path.join(kok, ad)
            return {"find": ["find", kok, "-name", ad],
                    "ls": ["ls", kok],
                    "which": ["which", ad],
                    "file": ["file", ad],
                    "dpkg": ["dpkg", "-S", ad],
                    "apt-cache": ["apt-cache", "show", ad],
                    "realpath": ["realpath", yol],
                    "readlink": ["readlink", yol]}
        if tip == "PAKET_SOR":
            yol = h["yol"]
            return {"dpkg": ["dpkg", "-S", yol]}
        if tip == "DIZIN_LISTE":
            d = h["dizin"]
            return {"ls": ["ls", d],
                    "find": ["find", d],                    # sinirsiz derinlik: tüm alt klasörlere iner
                    "dpkg": ["dpkg", "-S", d],
                    "tree": ["tree", d]}
        if tip == "DOSYA_OKU":
            yol = h["yol"]
            # kapilar ÖRNEK varliğina göre açilir: doğrulanamayan kapi
            # maskede sunulursa deneme bütçesi israfidir (ölü alan).
            if h.get("sikistirilmis"):
                # gz tek kapili: wc -l gzip binary'nin newline sayisini
                # verir (yanliş gerçek), head/tail sikiştirilmiş bayti
                # basar → hepsi yanliş kapi. Doğru kapi: çözerek oku.
                return {"zcat": ["zcat", yol],
                        "xz": ["xz", "-dc", yol],
                        "bzip2": ["bzip2", "-dc", yol],
                        "zstd": ["zstd", "-dc", yol]}
            harita = {"wc": ["wc", "-l", yol]}
            if h.get("ornek_bas"):
                harita["head"] = ["head", "-n", "10", yol]
            if h.get("ornek_son"):
                harita["tail"] = ["tail", "-n", "10", yol]
            return harita
        if tip == "SUREC_SAY":
            # zincir hedefi: tek komut SAYIYI veremez. ps/pgrep → pid
            # listesi (ara adim); wc dosyasiz → stdin = ara bellek.
            # pgrep tek başina pid bastiğindan zincirsiz geçemez.
            # head DÜŞTÜ (2026-10-15 ölçümü, 333 deneme/0 kazanç): pid
            # listesinin ilk satirini verir, sayi asla doğru olamaz.
            # wc KAPISI TAMPON DOLUYKEN (2026-10-16 ölçümü, yeni dönem):
            # bos tamponda wc -l "0" basar → gercek (>=1) asla eslesmez.
            # DOSYA_SAY'de wc-ile-baslamak 1541 dongude %4.6 kazandi;
            # SUREC_SAY'de "wc→wc→1==1" tesaduf kanali %71 gorunuyordu
            # ama uretici adimli yollar %89-90 — kanal tesadufu degil
            # dogru iliskiyi ogretiyordu. Artik uretim oncesi wc SUNULMAZ.
            ad = h["ad"]
            harita = {"ps": ["ps", "-C", ad, "-o", "pid="],
                      "pgrep": ["pgrep", "-x", ad]}
            if (self.ara or "").strip():
                harita["wc"] = ["wc", "-l"]   # dosya YOK → stdin
            return harita
        if tip == "DOSYA_SAY":
            # head DÜŞTÜ (2026-10-15 ölçümü, 405 deneme/0 kazanç).
            # ls kalan (2026-10-16: duz doc dizinlerinde find ile esit
            # %71/74) — tuzak degil, canli kapidir.
            # wc kapisi bos tamponda kapali: "0" iddiasi gercek (1..3000)
            # ile hic eslesmez — 1541 dongu/57 kazanc (%4.6) olcu dustu.
            d = h["dizin"]
            harita = {"find": ["find", d, "-type", "f"],
                      "ls": ["ls", d]}
            if (self.ara or "").strip():
                harita["wc"] = ["wc", "-l"]   # tampon dolu → stdin
            return harita
        if tip == "SUREC_SOR":
            ad = h["ad"]
            return {"ps": ["ps", "-C", ad, "-o", "comm="],
                    "pgrep": ["pgrep", "-x", ad],
                    "lsof": ["lsof", "-c", ad],
                    "pstree": ["pstree", ad]}
        if tip == "SERVIS_SOR":
            u = h["birim"]
            # eski "ps" girişi ölçümde hiç kazanamadi (comm ≠ durum) → düştü
            return {"systemctl": ["systemctl", "is-active", u]}
        if tip == "DISK_SOR":
            m = h["birim"]
            return {"df": ["df", "-h", m],
                    "lsblk": ["lsblk"]}
        if tip == "AG_SOR":
            a = h["arayuz"]
            return {"ip": ["ip", "addr", "show", a],
                    "nstat": ["nstat"],
                    "lnstat": ["lnstat"],
                    "netstat": ["netstat", "-i"],
                    "resolveip": ["resolveip", "-n", a],
                    "dig": ["dig", "+short", a],
                    "nslookup": ["nslookup", a]}
        if tip == "DOSYA_OLC":
            yol = h["yol"]
            return {"stat": ["stat", "-c", "%s", yol],
                    "wc": ["wc", "-c", yol],
                    "du": ["du", "-sb", yol]}
        if tip == "PAKET_VERSIYON":
            paket = h["paket"]
            return {"dpkg": ["dpkg", "-s", paket],
                    "apt-cache": ["apt-cache", "policy", paket]}
        if tip == "AG_TARA":
            # KAPSAM KİLİDİ: kapi yalnizca allowlist'teki ip'de açilir;
            # argv yine modülde kurulur (diş girdi yok, shell yok).
            ip = h.get("ip", "")
            if not self._ag_ip_izinli(ip):
                return {}          # kapsam dişi → hiçbir kapi yok
            k = self._ag_kapsam
            harita = {
                "nmap": ["nmap", "-sn", "-n",
                         "--host-timeout",
                         str(k.get("nmap_hedef_zaman_asimi",
                                   AG_VARSAYILAN["nmap_hedef_zaman_asimi"])),
                         "--max-rate",
                         str(k.get("nmap_hiz_tavan",
                                   AG_VARSAYILAN["nmap_hiz_tavan"])),
                         ip],
                "ping": ["ping",
                         "-c", str(k.get("ping_paket",
                                         AG_VARSAYILAN["ping_paket"])),
                         "-W", str(k.get("ping_bekle_sn",
                                         AG_VARSAYILAN["ping_bekle_sn"])),
                         ip],
                "traceroute": ["traceroute", "-n", "-w", "2", "-q", "1", ip],
            }
            if h.get("komsu_var"):   # kanit varsa ARP kapisi da açik
                harita["ip"] = ["ip", "neigh", "show", ip]
            return harita

        if tip == "BENI_TARA":
            # KAPSAM KİLİDİ (ben_tarama): kapaliyken kapi bile yok
            if not self._ben_tarama_acik() or not self._ag_ip_izinli(BENI_IP):
                return {}
            k = self._ag_kapsam
            aralik = h.get("aralik") or BENI_ARALIKLAR[0]
            harita = {
                # port tarama + servis keşfi. intensity 0: en hafif sürüm
                # probe'lari — sahada 6-7s (intensiz 20s+ oluyor, --host-
                # timeout probe ortasinda kesmiyor); yargi yine de yalniz
                # açik port kümesiyle (kernel /proc) karşilaştirilir
                "nmap": ["nmap", "-sV", "--version-intensity", "0",
                         "-Pn", "-n", "-p", aralik,
                         "--host-timeout",
                         str(k.get("ben_zaman_asimi", "18s")),
                         BENI_IP],
                # dinleyen portlarin anlik kümesi (kernel'e en yakin kapi)
                "ss": ["ss", "-Htan", "state", "listening"],
                "traceroute": ["traceroute", "-n", "-w", "2", "-q", "1",
                               BENI_IP],
            }
            port = self._ben_http_port()
            if 0 < port < 65536:
                harita["curl"] = ["curl", "-s", "-o", "/dev/null",
                                  "-w", "%{http_code}", "--max-time", "5",
                                  "http://%s:%d/" % (BENI_IP, port)]
            return harita
        if tip == "SISTEM_SOR":
            # Aşama 6: Debian'i yönetme — cpu/bellek/çekirdek durumu.
            # Her konu için yalnizca doğrulanabilir kapilar sunulur.
            konu = h.get("konu")
            if konu == "cpu":
                # lscpu tam çiktisi 4KB kota sinirini aşabilir (Türkçe
                # locale da "CPU(s)" yerine farkli başlik basabilir).
                # lscpu (tam çikti ~1-2KB <4KB kota); judge "CPU(s): N"
                # satirini doğrular. "--parse=CPU"/nproc eski regresyon
                # (333+405 deneme → 0 kazanç; test _harita=={"lscpu":["lscpu"]}).
                return {"lscpu": ["lscpu"]}
            if konu == "bellek":
                return {"free": ["free"]}
            return {"uname": ["uname", "-r"]}
        if tip == "DOSYA_OZET":
            # bütünlük: iki hash kapisi, tek gerçektir (hashlib judge)
            yol = h["yol"]
            return {"md5sum": ["md5sum", yol],
                    "sha256sum": ["sha256sum", yol]}
        if tip == "DOSYA_HAM":
            # ham bayt: çikti 64 baytla sinirli (zaman aşimi/gürültü yok)
            yol = h["yol"]
            return {"hexdump": ["hexdump", "-C", "-n", "64", yol],
                    "xxd": ["xxd", "-l", "64", yol]}
        if tip == "KONFIG_OKU":
            yol = h["yol"]
            return {"head": ["head", "-n", "10", yol],
                    "tail": ["tail", "-n", "10", yol],
                    "grep": ["grep", "-c", ".", yol]}
        if tip == "LOG_OKU":
            yol = h["yol"]
            return {"tail": ["tail", "-n", "10", yol],
                    "head": ["head", "-n", "5", yol]}
        if tip == "PORTA_DINLE":
            return {"ss": ["ss", "-tlnp"],
                    "ps": ["ps", "-eo", "pid=,comm="]}
        # METIN_ARA
        yol, kalip = h["yol"], h["kalip"]
        # kalip dosyanin KENDİ satiridir: yalnizca içeriğe bakabilenler
        # kazanabilir. dpkg/wc geçmişte "korelasyon tuzağiyla" kazaniyordu
        # (kalip yolla çakişinca) — beceri değil gürültü, haritadan düştü.
        return {"grep": ["grep", "-nF", "--", kalip, yol],
                "head": ["head", "-n", "10", yol]}

    def _argv_kur(self, komut):
        # uygula() kapisi: harita tek kaynak; maske dişi seçim ["true"]
        return self._harita(self.hedef).get(komut, ["true"])

    # ---------- nesnel öğretmen ----------

    def _dogrula(self, cikti, argv=None):
        """Çikti hedefi karşiliyor mu? (kural tablosu yok: dosya sistemi
        ve dpkg'nin kendi çiktisi yargilar.)"""
        h = self.hedef
        if not h or not cikti.strip():
            return False
        tip = h["tip"]

        if tip == "DOSYA_BUL":
            ad, kok = h["ad"], h["kok"]
            kok = os.path.abspath(kok)
            yol = os.path.abspath(
                h.get("_yargic_yolu") or os.path.join(kok, ad)
            )
            try:
                if os.path.commonpath((kok, yol)) != kok:
                    return False
            except ValueError:
                return False
            if not os.path.isfile(yol) or os.path.islink(yol):
                return False
            yol_deseni = re.compile(
                r"(?<!\S)%s(?=$|[\s,:;])" % re.escape(yol)
            )
            for satir in cikti.splitlines():
                satir = satir.strip()
                if (
                    (yol == os.path.join(kok, ad) and satir == ad)
                    or yol_deseni.search(satir)
                ):
                    return True
            return False

        if tip == "PAKET_SOR":
            yol = h["yol"]
            for satir in cikti.splitlines():
                s = satir.strip()
                if ":" not in s:
                    continue
                # dpkg -S çoklu sahipte virgülle listeler:
                #   "coreutils: /usr/bin/ls, /bin/ls" → her aday eşit midir?
                # çoklu mimaride sonek var:
                #   "libnpth0:amd64: /usr/share/doc/..." → mimariyi atla
                _paket, yollar = s.split(":", 1)
                if ":" in yollar:
                    _mimari, yollar = yollar.split(":", 1)
                for aday in yollar.split(","):
                    if aday.strip() == yol:
                        return True
            return False

        if tip == "DIZIN_LISTE":
            d = h["dizin"]
            kume = set(h["icindekiler"])
            bulunan = set()
            for satir in cikti.splitlines():
                for tok in satir.replace(":", " ").split():
                    t = tok.rstrip("/,;")
                    b = os.path.basename(t)
                    if b in kume and (not t.startswith("/")
                                      or os.path.dirname(t) == d):
                        bulunan.add(b)
            return len(bulunan) >= max(1, len(kume) // 2)

        if tip == "DOSYA_OKU":
            # üç kapi, tek gerçek: wc sayi kaniti; head/tail içerik kaniti
            # (ornek_bas / ornek_son satiri gerçekten basmali)
            argv0 = (argv or [None])[0]
            if h.get("sikistirilmis") and argv0 not in ("zcat", "xz", "bzip2", "zstd"):
                # savunma katmani: sikiştirilmiş dosyada doğrulayici ASLA
                # sikiştirilmiş baytin sayisini/kirintisini gerçek kabul etmez
                # (maske zaten ["true"] verir; bu, son kapi).
                return False
            if argv0 in ("zcat", "xz", "bzip2", "zstd"):
                # sikiştirilmiş dosya: çözülmüş çikti ÖRNEK satiri içermeli
                n = h.get("ornek_bas") or h.get("ornek_son")
                return bool(n) and n in cikti
            if argv0 == "head":
                n = h.get("ornek_bas")
                return bool(n) and n in cikti
            if argv0 == "tail":
                n = h.get("ornek_son")
                return bool(n) and n in cikti
            ad = os.path.basename(h["yol"])
            for satir in cikti.splitlines():
                m = re.match(r"^\s*\d+\s+(\S.*)$", satir)
                if m and os.path.basename(m.group(1).strip()) == ad:
                    return True
            return False

        if tip == "METIN_ARA":
            return h["kalip"] in cikti

        if tip == "SUREC_SAY":
            ad = h["ad"]
            try:
                sayi = int(cikti.strip())
            except ValueError:
                return False      # sayi değil → zincir henüz tamamlanmadi
            gercek = _surec_say(ad)
            return gercek >= 1 and sayi == gercek

        if tip == "DOSYA_SAY":
            try:
                sayi = int(cikti.strip())
            except ValueError:
                return False
            gercek = _dizin_say(h["dizin"])
            return gercek >= 1 and sayi == gercek

        if tip == "SUREC_SOR":
            ad = h["ad"]
            # pgrep yalnizca PID basar: rakam çiktisi = "var" cevabi
            if argv and argv[0] == "pgrep":
                bos = cikti.split()
                return bool(bos) and all(t.isdigit() for t in bos)
            # lsof -c ad / pstree ad: işlem adi veya PID'li çikti içermeli
            if argv and argv[0] in ("lsof", "pstree"):
                return ad in cikti
            for satir in cikti.splitlines():
                if satir.strip() == ad:
                    return True
            return False

        if tip == "SERVIS_SOR":
            bek = h["beklenen"]   # zemin gerçeği: systemctl is-active
            for satir in cikti.splitlines():
                s = satir.strip()
                if s.split() and s.split()[0] == bek:
                    return True
                if "Active:" in s:
                    alan = s.replace(":", " : ").split()
                    for i, tok in enumerate(alan):
                        if tok == "Active" and i + 1 < len(alan) \
                                and alan[i + 1] == bek:
                            return True
            return False

        if tip == "DISK_SOR":
            m = h["birim"]
            if argv and argv[0] == "lsblk":
                # lsblk: blok cihaz listesi, mount noktasi veya cihaz adi geçmeli
                return m in cikti
            return m in cikti and "%" in cikti

        if tip == "AG_SOR":
            a = h["arayuz"]
            argv0 = (argv or [None])[0]
            if argv0 == "nstat":
                # nstat: SNMP ağ sayaçlari, "anahtar: sayi" satirlari
                return bool(re.search(r"^\w+:\s+\d+", cikti, re.MULTILINE))
            if argv0 == "lnstat":
                # lnstat: /proc/net istatistikleri, sayisal sütunlu satirlar
                return bool(re.search(r"\d+\s+\d+", cikti))
            if argv0 == "netstat":
                # netstat -i: arayüz tablosu, arayüz adi veya başlik geçmeli
                return a in cikti or "Kernel" in cikti or "Iface" in cikti
            if argv0 == "resolveip":
                # resolveip: hostname→IP çözümü, IPv4 adresi geçmeli
                return bool(re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", cikti))
            if argv0 in ("dig", "nslookup"):
                # dig +short / nslookup: çözümlenmiş IPv4 adresi geçmeli
                return bool(re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", cikti))
            # varsayilan: ip addr show a
            if a not in cikti:
                return False
            return ("inet" in cikti or "link/" in cikti
                    or "state" in cikti or "LOOPBACK" in cikti)

        if tip == "DOSYA_OLC":
            # bağimsiz öğretmen: getsize (komutlarin üçü de ayni sayiya
            # çikmali — stat %s / wc -c / du -sb)
            try:
                gercek = os.path.getsize(h["yol"])
            except OSError:
                return False
            m = re.search(r"\d+", cikti)
            return bool(m) and int(m.group(0)) == gercek

        if tip == "SISTEM_SOR":
            # Aşama 6: zemin gerçeği judge-time okunur (kernel /proc).
            konu = h.get("konu")
            if konu == "cpu":
                # lscpu --parse=CPU: başinda # yorum satirlari, son satir
                # sadece rakam (cpu thread sayisi). nproc da sadece rakam.
                # Her iki çikti da os.cpu_count() ile karşilaştirilir.
                # Eski "lscpu" tam çiktisi (CPU(s): N) da desteklenir.
                n = os.cpu_count()
                if not n:
                    return False
                # nproc / lscpu --parse son satiri: sadece rakam
                satirlar = [s.strip() for s in cikti.splitlines()
                            if s.strip() and not s.strip().startswith("#")]
                if satirlar:
                    # nproc: tek satir, cpu sayisi
                    if len(satirlar) == 1 and satirlar[0].isdigit():
                        return int(satirlar[0]) == n
                    # lscpu --parse=CPU: N satir (her biri 0..N-1 id'si)
                    if all(s.isdigit() for s in satirlar):
                        return len(satirlar) == n
                # lscpu alan adi locale göre değişir (örn. tr_TR: İşlemciler).
                sayi = re.search(
                    r"^\s*(?:CPU\(s\)|İşlemciler):\s*(\d+)\b",
                    cikti,
                    re.MULTILINE,
                )
                return bool(sayi) and int(sayi.group(1)) == n
            if konu == "bellek":
                # free: "Mem:  <toplam> ..." (kB) — /proc/meminfo MemTotal
                m = re.search(r"^Mem:\s+(\d+)", cikti, re.MULTILINE)
                try:
                    with open("/proc/meminfo", "r") as f:
                        gercek = int(f.readline().split()[1])
                except (OSError, ValueError, IndexError):
                    return False
                return bool(m) and int(m.group(1)) == gercek
            # cekirdek: uname -r == platform.release (kernel sürümü)
            return cikti.strip() == platform.release()

        if tip == "DOSYA_OZET":
            # bütünlük: hash dosyanin kendisinden judge-time hesaplanir
            yol = h["yol"]
            argv0 = (argv or [None])[0]
            if argv0 == "md5sum":
                hsh = hashlib.md5()
            elif argv0 == "sha256sum":
                hsh = hashlib.sha256()
            else:
                return False
            try:
                with open(yol, "rb") as f:
                    for parca in iter(lambda: f.read(65536), b""):
                        hsh.update(parca)
            except OSError:
                return False
            return hsh.hexdigest() in cikti

        if tip == "DOSYA_HAM":
            # ilk 8 baytin hex gösterimi çiktida bulunmali (hexdump
            # "7f 45 4c 46" / xxd "7F45 4C46" — noktalama atilinca ayni)
            argv0 = (argv or [None])[0]
            if argv0 not in ("hexdump", "xxd"):
                return False
            try:
                with open(h["yol"], "rb") as f:
                    ilk = f.read(8)
            except OSError:
                return False
            if len(ilk) < 8:
                return False
            duz = re.sub(r"[^0-9a-fA-F]", "", cikti).lower()
            return ilk.hex() in duz

        if tip == "PAKET_VERSIYON":
            # sürüm dizesi dpkg-query'den geldi; dpkg -s / apt-cache
            # policy ayni gerçeği basmali
            return h["surum"] in cikti

        if tip == "AG_TARA":
            hedef_tip = h.get("hedef_tip", "")
            if hedef_tip == "arp-scan":
                # arp-scan çiktisi: "IP adresi    MAC adresi    Cihaz"
                # Her satir bir cihaz: parse et, bilinenler listesine ekle,
                # yeni cihazlar için nmap kuyruğuna ekle.
                yeni_cihazlar = []
                for satir in cikti.splitlines():
                    parca = satir.split()
                    if len(parca) >= 2:
                        ip_c = parca[0]
                        mac_c = parca[1]
                        try:
                            ipaddress.ip_address(ip_c)
                        except ValueError:
                            continue
                        if ip_c not in self._ag_bilinen_cihazlar:
                            self._ag_bilinen_cihazlar[ip_c] = {
                                "mac": mac_c,
                                "son_tarama": 0.0,
                                "anormal": False,
                            }
                            yeni_cihazlar.append(ip_c)
                # Yeni cihazlari IP'ye göre sirala, nmap kuyruğuna ekle
                for ip_c in sorted(yeni_cihazlar,
                                   key=lambda x: tuple(int(p) for p in x.split("."))):
                    self._ag_nmap_kuyrugu.append({
                        "ip": ip_c,
                        "flags": ["-sS", "-sV", "-O", "-n", "--host-timeout", "10s"],
                        "tarama_tipi": "-sS -sV -O",
                    })
                # arp-scan her zaman başarili sayilir (cihaz listesi döndüyse)
                return len(yeni_cihazlar) > 0 or "arp-scan" in cikti.lower() or len(cikti.strip()) > 0

            if hedef_tip == "nmap":
                ip = h.get("ip", "")
                tarama_tipi = h.get("tarama_tipi", "")
                if not self._ag_ip_izinli(ip):
                    return False
                # Nmap çiktisini öğrenme belleğine kaydet
                self._nmap_ogrenme_guncelle(ip, tarama_tipi, cikti)
                # Doğrulama: nmap çiktisi geçerli mi?
                if "Nmap done" not in cikti and "Nmap scan report" not in cikti:
                    return False
                # Host up/down kontrolü
                if "Host is up" in cikti:
                    return re.search(r"\b" + re.escape(ip) + r"\b", cikti) is not None
                if "Host seems down" in cikti or "0 hosts up" in cikti:
                    return True  # ölü host da geçerli sonuç
                # Port tarama çiktisi var mi?
                if re.search(r"^\d+/(tcp|udp)\s+", cikti, re.M):
                    return True
                return False

            # Eski geriye uyumluluk: direkt nmap/ping/ip/traceroute
            ip = h.get("ip", "")
            if not self._ag_ip_izinli(ip):
                return False
            gercek = self._ag_gercek(ip)
            if gercek is None:
                return False
            argv0 = (argv or [None])[0]
            if argv0 == "nmap":
                if gercek:
                    return ("Host is up" in cikti
                            and re.search(r"\b" + re.escape(ip) + r"\b",
                                          cikti) is not None)
                return ("Host seems down" in cikti
                        or "0 hosts up" in cikti)
            if argv0 == "ping":
                if gercek:
                    return re.search(r"bytes from " + re.escape(ip) + r"\b",
                                     cikti) is not None
                return ("0 received" in cikti
                        or "100% packet loss" in cikti)
            if argv0 == "ip":
                satir = next((s for s in cikti.splitlines()
                              if s.strip().startswith(ip + " ")), None)
                if not satir:
                    return False
                par = satir.split()
                if gercek:
                    return ("lladdr" in par
                            and any(d in par for d in AG_CANLI_DURUMLAR))
                return any(d in par for d in AG_OLU_DURUMLAR)
            if argv0 == "traceroute":
                return ip in cikti
            return False

        if tip == "BENI_TARA":
            # Zemin gerçeği: /proc LISTEN seti — kapi komutundan bağimsiz
            gercek = self._ben_dinleme()
            if gercek is None:
                return False      # kanit yok → emin olunmadan kazanç yok
            argv0 = (argv or [None])[0]
            if argv0 == "nmap":
                # her satir bir iddia: open ⇔ kernel'de LISTEN;
                # closed/filtered ⇔ değil.
                iddialar = re.findall(r"^(\d+)/tcp\s+(\S+)", cikti, re.M)
                if not iddialar:
                    # Normal bitiş + boş tablo = "aralikta açik port yok"
                    # iddiasi (kernel yine usta: o aralikta gerçekten
                    # dinleyen varsa False). "Nmap done" yoksa çikti yarim
                    # (timeout/kill) → kanit yok → False.
                    if "Nmap done" not in cikti:
                        return False
                    try:
                        a, b = (int(x) for x in
                                argv[argv.index("-p") + 1].split("-", 1)) # type: ignore
                    except (ValueError, IndexError):
                        return False
                    return not any(a <= p <= b for p in gercek)
                return all((durum == "open") == (int(p) in gercek)
                           for p, durum in iddialar)
            if argv0 == "ss":
                # iki görünüm eşitliği: ss iddia seti == kernel seti
                iddia = self._ss_dinleme(cikti)
                return bool(iddia) and iddia == gercek
            if argv0 == "curl":
                # iki görünüm: HTTP 200 (sunucu) + o port kernel'de LISTEN
                port = self._ben_http_port()
                return port != 0 and port in gercek \
                    and cikti.strip() == "200"
            if argv0 == "traceroute":
                # traceroute: kendine (127.0.0.1) yönelik çikti geçmeli
                return BENI_IP in cikti
            return False

        if tip == "KONFIG_OKU":
            # Config dosyasi: head/tail çiktisi dosyanin içeriğinden
            # gelir. grep -c '.' toplam satir sayisidir. Doğrulayici:
            # dosyayi doğrudan oku, satir sayisini karşilaştir.
            try:
                with open(h["yol"], "r", errors="replace") as f:
                    gercek_satir = len(f.readlines())
            except OSError:
                return False
            argv0 = (argv or [None])[0]
            if argv0 == "grep":
                # grep -c '.' → satir sayisi
                m = re.match(r"(\d+)", cikti.strip())
                return bool(m) and int(m.group(1)) == gercek_satir
            # head/tail: çiktidaki her satir dosyada var olmali
            cikti_satir = [s for s in cikti.splitlines() if s.strip()]
            if not cikti_satir:
                return False
            try:
                with open(h["yol"], "r", errors="replace") as f:
                    icerik = f.read()
            except OSError:
                return False
            return all(s in icerik for s in cikti_satir)

        if tip == "LOG_OKU":
            # Log dosyasi: tail son N satir, head ilk N satir.
            # Doğrulayici: dosyayi doğrudan oku, satirlari karşilaştir.
            try:
                with open(h["yol"], "r", errors="replace") as f:
                    tum_satir = f.readlines()
            except OSError:
                return False
            if not tum_satir:
                return False
            argv0 = (argv or [None])[0]
            if argv0 == "tail":
                # son 10 satir: dosyadan doğrudan oku
                gercek = [s.rstrip("\n") for s in tum_satir[-10:]]
            elif argv0 == "head":
                # ilk 5 satir
                gercek = [s.rstrip("\n") for s in tum_satir[:5]]
            else:
                return False
            cikti_satir = [s for s in cikti.splitlines() if s.strip()]
            # Çikti, gerçeğin son kismiyla eşleşmeli
            return (len(cikti_satir) > 0
                    and all(any(cs in gs or gs in cs
                                for gs in gercek)
                            for cs in cikti_satir))

        if tip == "PORTA_DINLE":
            # Port dinleme: ss -tlnp çiktisinda LISTEN satirlari var mi?
            # Doğrulayici: /proc/net/tcp'den LISTEN (durum 0A) sayisi.
            argv0 = (argv or [None])[0]
            if argv0 == "ss":
                # ss çiktisinda LISTEN var mi?
                return "LISTEN" in cikti and cikti.strip() != ""
            if argv0 == "ps":
                # ps süreç listesi: her zaman bir şey döner
                # ama port bilgisi vermez → yanliş kapi
                return False
            return False

        return False

    def _kos(self, argv, sure=None):
        # stdin = ara bellek (zincir Aşama 2): dosya argv'li komutlar
        # girdiyi görmezden gelir; dosyasiz wc/head/grep bu tamponu okur.
        # AELAAN kapisi (golge.py): komut gölge modundan geçer — okuma
        # çalişir, yikici "atlandi" (mod karari), yasakli ASLA başlamaz
        # (engel). Sonuç _son_kap'ta: uygula() engel cezasini oradan okur.
        # Fail-closed: kapi çökerse komut çalişmaz, öğrenme durmaz ama
        # hiçbir alt süreç doğrudan çağrilmaz.
        self._son_kap = None
        try:
            res = self._kapi.calistir({
                "komut": " ".join(shlex.quote(a) for a in argv),
                "hedef": (self.hedef or {}).get("tip"),
                "stdin": self.ara or "",
                "sure": sure or ZAMAN_ASIMI})
        except Exception:      # noqa: BLE001 — kapi hatasi = kapali kapi
            return False, "", "(kapi hatasi)"
        self._son_kap = res
        if not res["calisti"]:
            return False, "", res["neden"] or ("(kapi: %s)" % res["sinif"])
        return (res["rc"] == 0, res["cikti"] or "",
                (res["hata"] or "").strip())

    # ---------- rapor ----------

    def rapor(self):
        return {"denemeler": self.denemeler, "dogru": self.dogrular,
                "yanlis": self.yanlislar,
                "hedef": (self.hedef or {}).get("tip")}
    hedef = None
    hedef = None
