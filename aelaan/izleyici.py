"""Aelaan Dosya Beyini — bağımsız dosya izleme ve beyin modülü.

Her dosyanın SHA256 hash'i, boyutu, mtime, inode ve izinlerini kaydeder.
Önceki haliyle karşılaştırarak neyin değiştiğini, neyin eklendiğini veya
silindiğini Türkçe cümlelerle rapor eder.

YENİ ÖZELLİKLER (senden gelen talimatlara göre):
  * Bir dosya değiştiğinde sadece kayıt tutmaz, aynı zamanda "ne değişti,
    neden değişti, bu değişiklik ne kattı, hangi kod parçası bunu yaptı?"
    sorularını bekler.
  * Kod haritası: hangi dosya hangi kod parçasıyla ilişkilidir.
  * Kendi-tanımı statik değil: öğrendiklerine, yaptıklarına ve
    açıkladıklarına göre kendini yeniden yazar.
  * Açıklanmamış değişiklikler "bekleyenler" listesinde tutulur; raporda
    görünür ve kullanıcıdan açıklama istenir.

Kullanım::

    from aelaan.izleyici import AelaanBeyini
    beyin = AelaanBeyini()
    beyin.tarla(".")

    # Bir dosya değiştiğinde açıklama ekle:
    beyin.acikla_degisiklik(
        yol="aelaan/izleyici.py",
        neden="Yeni özellik eklendi: değişiklik açıklama sistemi",
        deger="Kullanıcıya neden değiştiğini sorabiliyor",
        kod_parcasi="AelaanBeyini.acikla_degisiklik",
    )

    print(beyin.bekleyen_aciklamalar())   # açıklanmayanlar
    print(beyin.kendi_tanimi())           # dinamik kendi-tanım

Kendi durumunu ``aelaan/beyin.json`` içinde, olay geçmişini
``aelaan/egitim.jsonl`` içinde saklar. Ana ``katalog.py`` sisteminden
bağımsızdır.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import stat
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from .imza import imzalar, karsilastir, etki_imzalari
except ImportError:  # doğrudan `python izleyici.py` ile çalıştırıldığında
    from imza import imzalar, karsilastir, etki_imzalari

KLASOR = Path(__file__).resolve().parent
KOK = KLASOR.parent
BEYIN_DOSYASI = KLASOR / "beyin.json"
EGITIM_DOSYASI = KLASOR / "egitim.jsonl"
KOD_HARITASI_DOSYASI = KLASOR / "kod_haritasi.json"
SOZLUK_DOSYASI = KLASOR / "sozluk.json"
AYAR_DOSYASI = KLASOR / "ayar.json"

CHUNK_BYTES = 1 << 20  # 1 MiB — büyük dosyaları belleğe yüklemeden hashler


def _gorele_yol(yol: str | Path) -> str:
    """Mutlak yolu KOK'a göre relative yapar. Taşınabilir kalıcı saklama için.

    Zaten göreli gelen yol KOK'a göre yazılmıştır; çalışma dizinine göre
    çözülmez (aksi halde `aelaan/` içinden çalışınca her yüklemede başa bir
    `aelaan/` daha eklenir).
    """
    p = Path(yol)
    if not p.is_absolute():
        return str(p)
    try:
        return str(p.resolve().relative_to(KOK))
    except ValueError:
        return str(yol)


def _mutlak_yol(yol: str | Path) -> Path:
    """Göreli yolu KOK'a göre mutlak yapar."""
    p = Path(yol)
    if p.is_absolute():
        return p
    return KOK / p


def simdi_iso() -> str:
    """Şu anki UTC zamanı ISO 8601 biçiminde."""
    return datetime.now(timezone.utc).isoformat()


def hash_dosya(yol: Path) -> Optional[str]:
    """Dosyanın SHA256 hash'ini döndürür; okunamazsa ``None``."""
    try:
        h = hashlib.sha256()
        with open(yol, "rb") as f:
            for parca in iter(lambda: f.read(CHUNK_BYTES), b""):
                h.update(parca)
        return h.hexdigest()
    except OSError:
        return None


def _sinif_def_say(dugum: ast.AST) -> tuple[int, int]:
    """(class sayısı, def sayısı); imza.imzalar() ile aynı yoldan gezer,
    böylece sinif + def == len(imzalar) olur."""
    sinif = fonk = 0
    for c in ast.iter_child_nodes(dugum):
        if isinstance(c, ast.ClassDef):
            sinif += 1
        elif isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fonk += 1
        else:
            continue
        s2, f2 = _sinif_def_say(c)
        sinif += s2
        fonk += f2
    return sinif, fonk


def dosya_turu(yol: Path) -> str:
    """'dosya', 'klasor' veya 'sembolik' döndürür."""
    try:
        if yol.is_symlink():
            return "sembolik"
        if yol.is_dir():
            return "klasor"
        if yol.is_file():
            return "dosya"
    except OSError:
        pass
    return "bilinmiyor"


@dataclass
class DosyaKaydi:
    """Tek bir dosyanın anlık görüntüsü."""

    yol: str
    hash_sha256: str
    boyut: int
    mtime: float
    inode: int
    mod: int
    tur: str
    son_guncelleme: str

    def degisti_mi(self, diger: "DosyaKaydi") -> bool:
        """İçerik veya boyut değiştiyse True."""
        return self.hash_sha256 != diger.hash_sha256 or self.boyut != diger.boyut

    def farklar(self, diger: "DosyaKaydi") -> List[str]:
        """Eski kayıtla karşılaştırıldığında değişen alanların Türkçe listesi."""
        cikti: List[str] = []
        if self.hash_sha256 != diger.hash_sha256:
            cikti.append("içerik (hash değişti)")
        if self.boyut != diger.boyut:
            cikti.append(f"boyut ({diger.boyut} bayt -> {self.boyut} bayt)")
        if self.mod != diger.mod:
            eski_mod = stat.filemode(diger.mod)
            yeni_mod = stat.filemode(self.mod)
            cikti.append(f"izinler ({eski_mod} -> {yeni_mod})")
        if self.tur != diger.tur:
            cikti.append(f"tür ({diger.tur} -> {self.tur})")
        return cikti

    def sozluk(self) -> Dict[str, Any]:
        """Kaydı JSON'a yazılabilir sözlüğe çevirir."""
        return asdict(self)


@dataclass
class Olay:
    """Bir dosya olay kaydı (egitim.jsonl'ye yazar)."""

    zaman: str
    olay: str  # "yeni", "degisti", "silindi", "ayni"
    yol: str
    farklar: List[str] = field(default_factory=list)
    onceki: Optional[Dict[str, Any]] = None
    yeni: Optional[Dict[str, Any]] = None

    def satir(self) -> str:
        """Olayı egitim.jsonl'ye eklenecek tek satırlık JSON metnine çevirir (Türkçe karakterler korunur)."""
        return json.dumps(asdict(self), ensure_ascii=False)


@dataclass
class DegisiklikKaydi:
    """Bir dosya değişikliği ve kullanıcının verdiği açıklama.

    ``neden``, ``deger_eklemesi`` ve ``kod_parcasi`` alanları
    kullanıcı tarafından ``acikla_degisiklik()`` ile doldurulur.
    """

    zaman: str
    yol: str
    onceki_hash: str
    yeni_hash: str
    farklar: List[str]
    neden: str = ""
    deger_eklemesi: str = ""
    kod_parcasi: str = ""
    aciklandi_mi: bool = False

    def sozluk(self) -> Dict[str, Any]:
        """Kaydı JSON'a yazılabilir sözlüğe çevirir."""
        return asdict(self)


@dataclass
class KodParcasi:
    """Bir dosya ile ilişkilendirilen kod parçası (fonksiyon, sınıf, modül)."""

    dosya_yolu: str
    kod_parcasi: str  # örn. "AelaanBeyini.acikla_degisiklik"
    aciklama: str = ""  # bu kod parçası ne işe yarar?
    eklenme_zamani: str = field(default_factory=simdi_iso)

    def sozluk(self) -> Dict[str, Any]:
        """Kaydı JSON'a yazılabilir sözlüğe çevirir."""
        return asdict(self)


# --------------------------------------------------------------------------- Ana beyin


class AelaanBeyini:
    """Dosya izleme beyni.

    ``beyin_dosya`` ve ``egitim_dosya`` varsa onları kullanır; yoksa
    sınıf sabitleriyle ``aelaan/`` altında çalışır.
    """

    def __init__(
        self,
        beyin_dosya: Optional[Path] = None,
        egitim_dosya: Optional[Path] = None,
        kod_haritasi_dosya: Optional[Path] = None,
        sozluk_dosya: Optional[Path] = None,
        ayar_dosya: Optional[Path] = None,
    ) -> None:
        """Dosya yollarını ayarlar, bellekteki durumu boş kurar ve diskteki beyini yükler.

        Yol parametreleri verilmezse sınıf sabitleri (aelaan/ altındaki dosyalar)
        kullanılır; testlerde bu parametrelerle geçici bir dizine yönlendirilir.
        Son adımda _yukle() çağrılır, yani nesne oluşur oluşmaz önceki durumu taşır.
        """
        self.beyin_dosya = Path(beyin_dosya) if beyin_dosya else BEYIN_DOSYASI
        self.egitim_dosya = Path(egitim_dosya) if egitim_dosya else EGITIM_DOSYASI
        self.kod_haritasi_dosya = (
            Path(kod_haritasi_dosya)
            if kod_haritasi_dosya
            else KOD_HARITASI_DOSYASI
        )
        self.sozluk_dosya = Path(sozluk_dosya) if sozluk_dosya else SOZLUK_DOSYASI
        self.ayar_dosya = Path(ayar_dosya) if ayar_dosya else AYAR_DOSYASI
        self.dosyalar: Dict[str, DosyaKaydi] = {}
        self.degisiklikler: Dict[str, DegisiklikKaydi] = {}
        self.kod_haritasi: Dict[str, List[KodParcasi]] = {}
        self.beyin_envanter: Dict[str, Dict[str, Any]] = {}
        self.sozluk: Dict[str, Any] = {"cekirdek": [], "aday": {}}
        self.ayar: Dict[str, Any] = {"her_dongude_def": 5}
        self.istatistik: Dict[str, int] = {
            "toplam_tarama": 0,
            "toplam_degisiklik": 0,
            "toplam_yeni": 0,
            "toplam_silinen": 0,
            "toplam_aciklama": 0,
        }
        self.son_tarama: Optional[str] = None
        # (yol, hash) -> bu süreçte "dosya_bozuk" olayı zaten yazıldı
        self._bozuk_bildirilen: set = set()
        self._yukle()

    # --------------------------------------------------------------- kalıcılık

    def _yukle(self) -> None:
        """Diskten beyini yükler; yoksa veya boşsa sıfırdan başlar."""
        if not self.beyin_dosya.exists():
            self._kaydet()
            return
        try:
            icerik = self.beyin_dosya.read_text(encoding="utf-8").strip()
            if not icerik:
                self._kaydet()
                return
            veri = json.loads(icerik)
            # Eski mutlak yolları görele çevir (geriye dönük uyumluluk)
            raw_dosyalar = veri.get("dosyalar", {})
            self.dosyalar = {}
            for k, v in raw_dosyalar.items():
                v["yol"] = _gorele_yol(k)  # anahtar mutlak ve güvenilir; iç yol onarılır
                self.dosyalar[k] = DosyaKaydi(**v)
            raw_degisiklikler = veri.get("degisiklikler", {})
            self.degisiklikler = {}
            for k, v in raw_degisiklikler.items():
                v["yol"] = _gorele_yol(k)
                self.degisiklikler[k] = DegisiklikKaydi(**v)
            self.istatistik = veri.get("istatistik", self.istatistik)
            self.beyin_envanter = veri.get("envanter", {})
            self.son_tarama = veri.get("son_tarama")
        except (ValueError, OSError, TypeError):
            yedek = str(self.beyin_dosya) + ".bozuk"
            try:
                os.replace(str(self.beyin_dosya), yedek)
            except OSError:
                pass
            self._kaydet()
        self._kod_haritasi_yukle()
        self._sozluk_yukle()
        self._ayar_yukle()

    def _kod_haritasi_yukle(self) -> None:
        """Kod haritası dosyasını okur."""
        if not self.kod_haritasi_dosya.exists():
            return
        try:
            icerik = self.kod_haritasi_dosya.read_text(encoding="utf-8").strip()
            if not icerik:
                return
            veri = json.loads(icerik)
            self.kod_haritasi = {}
            for k, v in veri.get("kod_haritasi", {}).items():
                k = str(_mutlak_yol(k))  # bellekte mutlak; diske göreli yazılır
                parcalar = []
                for p in v:
                    p = dict(p)
                    p["dosya_yolu"] = str(_mutlak_yol(p.get("dosya_yolu", k)))
                    parcalar.append(KodParcasi(**p))
                self.kod_haritasi[k] = parcalar
        except (ValueError, OSError, TypeError):
            pass

    def _kaydet(self) -> None:
        """Mevcut durumu atomik olarak diske yazar."""
        veri = {
            "versiyon": "1.1.0",
            "olusturma": self.son_tarama or simdi_iso(),
            "son_tarama": self.son_tarama,
            "envanter": self.beyin_envanter,
            "dosyalar": {
                k: self._dosya_kaydi_sozluk(v) for k, v in self.dosyalar.items()
            },
            "degisiklikler": {
                k: self._degisiklik_sozluk(v) for k, v in self.degisiklikler.items()
            },
            "istatistik": self.istatistik,
            "sozluk": self.sozluk,
            "ayar": self.ayar,
        }
        gecici = self.beyin_dosya.with_suffix(".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1),
                          encoding="utf-8")
        os.replace(gecici, self.beyin_dosya)
        self._kod_haritasi_kaydet()
        self._sozluk_kaydet()

    def _dosya_kaydi_sozluk(self, k: DosyaKaydi) -> Dict[str, Any]:
        """DosyaKaydi'ni sözlüğe çevirir; 'yol' alanını KOK'a göre göreli yazar (taşınabilir saklama)."""
        d = k.sozluk()
        d["yol"] = _gorele_yol(d.get("yol", k.yol))
        return d

    def _degisiklik_sozluk(self, d: DegisiklikKaydi) -> Dict[str, Any]:
        """DegisiklikKaydi'ni sözlüğe çevirir; 'yol' alanını KOK'a göre göreli yazar."""
        s = d.sozluk()
        s["yol"] = _gorele_yol(s.get("yol", d.yol))
        return s

    def _kod_haritasi_kaydet(self) -> None:
        """Kod haritasını diske yazar."""
        veri = {
            "kod_haritasi": {
                _gorele_yol(k): [self._kod_parcasi_sozluk(p) for p in v]
                for k, v in self.kod_haritasi.items()
            }
        }
        gecici = self.kod_haritasi_dosya.with_suffix(".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1),
                          encoding="utf-8")
        os.replace(gecici, self.kod_haritasi_dosya)

    def _sozluk_yukle(self) -> None:
        """Sözlük dosyasını okur."""
        if not self.sozluk_dosya.exists():
            self._sozluk_kaydet()
            return
        try:
            icerik = self.sozluk_dosya.read_text(encoding="utf-8").strip()
            if not icerik:
                self._sozluk_kaydet()
                return
            veri = json.loads(icerik)
            self.sozluk = {
                "cekirdek": list(veri.get("cekirdek", [])),
                "aday": dict(veri.get("aday", {})),
            }
        except (ValueError, OSError, TypeError):
            yedek = str(self.sozluk_dosya) + ".bozuk"
            try:
                os.replace(str(self.sozluk_dosya), yedek)
            except OSError:
                pass
            self._sozluk_kaydet()

    def _sozluk_kaydet(self) -> None:
        """Sözlük dosyasını diske yazar."""
        veri = {"cekirdek": self.sozluk["cekirdek"], "aday": self.sozluk["aday"]}
        gecici = self.sozluk_dosya.with_suffix(".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1),
                          encoding="utf-8")
        os.replace(gecici, self.sozluk_dosya)

    def _ayar_yukle(self) -> None:
        """Ayar dosyasını okur."""
        if not self.ayar_dosya.exists():
            self._ayar_kaydet()
            return
        try:
            icerik = self.ayar_dosya.read_text(encoding="utf-8").strip()
            if not icerik:
                self._ayar_kaydet()
                return
            self.ayar = json.loads(icerik)
        except (ValueError, OSError, TypeError):
            yedek = str(self.ayar_dosya) + ".bozuk"
            try:
                os.replace(str(self.ayar_dosya), yedek)
            except OSError:
                pass
            self._ayar_kaydet()

    def _ayar_kaydet(self) -> None:
        """Ayar dosyasını diske yazar."""
        gecici = self.ayar_dosya.with_suffix(".tmp")
        gecici.write_text(json.dumps(self.ayar, ensure_ascii=False, indent=1),
                          encoding="utf-8")
        os.replace(gecici, self.ayar_dosya)

    def _kod_parcasi_sozluk(self, p: KodParcasi) -> Dict[str, Any]:
        """KodParcasi'ni sözlüğe çevirir; 'dosya_yolu' alanını KOK'a göre göreli yazar."""
        s = p.sozluk()
        s["dosya_yolu"] = _gorele_yol(s.get("dosya_yolu", p.dosya_yolu))
        return s

    def _olay_yaz(self, olay: Olay) -> None:
        """Bir olayı egitim.jsonl'ye ekler."""
        try:
            with open(self.egitim_dosya, "a", encoding="utf-8") as f:
                f.write(olay.satir() + "\n")
        except OSError:
            pass


    # --------------------------------------------------------------- tarama

    def tek_dosya_kaydi(self, yol: str | Path) -> Optional[DosyaKaydi]:
        """Tek bir dosyanın anlık görüntüsünü üretir."""
        p = Path(yol)
        try:
            istat = p.stat()
        except OSError:
            return None
        digest = hash_dosya(p) if p.is_file() else ""
        return DosyaKaydi(
            yol=str(p.resolve()),
            hash_sha256=digest,
            boyut=istat.st_size,
            mtime=istat.st_mtime,
            inode=istat.st_ino,
            mod=istat.st_mode,
            tur=dosya_turu(p),
            son_guncelleme=simdi_iso(),
        )

    def tarla(self, klasor: str | Path) -> Dict[str, Any]:
        """Verilen klasörü (ve altını) tarar, değişiklikleri kaydeder.

        Döner: {"yeni": [...], "degisti": [...], "silindi": [...], "ayni": [...]}
        """
        kok = Path(klasor).resolve()
        if not kok.exists():
            raise FileNotFoundError(f"klasör bulunamadı: {kok}")

        onceki_yollar = set(self.dosyalar.keys())
        guncel_yollar: set[str] = set()

        yeni: List[str] = []
        degisti: List[str] = []
        ayni: List[str] = []
        def_eklendi: List[str] = []
        def_silindi: List[str] = []
        def_degisti: List[str] = []
        def_yeniden_adlandi: List[tuple[str, str]] = []

        for dosya in kok.rglob("*.py"):
            try:
                yol_str = str(dosya.resolve())
            except OSError:
                continue

            # Haric tutulacak dizinler ve uzantilar (Adim 3)
            parcalar = dosya.parts
            if any(p in ("__pycache__", ".git") for p in parcalar):
                continue
            if dosya.name.endswith((".log", ".jsonl")):
                continue
            if "world" in parcalar:
                continue

            guncel_yollar.add(yol_str)

            kayit = self.tek_dosya_kaydi(dosya)
            if kayit is None:
                continue

            if yol_str not in self.dosyalar:
                self.dosyalar[yol_str] = kayit
                yeni.append(yol_str)
                self._olay_yaz(Olay(
                    zaman=simdi_iso(), olay="yeni", yol=yol_str,
                    yeni=kayit.sozluk(),
                ))
                self.istatistik["toplam_yeni"] += 1
                if dosya.suffix == ".py":
                    self._def_degisiklik_analiz_et(yol_str, dosya)
            else:
                eski = self.dosyalar[yol_str]
                if kayit.degisti_mi(eski):
                    self.dosyalar[yol_str] = kayit
                    degisti.append(yol_str)

                    # .py dosyaları için AST tabanli def seviyesinde analiz
                    if dosya.suffix == ".py":
                        def_olaylar = self._def_degisiklik_analiz_et(
                            yol_str, dosya
                        )
                        def_eklendi.extend(def_olaylar.get("eklendi", []))
                        def_silindi.extend(def_olaylar.get("silindi", []))
                        def_degisti.extend(def_olaylar.get("degisti", []))
                        def_yeniden_adlandi.extend(
                            def_olaylar.get("yeniden_adlandi", [])
                        )

                    # Açıklanmamış değişiklik kaydı oluştur
                    self.degisiklikler[yol_str] = DegisiklikKaydi(
                        zaman=simdi_iso(),
                        yol=yol_str,
                        onceki_hash=eski.hash_sha256,
                        yeni_hash=kayit.hash_sha256,
                        farklar=kayit.farklar(eski),
                        neden="",
                        deger_eklemesi="",
                        kod_parcasi="",
                        aciklandi_mi=False,
                    )
                    self._olay_yaz(Olay(
                        zaman=simdi_iso(), olay="degisti", yol=yol_str,
                        farklar=kayit.farklar(eski),
                        onceki=eski.sozluk(), yeni=kayit.sozluk(),
                    ))
                    self.istatistik["toplam_degisiklik"] += 1
                else:
                    ayni.append(yol_str)
                    # Envanteri hiç kurulmamış eski kayıtları iyileştir
                    if dosya.suffix == ".py" and yol_str not in self.beyin_envanter:
                        self._def_degisiklik_analiz_et(yol_str, dosya)

        # 2) Sadece taranan kökün altındaki kayıtlar "silindi" sayılabilir;
        # dar bir klasör taramak, dışarıdaki dosyaları silinmiş göstermemeli.
        silinen = {
            y for y in onceki_yollar - guncel_yollar
            if Path(y).is_relative_to(kok)
        }
        for yol in silinen:
            eski = self.dosyalar.pop(yol, None)
            self.degisiklikler.pop(yol, None)
            self.beyin_envanter.pop(yol, None)
            if eski is not None:
                self._olay_yaz(Olay(
                    zaman=simdi_iso(), olay="silindi", yol=yol,
                    onceki=eski.sozluk(),
                ))
                self.istatistik["toplam_silinen"] += 1

        self.son_tarama = simdi_iso()
        self.istatistik["toplam_tarama"] += 1
        self._kaydet()

        return {
            "klasor": str(kok),
            "yeni": yeni,
            "degisti": degisti,
            "silindi": sorted(silinen),
            "ayni": ayni,
            "def_eklendi": def_eklendi,
            "def_silindi": def_silindi,
            "def_degisti": def_degisti,
            "def_yeniden_adlandi": def_yeniden_adlandi,
            "toplam": len(guncel_yollar),
        }

    # --------------------------------------------------------------- açıklama

    def _def_degisiklik_analiz_et(self, yol_str: str, dosya: Path) -> Dict[str, Any]:
        """Bir .py dosyasindaki def degisikliklerini AST tabanli analiz eder.

        Döner: {"eklendi": [...], "silindi": [...], "degisti": [...],
                "yeniden_adlandi": [(eski_ad, yeni_ad), ...]}
        """
        sonuc = {"eklendi": [], "silindi": [], "degisti": [], "yeniden_adlandi": []}

        try:
            kaynak = dosya.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            # okunamayan / UTF-8 olmayan dosya taramayı düşürmemeli
            return sonuc

        try:
            yeni_imzalar = imzalar(kaynak)
        except (SyntaxError, ValueError):  # ValueError: py<3.12'de null byte
            # Parse hatasi: dosya_bozuk olayı yaz, eski imzaları koru.
            # Aynı içerik için her taramada tekrar yazılmaz.
            kayit = self.dosyalar.get(yol_str)
            anahtar = (yol_str, kayit.hash_sha256 if kayit else "")
            if anahtar not in self._bozuk_bildirilen:
                self._bozuk_bildirilen.add(anahtar)
                self._olay_yaz(Olay(
                    zaman=simdi_iso(), olay="dosya_bozuk", yol=yol_str,
                    farklar=["parse_hatasi"],
                ))
            return sonuc

        # Envanterden eski imzaları al
        envanter_girdisi = self.beyin_envanter.get(yol_str)
        if envanter_girdisi is None:
            # İlk görülen dosya (ya da envanteri hiç kurulmamış eski kayıt):
            # karşılaştıracak eski imza yok, bu yüzden "eklendi" raporlanmaz;
            # sadece envanter kurulur.
            self._envanter_kur(yol_str, kaynak, yeni_imzalar)
            return sonuc

        eski_imzalar = envanter_girdisi.get("imzalar", {})
        karsilama = karsilastir(eski_imzalar, yeni_imzalar)

        sonuc["eklendi"] = karsilama["eklendi"]
        sonuc["silindi"] = karsilama["silindi"]
        sonuc["degisti"] = karsilama["degisti"]
        sonuc["yeniden_adlandi"] = karsilama["yeniden_adlandi"]

        # Envanteri guncelle
        envanter_girdisi["imzalar"] = yeni_imzalar
        envanter_girdisi["sinif"], envanter_girdisi["def"] = _sinif_def_say(
            ast.parse(kaynak))
        envanter_girdisi["durum"] = "degisti" if any(
            karsilama[k] for k in ("eklendi", "silindi", "degisti", "yeniden_adlandi")
        ) else "ayni"

        # Etki imzasi (Adim 5)
        etki_bilgisi = {}
        try:
            etki_bilgisi = etki_imzalari(kaynak)
            envanter_girdisi.setdefault("etki", {}).update(etki_bilgisi)
        except Exception:
            pass

        # Aday terim takibi (Adim 6); sözlük tarama sonunda _kaydet() ile yazılır
        self._guncelle_aday_terimler(etki_bilgisi, kaydet=False)

        return sonuc

    def _envanter_kur(
        self, yol_str: str, kaynak: str, imzalar_: Dict[str, str]
    ) -> None:
        """Bir .py dosyasının envanter girdisini ilk kez kurar (imza + etki)."""
        sinif, fonk = _sinif_def_say(ast.parse(kaynak))
        girdi: Dict[str, Any] = {
            "sinif": sinif,
            "def": fonk,
            "imzalar": imzalar_,
            "etki": {},
            "durum": "bekliyor",
        }
        try:
            etki_bilgisi = etki_imzalari(kaynak)
            girdi["etki"] = etki_bilgisi
            self._guncelle_aday_terimler(etki_bilgisi, kaydet=False)
        except Exception:
            pass
        self.beyin_envanter[yol_str] = girdi

    def _guncelle_aday_terimler(
        self, etki_bilgisi: Dict[str, Any], kaydet: bool = True
    ) -> None:
        """Etki imzasindaki okur/yazar isimlerini aday sozluklerine ekler.

        Tek harfli ve gecici adlar (i, x, tmp) atilir. Bir isim 5 farkli
        def'de gectiginde cikirdek'e terfi edilir.
        """
        GEICI = {"i", "x", "tmp", "temp", "data", "self", "cls"}
        ESIGI = 5

        for def_adi, etki in etki_bilgisi.items():
            for lst in ("okur", "yazar"):
                for ad in etki.get(lst, []):
                    if len(ad) <= 1 or ad in GEICI or ad.startswith("_"):
                        continue
                    if ad in self.sozluk["cekirdek"]:
                        continue
                    aday = self.sozluk["aday"].setdefault(ad, {"sayi": 0, "defler": []})
                    if def_adi not in aday["defler"]:
                        aday["defler"].append(def_adi)
                        aday["sayi"] = len(aday["defler"])
                        if aday["sayi"] >= ESIGI and ad not in self.sozluk["cekirdek"]:
                            self.sozluk["cekirdek"].append(ad)
                            del self.sozluk["aday"][ad]
        if kaydet:
            self._sozluk_kaydet()


    def acikla_degisiklik(
        self,
        yol: str | Path,
        neden: str,
        deger_eklemesi: str,
        kod_parcasi: str = "",
    ) -> bool:
        """Bir dosya değişikliğini kullanıcıyla açıkladır.

        ``neden``: değişikliğin sebebi (Türkçe)
        ``deger_eklemesi``: değişiklik ne kattı, neyi iyileştirdi (Türkçe)
        ``kod_parcasi``: hangi kod parçası bu değişikliği yaptı (örn.
        "AelaanBeyini.acikla_degisiklik")

        Döner: True ise açıklama kaydedildi, False ise dosya/değişiklik
        bulunamadı.
        """
        hedef = str(Path(yol).resolve())
        degisiklik = self.degisiklikler.get(hedef)
        if degisiklik is None:
            return False

        degisiklik.neden = neden
        degisiklik.deger_eklemesi = deger_eklemesi
        degisiklik.kod_parcasi = kod_parcasi
        degisiklik.aciklandi_mi = True
        degisiklik.zaman = simdi_iso()

        self._olay_yaz(Olay(
            zaman=simdi_iso(),
            olay="aciklama_eklendi",
            yol=hedef,
            farklar=[
                f"neden: {neden}",
                f"değer: {deger_eklemesi}",
                f"kod: {kod_parcasi or '(belirtilmemiş)'}",
            ],
        ))
        self.istatistik["toplam_aciklama"] += 1
        self._kaydet()
        return True

    def gozlem_kaydet(
        self,
        kod_parcasi: str,
        once_durum: Dict[str, float],
        sonra_durum: Dict[str, float],
        basarili_mi: bool = True,
    ) -> bool:
        """Bir def'ın kullanımını gözlemler ve kaydeder (Adım 9).

        ``once_durum`` ve ``sonra_durum``: {"energy": 100.0, "hunger": 10.0} gibi.
        ``basarili_mi``: işlem başarılı mı?

        Envanterde def başına denendi sayısı ve ortalama farkı tutar.
        Durum ilerlemesi: biliyor -> denedi -> ogren.
        """
        for dosya_yolu, girdi in self.beyin_envanter.items():
            imzalar = girdi.get("imzalar", {})
            if kod_parcasi not in imzalar:
                continue
            gozlemler = girdi.setdefault("gozlemler", {})
            if kod_parcasi not in gozlemler:
                gozlemler[kod_parcasi] = {
                    "denendi": 0,
                    "toplam_fark": 0.0,
                    "ortalama_fark": 0.0,
                    "basarili": 0,
                    "durum": "biliyor",
                }
            g = gozlemler[kod_parcasi]
            g["denendi"] += 1
            if basarili_mi:
                g["basarili"] += 1
            # Farkı hesapla: her bir ortak anahtar için son - once
            fark_toplam = 0.0
            fark_sayi = 0
            for anahtar in once_durum:
                if anahtar in sonra_durum:
                    fark = sonra_durum[anahtar] - once_durum[anahtar]
                    fark_toplam += fark
                    fark_sayi += 1
            if fark_sayi > 0:
                g["toplam_fark"] += fark_toplam / fark_sayi
                g["ortalama_fark"] = g["toplam_fark"] / g["denendi"]
            # Durum ilerlemesi
            if g["denendi"] >= 1:
                g["durum"] = "denedi"
            if g["denendi"] >= 3 and abs(g["ortalama_fark"]) > 0.01:
                g["durum"] = "ogren"
            self._kaydet()
            return True
        return False

    def bekleyen_aciklamalar(self) -> List[DegisiklikKaydi]:
        """Henüz açıklanmamış değişiklikleri döndürür."""
        return [
            d for d in self.degisiklikler.values()
            if not d.aciklandi_mi
        ]

    def kod_harita_ekle(
        self,
        dosya_yolu: str | Path,
        kod_parcasi: str,
        aciklama: str = "",
    ) -> None:
        """Bir dosyayı bir kod parçasıyla ilişkilendirir.

        Örnek::
            beyin.kod_harita_ekle(
                "aelaan/izleyici.py",
                "AelaanBeyini.acikla_degisiklik",
                "Değişiklik açıklamalarını kaydeder",
            )
        """
        hedef = str(Path(dosya_yolu).resolve())
        parca = KodParcasi(
            dosya_yolu=hedef,
            kod_parcasi=kod_parcasi,
            aciklama=aciklama,
        )
        mevcut = self.kod_haritasi.setdefault(hedef, [])
        if any(p.kod_parcasi == kod_parcasi for p in mevcut):
            return
        mevcut.append(parca)
        self._kod_haritasi_kaydet()

    def kod_parcalari(self, dosya_yolu: str | Path) -> List[KodParcasi]:
        """Belirli bir dosyaya ilişkin kod parçalarını döndürür."""
        hedef = str(Path(dosya_yolu).resolve())
        return self.kod_haritasi.get(hedef, [])

    def dinamik_kendi_tanimi(self) -> str:
        """Öğrendiklerine göre kendini yeniden yazan Türkçe metin."""
        satirlar: List[str] = []
        satirlar.append("Ben Aelaan Dosya Beyiniyim. Sürüm 1.1.0.")
        satirlar.append("")

        satirlar.append("Ne biliyorum:")
        satirlar.append(f"  * {len(self.dosyalar)} dosyayı katalogladım.")
        satirlar.append(
            f"  * {self.istatistik['toplam_tarama']} kez tarama yaptım."
        )
        satirlar.append(
            f"  * {self.istatistik['toplam_degisiklik']} değişiklik gördüm, "
            f"{self.istatistik['toplam_aciklama']} tanesini açıkladım."
        )
        satirlar.append("")

        toplam_parca = sum(len(v) for v in self.kod_haritasi.values())
        if toplam_parca > 0:
            satirlar.append("Kod haritam (hangi dosya hangi kod parçasıyla ilişkilidir):")
            for dosya_yolu, parcalar in sorted(self.kod_haritasi.items()):
                kisa_yol = dosya_yolu.replace(str(KLASOR) + "/", "")
                satirlar.append(f"  * {kisa_yol}:")
                for p in parcalar:
                    satirlar.append(f"      - {p.kod_parcasi}: {p.aciklama or '(açıklama yok)'}")
            satirlar.append("")

        bekleyen = self.bekleyen_aciklamalar()
        if bekleyen:
            satirlar.append("Henüz açıklamamı istediğim değişiklikler:")
            for d in bekleyen:
                satirlar.append(f"  * {d.yol}: {', '.join(d.farklar)}")
            satirlar.append("")
        else:
            satirlar.append("Tüm değişiklikler açıklanmış durumda.")
            satirlar.append("")

        aciklanmis = [
            d for d in self.degisiklikler.values()
            if d.aciklandi_mi
        ]
        if aciklanmis:
            son = sorted(aciklanmis, key=lambda d: d.zaman)[-1]
            satirlar.append("En son açıkladığım değişiklik:")
            satirlar.append(f"  * Dosya: {son.yol}")
            satirlar.append(f"  * Neden: {son.neden}")
            satirlar.append(f"  * Değer: {son.deger_eklemesi}")
            satirlar.append(f"  * Kod: {son.kod_parcasi or '(belirtilmemiş)'}")
            satirlar.append("")

        satirlar.append(
            "Durumu 'aelaan/beyin.json' içinde, olay geçmişini "
            "'aelaan/egitim.jsonl' içinde, kod haritamı "
            "'aelaan/kod_haritasi.json' içinde saklarım. "
            "Ana katalog sisteminden bağımsız çalışırım ve kendi içinde "
            "gelişebilirim."
        )
        return "\n".join(satirlar)

    def oneriyi_ekle(
        self,
        neden: str,
        deger: str,
        kod_parcasi: str,
        patch_icerik: str,
        dosya_adi: str | None = None,
    ) -> str:
        """Bir değişiklik önerisini aelaan/oneriler/ içine yazar (Adım 11).

        Üstad kendi kodunu doğrudan değiştirmemelidir. Bu metot öneriyi
        bir patch dosyası olarak kaydeder; `oneriyi_uygula()` ile uygulanır.

        Döner: kaydedilen patch dosyasının yolu.
        """
        oneriler_dir = KLASOR / "oneriler"
        oneriler_dir.mkdir(exist_ok=True)

        if dosya_adi is None:
            dosya_adi = (
                f"oneriler_{simdi_iso().replace(':', '-').replace('.', '-')}.patch"
            )

        patch_yolu = oneriler_dir / dosya_adi
        patch_icerigi = (
            f"# Aelaan Değişiklik Önerisi\n"
            f"# Zaman: {simdi_iso()}\n"
            f"# Neden: {neden}\n"
            f"# Değer: {deger}\n"
            f"# Kod parçası: {kod_parcasi}\n"
            f"# ----\n"
            f"{patch_icerik}\n"
        )
        patch_yolu.write_text(patch_icerigi, encoding="utf-8")
        self._olay_yaz(Olay(
            zaman=simdi_iso(),
            olay="oneriyi_ekle",
            yol=str(patch_yolu),
            farklar=[f"neden: {neden}", f"değer: {deger}", f"kod: {kod_parcasi}"],
        ))
        self.istatistik["toplam_oneri"] = self.istatistik.get("toplam_oneri", 0) + 1
        self._kaydet()
        return str(patch_yolu)

    def oneriyi_uygula(self, patch_yolu: str | Path) -> bool:
        """Bir patch dosyasını okur, uygular ve tarla() çağırır (Adım 11).

        Uygulandıktan sonra tarla() çalıştırılır ve neden/değer notu
        istenir (patch dosyasının üst kısmındaki yorum satırlarından
        okunur).

        Döner: True ise uygulama başarılı, False ise hata.
        """
        patch_yolu = Path(patch_yolu)
        if not patch_yolu.exists():
            return False

        try:
            icerik = patch_yolu.read_text(encoding="utf-8")
        except OSError:
            return False

        # Patch içeriğini yorum satırlarından ayır
        satirlar = icerik.splitlines()
        kod_baslangici = None
        for i, satir in enumerate(satirlar):
            if satir == "# ----":
                kod_baslangici = i + 1
                break

        if kod_baslangici is None:
            return False

        patch_govde = "\n".join(satirlar[kod_baslangici:])

        # Patch'i uygula: basitçe dosya üzerine yaz (patch dosyasının adı
        # hedef dosyayı içermeli, örn. "aelaan_izleyici.py.patch")
        hedef_adi = patch_yolu.stem
        if hedef_adi.startswith("oneriler_"):
            hedef_adi = hedef_adi[len("oneriler_"):]
        if not hedef_adi.endswith(".py"):
            hedef_adi += ".py"

        hedef_yolu = KLASOR / hedef_adi
        if not hedef_yolu.exists():
            return False

        try:
            hedef_yolu.write_text(patch_govde, encoding="utf-8")
        except OSError:
            return False

        # Uygulandıktan sonra tarla() çağır
        self.tarla(str(KLASOR))
        self._olay_yaz(Olay(
            zaman=simdi_iso(),
            olay="oneriyi_uygula",
            yol=str(patch_yolu),
            farklar=[f"hedef: {hedef_yolu}"],
        ))
        self._kaydet()
        return True

    # --------------------------------------------------------------- raporlama

    def rapor_metni(self) -> str:
        """Son taramanın Türkçe özet raporu."""
        satirlar: List[str] = []
        try:
            import aelaan
            surum = aelaan.__version__
        except Exception:
            surum = "1.1.0"
        satirlar.append(f"=== Aelaan Dosya Beyini Raporu ===")
        satirlar.append(f"Sürüm: {surum}")
        satirlar.append(f"Beyin dosyası: {self.beyin_dosya}")
        satirlar.append(f"Son tarama: {self.son_tarama or 'yok'}")
        satirlar.append("")
        satirlar.append(
            f"Toplam kataloglanan dosya: {len(self.dosyalar)}"
        )
        satirlar.append(
            f"Tarama sayısı: {self.istatistik['toplam_tarama']} | "
            f"Yeni: {self.istatistik['toplam_yeni']} | "
            f"Değişen: {self.istatistik['toplam_degisiklik']} | "
            f"Silinen: {self.istatistik['toplam_silinen']} | "
            f"Açıklanan: {self.istatistik['toplam_aciklama']}"
        )
        satirlar.append("")

        # Bekleyen açıklamalar
        bekleyen = self.bekleyen_aciklamalar()
        if bekleyen:
            satirlar.append("⚠ Açıklamamı bekleyen değişiklikler:")
            for d in bekleyen:
                satirlar.append(
                    f"  * {d.yol} → {', '.join(d.farklar)}"
                )
            satirlar.append(
                "  Bu değişiklikleri açıklamak için: "
                "beyin.acikla_degisiklik(yol, neden, deger, kod_parcasi)"
            )
            satirlar.append("")

        try:
            son_olaylar = self.egitim_dosya.read_text(
                encoding="utf-8").strip().splitlines()[-5:]
        except (OSError, FileNotFoundError):
            son_olaylar = []

        if son_olaylar:
            satirlar.append("Son olaylar:")
            for satir in son_olaylar:
                try:
                    olay = json.loads(satir)
                except ValueError:
                    continue
                if olay["olay"] == "yeni":
                    satirlar.append(f"  [YENİ] {olay['yol']}")
                elif olay["olay"] == "degisti":
                    fark = ", ".join(olay.get("farklar", []))
                    satirlar.append(f"  [DEĞİŞTİ] {olay['yol']} → {fark}")
                elif olay["olay"] == "silindi":
                    satirlar.append(f"  [SİLİNDİ] {olay['yol']}")
        else:
            satirlar.append("Henüz olay kaydı yok.")

        satirlar.append("")
        satirlar.append(self.dinamik_kendi_tanimi())
        return "\n".join(satirlar)

    def rapor_et(self) -> None:
        """Raporu standart çıktıya yazar."""
        print(self.rapor_metni())

    # --------------------------------------------------------------- introspection

    def kendi_tanimi(self) -> str:
        """Beyinin kendini anlattığı Türkçe metin."""
        return (
            "Ben Aelaan Dosya Beyiniyim. Sürüm 1.0.0.\n"
            "Görevüm: verilen klasör altındaki dosyaları kataloglamak, "
            "SHA256 hash'lerini, boyutlarını ve izinlerini takip etmek.\n"
            "Bir dosya değiştiğinde neyin değiştiğini (içerik, boyut, izin, tür) "
            "Türkçe cümlelerle rapor ederim.\n"
            "Durumu 'aelaan/beyin.json' içinde, olay geçmişini "
            "'aelaan/egitim.jsonl' içinde saklarım.\n"
            "Ana katalog sisteminden bağımsız çalışırım ve kendi içinde "
            "gelişebilirim."
        )

    def dosya_gecmisi(self, yol: str | Path) -> List[Dict[str, Any]]:
        """Belirli bir dosyanın olay geçmişini döndürür."""
        hedef = str(Path(yol).resolve())
        sonuc: List[Dict[str, Any]] = []
        try:
            for satir in self.egitim_dosya.read_text(
                    encoding="utf-8").splitlines():
                try:
                    olay = json.loads(satir)
                except ValueError:
                    continue
                if olay.get("yol") == hedef:
                    sonuc.append(olay)
        except (OSError, FileNotFoundError):
            pass
        return sonuc


# --------------------------------------------------------------------------- CLI


def _main() -> int:
    """Komut satırı girişi: klasörü tarar, bayrağa göre çıktı verir, çıkış kodu döndürür.

    --rapor Türkçe raporu, --kendi-tanimi dinamik kendi-tanımı, --bekleyen açıklaması
    bekleyen değişiklikleri, --kod-harita kod haritasını yazdırır. Bayrak yoksa
    yeni/değişen/silinen sayılarını içeren kısa bir özet basar.
    """
    import argparse

    ap = argparse.ArgumentParser(description="Aelaan Dosya Beyini")
    ap.add_argument("klasor", nargs="?", default=".",
                    help="Taranacak klasör (varsayılan: .)")
    ap.add_argument("--rapor", action="store_true",
                    help="Türkçe raporu yazdır")
    ap.add_argument("--kendi-tanimi", action="store_true",
                    help="Beyinin dinamik kendi-tanımını yazdır")
    ap.add_argument("--bekleyen", action="store_true",
                    help="Açıklamamı bekleyen değişiklikleri listele")
    ap.add_argument("--kod-harita", action="store_true",
                    help="Kod haritasını yazdır")
    args = ap.parse_args()

    beyin = AelaanBeyini()
    sonuc = beyin.tarla(args.klasor)

    if args.kendi_tanimi:
        print(beyin.dinamik_kendi_tanimi())
        return 0

    if args.bekleyen:
        bekleyen = beyin.bekleyen_aciklamalar()
        if not bekleyen:
            print("Açıklamamı bekleyen değişiklik yok.")
        else:
            print("Açıklamamı bekleyen değişiklikler:")
            for d in bekleyen:
                print(f"  * {d.yol} → {', '.join(d.farklar)}")
        return 0

    if args.kod_harita:
        if not beyin.kod_haritasi:
            print("Henüz kod haritası yok.")
        else:
            print("Kod haritası:")
            for dosya, parcalar in sorted(beyin.kod_haritasi.items()):
                kisa = dosya.replace(str(KLASOR) + "/", "")
                print(f"  {kisa}:")
                for p in parcalar:
                    print(f"    - {p.kod_parcasi}: {p.aciklama or '(yok)'}")
        return 0

    if args.rapor:
        beyin.rapor_et()
        return 0

    # Kısa özet
    print(f"Tarama bitti: {sonuc['klasor']}")
    print(f"  Yeni: {len(sonuc['yeni'])} | "
          f"Değişen: {len(sonuc['degisti'])} | "
          f"Silinen: {len(sonuc['silindi'])} | "
          f"Toplam: {sonuc['toplam']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())

