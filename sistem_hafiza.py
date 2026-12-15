"""sistem_hafiza — sistemin sabit/yarı-sabit özelliklerini öğren ve sakla.

Organizma her başlatmada bunları sıfırdan keşfetmek zorunda kalmaz.
Dosya: zeka/sistem_hafiza.json  (atomik, her güncellemede yeniden yazılır)

Öğrenilenler:
  cpu      — çekirdek sayısı, mimari, model adı
  ram      — toplam RAM (KB), yaklaşık sınıf
  kernel   — kernel sürümü
  dagitim  — işletim sistemi adı + sürümü
  hostname — makine adı
  disk     — bağlı dosya sistemleri (/, /home vb.)
  ag       — ağ arayüzleri ve MAC adresleri (gizli tutulur: hash)
  guc      — batarya var mı? (laptop/masaüstü/sunucu tahmini)

Organizma main.py'de başlarken sistem_hafiza.yukle() ile okur;
bağlam jetonları brain.stimulus()'a geçirilir.
Her 24 saatte bir (uyku döngüsünde) sistem_hafiza.tazele() çağrılır:
sabit değerler (cpu, mimari) korunur, değişkenler (disk doluluk) güncellenir.

Kullanım:
    import sistem_hafiza
    sh = sistem_hafiza.yukle()          # varsa oku, yoksa öğren
    jetonu = sistem_hafiza.jeton(sh)    # beyin uyaran tokenı
"""
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import tempfile
import shlex
import subprocess
import time
from pathlib import Path

import zeka

DOSYA = "sistem_hafiza.json"
GUNCELLEME_ARALIK = 86400   # 24 saat (saniye)
SURUM = 2


# ---------- yardımcı: sessiz komut çalıştır ----------

def _calistir(argv, timeout=8):
    """Komutu çalıştır, (ok, çıktı) döndür. Hata → ("", False)."""
    try:
        r = subprocess.run(
            argv, capture_output=True, text=True,
            errors="replace", timeout=timeout,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                 "LC_ALL": "C"})
        return r.returncode == 0, r.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


# ---------- öğrenme fonksiyonları ----------

def _cpu_ogren():
    """CPU bilgisi: çekirdek sayısı, mimari, model adı."""
    cekirdek = os.cpu_count() or 0
    mimari = platform.machine()           # x86_64, aarch64, ...

    # Model adı: /proc/cpuinfo
    model = ""
    try:
        with open("/proc/cpuinfo", "r", errors="replace") as f:
            for satir in f:
                if satir.startswith("model name"):
                    model = satir.split(":", 1)[1].strip()
                    break
    except OSError:
        pass

    # Frekans (MHz): ilk çekirdeğin max frekansı
    frekans_mhz = 0
    try:
        frek_yol = "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq"
        with open(frek_yol) as f:
            frekans_mhz = int(f.read().strip()) // 1000
    except (OSError, ValueError):
        ok, cikti = _calistir(["lscpu", "--parse=MAXMHZ"])
        if ok:
            satirlar = [s for s in cikti.splitlines()
                        if s.strip() and not s.startswith("#")]
            try:
                frekans_mhz = int(float(satirlar[0])) if satirlar else 0
            except (ValueError, IndexError):
                pass

    return {
        "cekirdek": cekirdek,
        "mimari": mimari,
        "model": model[:80] if model else "bilinmiyor",
        "frekans_mhz": frekans_mhz,
    }


def _ram_ogren():
    """RAM: toplam ve kullanılabilir (KB), sınıf etiketi."""
    toplam_kb = 0
    try:
        with open("/proc/meminfo", "r") as f:
            for satir in f:
                if satir.startswith("MemTotal:"):
                    toplam_kb = int(satir.split()[1])
                    break
    except (OSError, ValueError):
        pass

    # Sınıf: yaklaşık GB
    gb = toplam_kb / (1024 * 1024)
    if gb < 2:
        sinif = "1gb"
    elif gb < 6:
        sinif = "4gb"
    elif gb < 14:
        sinif = "8gb"
    elif gb < 28:
        sinif = "16gb"
    elif gb < 56:
        sinif = "32gb"
    else:
        sinif = "64gb+"

    return {"toplam_kb": toplam_kb, "sinif": sinif}


def _disk_ogren():
    """Bağlı dosya sistemleri: bağlama noktası, toplam/kullanılan GB, tip."""
    # df bazen exit code 1 döner (bir mount noktasına erişemez) ama
    # stdout yine de dolu olur — çıktıyı kullan, exit code'a güvenme.
    _, cikti = _calistir(["df", "-PT", "--block-size=1M"])
    diskler = []
    if cikti:
        for satir in cikti.splitlines()[1:]:
            parcalar = satir.split()
            if len(parcalar) < 7:
                continue
            aygit, tip, toplam, kullan, bos, _, bagla = parcalar[:7]
            # Sahte dosya sistemlerini atla
            if tip in ("tmpfs", "devtmpfs", "sysfs", "proc",
                       "cgroup", "cgroup2", "pstore", "bpf",
                       "tracefs", "debugfs", "securityfs",
                       "fusectl", "mqueue", "hugetlbfs"):
                continue
            try:
                diskler.append({
                    "baglama": bagla,
                    "tip": tip,
                    "toplam_mb": int(toplam),
                    "kullan_mb": int(kullan),
                    "aygit": aygit,
                })
            except ValueError:
                continue
    return diskler


def _ag_ogren():
    """Ağ arayüzleri: ad, durum, IP (varsa). MAC hash'lenir (gizlilik)."""
    arayuzler = []
    ag_yolu = Path("/sys/class/net")
    if not ag_yolu.exists():
        return arayuzler

    for arayuz in sorted(ag_yolu.iterdir()):
        ad = arayuz.name
        if ad == "lo":
            continue
        # MAC → sha256'nın ilk 12 hex karakteri (geri alınamaz ama tanımlayıcı)
        mac_hash = ""
        try:
            mac = (arayuz / "address").read_text().strip()
            if mac and mac != "00:00:00:00:00:00":
                mac_hash = hashlib.sha256(mac.encode()).hexdigest()[:12]
        except OSError:
            pass

        # Operasyonel durum
        try:
            durum = (arayuz / "operstate").read_text().strip()
        except OSError:
            durum = "bilinmiyor"

        # IP adresi (varsa)
        ip = ""
        ok, cikti = _calistir(["ip", "-4", "addr", "show", ad])
        if ok:
            m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", cikti)
            if m:
                ip = m.group(1)

        arayuzler.append({
            "ad": ad,
            "durum": durum,
            "mac_hash": mac_hash,
            "ip": ip,
        })
    return arayuzler


def _guc_ogren():
    """Güç kaynağı: batarya var mı? → laptop/masaustu/sunucu tahmini."""
    pil_yolu = Path("/sys/class/power_supply")
    if pil_yolu.exists():
        for p in pil_yolu.iterdir():
            tip_dosya = p / "type"
            try:
                if tip_dosya.read_text().strip() == "Battery":
                    return "laptop"
            except OSError:
                pass
    # Güç adaptörü kontrolü
    try:
        for p in pil_yolu.iterdir():
            if "AC" in p.name or "Mains" in p.name:
                return "masaustu"
    except (OSError, NameError):
        pass
    return "sunucu"


def _dagitim_ogren():
    """Dağıtım adı ve sürümü: /etc/os-release'den."""
    bilgi = {"ad": "", "surum": "", "kod_adi": ""}
    try:
        with open("/etc/os-release", "r") as f:
            for satir in f:
                satir = satir.strip()
                if satir.startswith("PRETTY_NAME="):
                    bilgi["ad"] = satir.split("=", 1)[1].strip('"')
                elif satir.startswith("VERSION_CODENAME="):
                    bilgi["kod_adi"] = satir.split("=", 1)[1].strip('"')
                elif satir.startswith("VERSION_ID="):
                    bilgi["surum"] = satir.split("=", 1)[1].strip('"')
    except OSError:
        bilgi["ad"] = platform.system() + " " + platform.release()
    return bilgi


def _kurulu_paket_sayisi():
    """dpkg ile kaç paket kurulu."""
    ok, cikti = _calistir(["dpkg", "--get-selections"])
    if ok:
        return sum(1 for s in cikti.splitlines()
                   if "\tinstall" in s or s.endswith("install"))
    return 0


def _servis_haritasi():
    """Çalışan systemd servisleri → liste.

    systemctl list-units --type=service --state=running çıktısını
    ayrıştırır. Organizma "bu makinede nginx, postgresql, sshd çalışıyor"
    bilgisini taşır — SERVIS_SOR görevleri bu bağlamdan kazanır.
    """
    ok, cikti = _calistir(
        ["systemctl", "list-units", "--type=service",
         "--state=running", "--no-legend", "--no-pager"])
    servisler = []
    if ok and cikti:
        for satir in cikti.splitlines():
            parcalar = satir.split(None, 4)
            # Format: UNIT LOAD ACTIVE SUB DESCRIPTION
            # parcalar[2]="active", parcalar[3]="running"
            if len(parcalar) >= 4 and parcalar[3] == "running":
                servisler.append({
                    "ad": parcalar[0].replace(".service", ""),
                    "durum": "running",
                })
    return servisler


def _dinleyen_portlar():
    """Açık portlar: ss -tlnp çıktısından. Dışa açık servisler.

    Organizma "bu makine hangi portları dinliyor" bilir —
    güvenlik bağlamı (AG_SOR/BENI_TARA ile bağlantılı).
    """
    _, cikti = _calistir(["ss", "-tlnp"])
    portlar = []
    if cikti:
        for satir in cikti.splitlines()[1:]:
            parcalar = satir.split()
            if len(parcalar) < 4:
                continue
            # ss çıktısı: State Recv-Q Send-Q Local:Port Peer:Port Process
            # parcalar[0]="LISTEN", parcalar[3]="127.0.0.1:33927"
            durum = parcalar[0]
            yerel = parcalar[3]
            if durum == "LISTEN" and ":" in yerel:
                port_str = yerel.rsplit(":", 1)[-1]
                try:
                    portlar.append({"adres": yerel, "port": int(port_str)})
                except ValueError:
                    continue
    return portlar[:20]  # en çok 20 (bütçe)


def _dpkg_bagimliliklari(limit=4000):
    """DPKG status dosyasından salt okunur paket bağımlılık grafiği çıkarır."""
    paketler = {}
    try:
        satirlar = Path("/var/lib/dpkg/status").read_text(
            encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return paketler
    isim = None
    for satir in satirlar:
        if not satir.strip():
            if isim:
                paketler[isim] = paketler.get(isim, [])
            isim = None
            continue
        if satir.startswith("Package:"):
            isim = satir.split(":", 1)[1].strip()
        elif isim and satir.startswith("Depends:"):
            ham = satir.split(":", 1)[1].strip()
            baglar = []
            for aday in ham.replace(" ", "").split(","):
                bag = re.split(r"[|()]", aday)[0].strip()
                if bag and bag not in baglar:
                    baglar.append(bag)
            paketler[isim] = sorted(set(baglar))
    if len(paketler) > limit:
        paketler = dict(sorted(paketler.items())[:limit])
    return paketler

def _paket_dosya_eslemeleri(limit=100000):
    """DPKG .list dosyalarından toplam sahiplik satırı sayısını çıkarır."""
    toplam = 0
    kok = Path("/var/lib/dpkg/info")
    try:
        for yol in kok.glob("*.list"):
            try:
                toplam += sum(1 for satir in yol.open(
                    encoding="utf-8", errors="replace") if satir.strip())
            except OSError:
                continue
            if toplam >= limit:
                return limit
    except OSError:
        pass
    return toplam

# ---------- ana fonksiyonlar ----------

def ogren():
    """Sistemi tamamen öğren → sözlük döndür (diske YAZMAZ)."""
    # Benzersiz kimlik: makine donanımından üretilir (CPU model + RAM +
    # ilk disk seri no). Aynı donanımda aynı kalır, değişmez.
    kimlik_ham = ""
    cpu = _cpu_ogren()
    ram = _ram_ogren()
    kimlik_ham += cpu.get("model", "") + str(cpu.get("cekirdek", 0))
    kimlik_ham += str(ram.get("toplam_kb", 0))
    # /etc/machine-id varsa ekle (sistem bazında benzersiz)
    try:
        with open("/etc/machine-id") as f:
            kimlik_ham += f.read().strip()
    except OSError:
        pass
    kimlik = hashlib.sha256(kimlik_ham.encode()).hexdigest()[:16]

    return {
        "surum": SURUM,
        "kimlik": kimlik,
        "dogum": round(time.time()),
        "ilk_ogrenme": round(time.time()),
        "son_guncelleme": round(time.time()),
        "hostname": platform.node(),
        "kernel": platform.release(),
        "dagitim": _dagitim_ogren(),
        "cpu": cpu,
        "ram": ram,
        "disk": _disk_ogren(),
        "ag": _ag_ogren(),
        "guc": _guc_ogren(),
        "kurulu_paket": _kurulu_paket_sayisi(),
        "paket_bagimlilik": _dpkg_bagimliliklari(),
        "paket_dosya_esleme": _paket_dosya_eslemeleri(),
        "son_degisim": {"paket": 0, "servis": 0, "port": 0},
        "servisler": _servis_haritasi(),
        "dinleyen_portlar": _dinleyen_portlar(),
    }


class GuvenliDegisimDSL:
    """Güvenli okuma işlemleri için küçük DSL; mutasyon işlemleri yoktur."""
    IZINLI = {
        "paket_bilgi": ("dpkg", ["-l"]),
        "paket_arama": ("apt-cache", ["policy"]),
        "servis_durumu": ("systemctl", ["status"]),
        "port_listele": ("ss", ["-tlnp"]),
        "surec_listele": ("ps", ["-eo", "pid,comm,args"]),
    }

    def islem(self, ad, hedef=None):
        if ad not in self.IZINLI:
            raise ValueError("DSL işlemi izinli değil: %s" % ad)
        if hedef is not None:
            hedef = str(hedef)
            if not re.fullmatch(r"[A-Za-z0-9_.:@+-]+", hedef):
                raise ValueError("DSL hedefi güvenli değil")
        exe, args = self.IZINLI[ad]
        komut = " ".join([exe] + list(args) + ([str(hedef)] if hedef else []))
        degisim = GuvenliDegisim()
        plan = degisim.planla(komut)
        sandbox = degisim.sandbox_dene(komut)
        return {"islem": ad, "komut": komut, "plan": plan, "sandbox": sandbox}

class GuvenliDegisim:
    """Plan -> dry-run -> snapshot -> doğrulama sözleşmesi. Gerçek mutasyon kapalıdır."""

    def __init__(self, log_yol=None):
        import zeka
        self.log_yol = Path(log_yol or zeka.kayit("degisiklik_plani.jsonl"))
        self.log_yol.parent.mkdir(parents=True, exist_ok=True)

    def _kaydet(self, kayit):
        kayit = dict(kayit, t=round(time.time(), 3))
        with self.log_yol.open("a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        return kayit

    def planla(self, komut, hedef=None):
        import golge
        sinif, neden = golge.siniflandir(komut)
        plan = {
            "komut": str(komut),
            "hedef": hedef,
            "sinif": sinif,
            "sinif_ad": golge.AD.get(sinif, "bilinmiyor"),
            "neden": neden,
            "uygulama_izinli": sinif == golge.OKUMA,
        }
        return self._kaydet({"tip": "plan", **plan})

    def snapshot(self):
        import zeka
        veri = ogren()
        snapshot_dir = zeka.yol("snapshot")
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        yol = snapshot_dir / ("sistem_snapshot_%d.json" % time.time_ns())
        kaydet(veri, yol)
        self._kaydet({"tip": "snapshot", "yol": str(yol), "surum": veri.get("surum")})
        return yol, veri

    def sandbox_dene(self, komut, sure=8):
        import golge
        sinif, neden = golge.siniflandir(komut)
        if sinif != golge.OKUMA:
            return self._kaydet({"tip": "sandbox", "calisti": False, "neden": neden})
        bwrap = shutil.which("bwrap")
        if not bwrap:
            return self._kaydet({"tip": "sandbox", "calisti": False, "neden": "bwrap yok"})
        try:
            argv = shlex.split(str(komut))
        except ValueError as e:
            return self._kaydet({"tip": "sandbox", "calisti": False, "neden": str(e)})
        if not argv:
            return self._kaydet({"tip": "sandbox", "calisti": False, "neden": "boş komut"})
        with tempfile.TemporaryDirectory(prefix="core-bwrap-") as tmp:
            try:
                proc = subprocess.run([bwrap, "--die-with-parent", "--unshare-net",
                                       "--ro-bind", "/", "/", "--bind", tmp, "/tmp",
                                       "--proc", "/proc", "--dev", "/dev", *argv],
                                      capture_output=True, text=True, timeout=sure,
                                      cwd="/tmp")
                kayit = {"tip": "sandbox", "calisti": True, "rc": proc.returncode,
                         "cikti_ozet": proc.stdout[:512], "hata_ozet": proc.stderr[:512]}
            except (OSError, subprocess.TimeoutExpired) as e:
                kayit = {"tip": "sandbox", "calisti": False, "neden": type(e).__name__}
        return self._kaydet(kayit)

    def uygula(self, komut, onay=False):
        plan = self.planla(komut)
        if not onay:
            return dict(plan, uygulanma="reddedildi", neden="açık onay yok")
        if plan["sinif"] != 0:
            return dict(plan, uygulanma="reddedildi", neden="değişiklik komutu salt okuma değil")
        import golge
        kapi = golge.Kapi(mod="golge")
        sonuc = kapi.calistir({"komut": komut, "hedef": plan.get("hedef")})
        return dict(plan, uygulanma="calisti" if sonuc.get("calisti") else "reddedildi", sonuc=sonuc)

    def geri_donus_plani(self, once, sonra):
        once_veri = json.loads(Path(once).read_text(encoding="utf-8")) if isinstance(once, (str, Path)) else once
        sonra_veri = json.loads(Path(sonra).read_text(encoding="utf-8")) if isinstance(sonra, (str, Path)) else sonra
        farklar = {
            "kurulu_paket": (once_veri.get("kurulu_paket", 0), sonra_veri.get("kurulu_paket", 0)),
            "servis": (len(once_veri.get("servisler", [])), len(sonra_veri.get("servisler", []))),
            "port": (len(once_veri.get("dinleyen_portlar", [])), len(sonra_veri.get("dinleyen_portlar", []))),
        }
        plan = {"tip": "geri_donus_plani", "durum": "otomatik_restore_yok", "farklar": farklar,
                "gereken": "manuel veya paket yöneticisi ile geri alma işlemi; gerçek geri alma onay gerektirir"}
        return self._kaydet(plan)

    def dogrula(self, once_yol, sonra_yol=None, beklenen=None):
        """Önce/sonra snapshotlarını karşılaştırır; beklenen alanları doğrular."""
        once = json.loads(Path(once_yol).read_text(encoding="utf-8"))
        sonra_veri = ogren() if sonra_yol is None else json.loads(Path(sonra_yol).read_text(encoding="utf-8"))
        beklenen = dict(beklenen or {})

        sonuc = {
            "kurulu_paket": (once.get("kurulu_paket", 0), sonra_veri.get("kurulu_paket", 0)),
            "servis_sayisi": (len(once.get("servisler", [])), len(sonra_veri.get("servisler", []))),
            "port_sayisi": (len(once.get("dinleyen_portlar", [])), len(sonra_veri.get("dinleyen_portlar", []))),
        }
        kontroller = {}
        for alan, bek in beklenen.items():
            onceki, sonraki = sonuc.get(alan, (None, None))
            if alan in sonuc:
                kontroller[alan] = {"beklenen": bek, "sonuc": sonraki, "basarili": sonraki == bek}
            elif alan in ("kurulu_paket", "servis_sayisi", "port_sayisi"):
                kontroller[alan] = {"beklenen": bek, "sonuc": sonraki, "basarili": sonraki == bek}
            else:
                kontroller[alan] = {"beklenen": bek, "sonuc": sonra_veri.get(alan), "basarili": sonra_veri.get(alan) == bek}
        kayit = {"tip": "dogrulama", "once": str(once_yol), "sonra": str(sonra_yol) if hasattr(sonra_yol, "__fspath__") else sonra_yol,
                 "farklar": sonuc, "kontroller": kontroller,
                 "basarili": all(v["basarili"] for v in kontroller.values()) if kontroller else True}
        return self._kaydet(kayit)
    def replay_dene(self, snapshot_yol, komut, sure=8):
        """Snapshot kanıtını yenileyen salt-okuma replay denemesi."""
        yol = Path(snapshot_yol)
        if not yol.exists():
            return self._kaydet({"tip":"replay", "calisti":False, "neden":"snapshot yok"})
        try:
            veri = json.loads(yol.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return self._kaydet({"tip":"replay", "calisti":False, "neden":str(e)})
        kanit = json.dumps(veri, sort_keys=True, ensure_ascii=False).encode("utf-8")
        import hashlib
        sonuc = self.sandbox_dene(komut, sure=sure)
        replay = {"tip":"replay", "snapshot":str(yol), "snapshot_sha1":hashlib.sha1(kanit).hexdigest()[:12],
                  "komut":str(komut), "sonuc":sonuc}
        return self._kaydet(replay)
def kaydet(veri, yol=None):
    """Atomik yaz: tmp → rename."""
    p = Path(yol or zeka.kayit(DOSYA))
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    os.replace(str(tmp), str(p))


def yukle(yol=None):
    """Varsa oku, yoksa öğren ve kaydet. Her zaman sözlük döner."""
    p = Path(yol or zeka.yol(DOSYA))
    if p.exists():
        try:
            veri = json.loads(p.read_text(encoding="utf-8"))
            # 24 saatte bir dinamik alanları tazele (disk doluluk, ag ip)
            yas = time.time() - float(veri.get("son_guncelleme", 0))
            if yas > GUNCELLEME_ARALIK:
                veri = tazele(veri)
            return veri
        except (ValueError, OSError):
            pass
    # İlk öğrenme
    veri = ogren()
    kaydet(veri)
    return veri


def tazele(eski=None, yol=None):
    """Dinamik alanları güncelle; sabit alanları koru."""
    if eski is None:
        p = Path(yol or zeka.yol(DOSYA))
        try:
            eski = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            eski = {}

    yeni = dict(eski)
    yeni["son_guncelleme"] = round(time.time())
    yeni["kernel"] = platform.release()
    yeni["disk"] = _disk_ogren()
    yeni["ag"] = _ag_ogren()
    yeni["kurulu_paket"] = _kurulu_paket_sayisi()
    yeni["paket_bagimlilik"] = _dpkg_bagimliliklari()
    yeni["paket_dosya_esleme"] = _paket_dosya_eslemeleri()
    yeni["servisler"] = _servis_haritasi()
    yeni["dinleyen_portlar"] = _dinleyen_portlar()

    eski_paket = int(eski.get("kurulu_paket", 0))
    eski_servis = {x.get("ad") for x in eski.get("servisler", []) if isinstance(x, dict)}
    yeni_servis = {x.get("ad") for x in yeni["servisler"] if isinstance(x, dict)}
    eski_port = {(x.get("adres"), x.get("port")) for x in eski.get("dinleyen_portlar", []) if isinstance(x, dict)}
    yeni_port = {(x.get("adres"), x.get("port")) for x in yeni["dinleyen_portlar"] if isinstance(x, dict)}
    yeni["son_degisim"] = {
        "paket": int(yeni["kurulu_paket"]) - eski_paket,
        "servis": len(yeni_servis.symmetric_difference(eski_servis)),
        "port": len(yeni_port.symmetric_difference(eski_port)),
    }
    kaydet(yeni)
    return yeni

    kaydet(yeni)
    return yeni


def jeton(veri=None):
    """Beyin uyaran tokenı: 'makine:X86_8C_16GB_ssd' formatında.

    Brain.stimulus()'a sistem= parametresiyle geçirilir. Böylece
    organizma 'bu makinenin 8 çekirdeği var, 16GB RAM' bağlamıyla
    karar verir ve görev seçimini buna göre öğrenir.
    """
    if veri is None:
        veri = yukle()
    cpu = veri.get("cpu", {})
    ram = veri.get("ram", {})
    disk = veri.get("disk", [])
    guc = veri.get("guc", "")

    mimari = cpu.get("mimari", "?").upper()[:6]
    cekirdek = cpu.get("cekirdek", 0)
    ram_sinif = ram.get("sinif", "?")
    # Kök disk tipi (SSD/HDD tahmini — /sys/block üzerinden)
    kok_disk = next((d for d in disk if d.get("baglama") == "/"), {})
    disk_tip = _disk_ssd_mi(kok_disk.get("aygit", "")) or "disk"

    dagitim = veri.get("dagitim", {})
    dagitim_kodu = str(dagitim.get("kod_adi", "")).lower()[:12] or "os"
    paket_sayi = int(veri.get("kurulu_paket", 0))
    return "makine:%s_%dC_%s_%s_%s_os:%s_p:%d" % (
        mimari, cekirdek, ram_sinif, disk_tip, guc[:3], dagitim_kodu, paket_sayi)


def _disk_ssd_mi(aygit):
    """Kök disk SSD mi HDD mi? /sys/block üzerinden."""
    if not aygit:
        return "disk"
    # /dev/sda → sda, /dev/nvme0n1 → nvme0n1
    ad = Path(aygit).name
    # nvme → kesinlikle SSD
    if ad.startswith("nvme"):
        return "ssd"
    # rotational: 0=SSD, 1=HDD
    donme_yolu = Path("/sys/block/%s/queue/rotational" % ad)
    try:
        return "ssd" if donme_yolu.read_text().strip() == "0" else "hdd"
    except OSError:
        pass
    # Partition'dan device'a çık: sda1 → sda
    ana = re.sub(r"\d+$", "", ad)
    if ana != ad:
        donme_yolu2 = Path("/sys/block/%s/queue/rotational" % ana)
        try:
            return "ssd" if donme_yolu2.read_text().strip() == "0" else "hdd"
        except OSError:
            pass
    return "disk"


def ozet(veri=None):
    """İnsan okunabilir kısa özet (log/watch için)."""
    if veri is None:
        veri = yukle()
    cpu = veri.get("cpu", {})
    ram = veri.get("ram", {})
    disk = veri.get("disk", [])
    kok = next((d for d in disk if d.get("baglama") == "/"), {})
    return (
        "host=%s | %s %dC | ram=%s | disk=/:%dMB/%dMB | "
        "kernel=%s | dagitim=%s | paket=%d"
    ) % (
        veri.get("hostname", "?"),
        cpu.get("mimari", "?"), cpu.get("cekirdek", 0),
        ram.get("sinif", "?"),
        kok.get("kullan_mb", 0), kok.get("toplam_mb", 0),
        veri.get("kernel", "?"),
        veri.get("dagitim", {}).get("ad", "?"),
        veri.get("kurulu_paket", 0),
    )


if __name__ == "__main__":
    import sys
    if "--tazele" in sys.argv:
        v = tazele()
        print("Tazelendi:", ozet(v))
    else:
        v = ogren()
        kaydet(v)
        print(ozet(v))
        print("\nJeton:", jeton(v))
        print("\nTam veri kaydedildi:", zeka.kayit(DOSYA))
