"""test_komut_ogrenme.py — Komut öğrenme testleri.

Komut öğrenme organı test eder:
  * Komut kataloğu yükleme
  * Tek komut öğrenme (başarılı/başarısız)
  * Öğrenme sırası ve ilerleme
  * Vücut parçası bağlantısı
  * Güvenlik kontrolü
  * Kalıcı kaydetme/yükleme
"""

import json
import tempfile
from pathlib import Path
from komut_ogrenme import KomutOgrenme


class _Body:
    """Sahte body nesnesi."""
    def help(self, komut):
        return {"obs": f"help: {komut} → bu komut {komut} işini yapar", "dogru": True}


class _Drives:
    pass


class _VucutHaritasi:
    """Sahte vücut haritası."""
    def __init__(self):
        self.parcalar = {}
        self.ogrenilen = []

    def _parça_bul(self, komut_adı):
        if komut_adı in ("lscpu", "uname", "nproc"):
            return "beyin"
        if komut_adı in ("free", "vmstat"):
            return "kalp"
        if komut_adı in ("df", "du", "lsblk", "ls"):
            return "benek"
        if komut_adı in ("ip", "ss", "ping"):
            return "solunum"
        if komut_adı in ("lsusb", "lspci"):
            return "dokunma"
        if komut_adı in ("ps", "pgrep"):
            return "sinir"
        if komut_adı in ("systemctl", "service"):
            return "hormon"
        if komut_adı in ("dpkg", "apt-cache"):
            return "beslenme"
        return "bilinmiyor"

    def komut_ekle_parçaya(self, parca_adi, komut, aciklama=None):
        if parca_adi not in self.parcalar:
            self.parcalar[parca_adi] = {"komutlar": []}
        if komut not in self.parcalar[parca_adi]["komutlar"]:
            self.parcalar[parca_adi]["komutlar"].append(komut)

    def parça_öğrenildi(self, parca_adi, komut_adi=None):
        self.ogrenilen.append((parca_adi, komut_adi))


class _Guv:
    pass


def test_kataloğu_yükle():
    """Komut kataloğu doğru yüklenir."""
    with tempfile.TemporaryDirectory() as tmp:
        # KomutOgrenme self.root / "zeka" / "komut_katalog.json" arar
        zeka_yolu = Path(tmp) / "zeka"
        zeka_yolu.mkdir()
        katalog = {
            "schema": 1,
            "commands": {
                "ls": {"paths": ["/bin/ls"], "description": "Listele", "packages": ["coreutils"]},
                "cat": {"paths": ["/bin/cat"], "description": "Göster", "packages": ["coreutils"]},
                "grep": {"paths": ["/bin/grep"], "description": "Ara", "packages": ["grep"]},
                "ps": {"paths": ["/bin/ps"], "description": "Süreç", "packages": ["procps"]},
                "df": {"paths": ["/bin/df"], "description": "Disk", "packages": ["coreutils"]},
            }
        }
        katalog_yolu = zeka_yolu / "komut_katalog.json"
        katalog_yolu.write_text(json.dumps(katalog))

        ko = KomutOgrenme(Path(tmp))
        assert ko.kataloğu_yükle() is True
        assert ko.toplam_komut == 5
        assert len(ko.öğrenme_sırası) == 5
        assert ko.geçerli_komut_indeksi == 0
        assert ko.öğrenme_tamamlandı_mi is False


def test_kataloğu_yoksa_false():
    """Katalog dosyası yoksa False döner."""
    with tempfile.TemporaryDirectory() as tmp:
        ko = KomutOgrenme(Path(tmp))
        assert ko.kataloğu_yükle() is False
        assert ko.toplam_komut == 0


def test_bir_komutu_ogren_basarili():
    """Başarılı komut öğrenme kaydı oluşturur."""
    with tempfile.TemporaryDirectory() as tmp:
        zeka_yolu = Path(tmp) / "zeka"
        zeka_yolu.mkdir()
        katalog = {
            "schema": 1,
            "commands": {
                "ls": {"paths": ["/bin/ls"], "description": "Listele", "packages": ["coreutils"]},
            }
        }
        katalog_yolu = zeka_yolu / "komut_katalog.json"
        katalog_yolu.write_text(json.dumps(katalog))

        ko = KomutOgrenme(Path(tmp), body=_Body(), vucut_harita=_VucutHaritasi())
        ko.kataloğu_yükle()

        sonuc = ko.bir_komutu_öğren()
        assert sonuc is not None
        assert sonuc["komut"] == "ls"
        assert sonuc["durum"] == "basarili"
        assert sonuc["aciklama"]  # Açıklama boş olmamalı
        assert sonuc["vucut_parcasi"] == "benek"
        assert sonuc["guvenli_mi"] is True
        assert ko.başarılı_öğrenme == 1
        assert ko.başarısız_öğrenme == 0


def test_ogrenme_sirasi():
    """Öncelik gruplarına göre sıralama doğru olmalı."""
    with tempfile.TemporaryDirectory() as tmp:
        zeka_yolu = Path(tmp) / "zeka"
        zeka_yolu.mkdir()
        katalog = {
            "schema": 1,
            "commands": {
                "ls": {"paths": ["/bin/ls"], "description": "Listele", "packages": ["coreutils"]},
                "cat": {"paths": ["/bin/cat"], "description": "Göster", "packages": ["coreutils"]},
                "ip": {"paths": ["/sbin/ip"], "description": "Ağ", "packages": ["iproute2"]},
                "systemctl": {"paths": ["/bin/systemctl"], "description": "Servis", "packages": ["systemd"]},
                "dpkg": {"paths": ["/usr/bin/dpkg"], "description": "Paket", "packages": ["dpkg"]},
                "xyz": {"paths": ["/usr/bin/xyz"], "description": "Bilinmeyen", "packages": ["xyz"]},
            }
        }
        katalog_yolu = zeka_yolu / "komut_katalog.json"
        katalog_yolu.write_text(json.dumps(katalog))

        ko = KomutOgrenme(Path(tmp))
        ko.kataloğu_yükle()

        sıralı = ko.öğrenme_sırası
        # Temel komutlar önce gelmeli
        assert sıralı.index("ls") < sıralı.index("ip")
        assert sıralı.index("cat") < sıralı.index("systemctl")
        assert sıralı[-1] == "xyz"


def test_ilerleme():
    """İlerleme raporu doğru olmalı."""
    with tempfile.TemporaryDirectory() as tmp:
        zeka_yolu = Path(tmp) / "zeka"
        zeka_yolu.mkdir()
        katalog = {
            "schema": 1,
            "commands": {
                "ls": {"paths": ["/bin/ls"], "description": "Listele", "packages": ["coreutils"]},
                "cat": {"paths": ["/bin/cat"], "description": "Göster", "packages": ["coreutils"]},
            }
        }
        katalog_yolu = zeka_yolu / "komut_katalog.json"
        katalog_yolu.write_text(json.dumps(katalog))

        ko = KomutOgrenme(Path(tmp), body=_Body(), vucut_harita=_VucutHaritasi())
        ko.kataloğu_yükle()

        # İlk durum
        il = ko.ilerleme()
        assert il["toplam_komut"] == 2
        assert il["ogrenilen"] == 0
        assert il["yuzde"] == 0.0
        assert il["tamamlandi_mi"] is False

        # Bir komut öğren
        ko.bir_komutu_öğren()
        il = ko.ilerleme()
        assert il["ogrenilen"] == 1
        assert il["basarili"] == 1
        assert il["yuzde"] == 50.0

        # İkinci komut öğren
        ko.bir_komutu_öğren()
        il = ko.ilerleme()
        assert il["ogrenilen"] == 2
        assert il["tamamlandi_mi"] is True
        assert il["yuzde"] == 100.0


def test_komutu_bul():
    """Belirli bir komutun kaydı bulunabilir."""
    with tempfile.TemporaryDirectory() as tmp:
        zeka_yolu = Path(tmp) / "zeka"
        zeka_yolu.mkdir()
        katalog = {
            "schema": 1,
            "commands": {
                "ls": {"paths": ["/bin/ls"], "description": "Listele", "packages": ["coreutils"]},
            }
        }
        katalog_yolu = zeka_yolu / "komut_katalog.json"
        katalog_yolu.write_text(json.dumps(katalog))

        ko = KomutOgrenme(Path(tmp), body=_Body(), vucut_harita=_VucutHaritasi())
        ko.kataloğu_yükle()
        ko.bir_komutu_öğren()

        kayıt = ko.komutu_bul("ls")
        assert kayıt is not None
        assert kayıt["komut"] == "ls"
        assert kayıt["durum"] == "basarili"

        assert ko.komutu_bul("yok") is None


def test_kaydet_ve_yukle():
    """Öğrenme durumu diske kaydedilir ve yeniden yüklenir."""
    with tempfile.TemporaryDirectory() as tmp:
        yol = Path(tmp) / "komut_ogrenme.json"
        zeka_yolu = Path(tmp) / "zeka"
        zeka_yolu.mkdir()
        katalog = {
            "schema": 1,
            "commands": {
                "ls": {"paths": ["/bin/ls"], "description": "Listele", "packages": ["coreutils"]},
            }
        }
        katalog_yolu = zeka_yolu / "komut_katalog.json"
        katalog_yolu.write_text(json.dumps(katalog))

        ko = KomutOgrenme(Path(tmp), body=_Body(), vucut_harita=_VucutHaritasi())
        ko.kataloğu_yükle()
        ko.bir_komutu_öğren()
        ko.kaydet(yol)

        # Yeni instance ile yükle
        ko2 = KomutOgrenme(Path(tmp), body=_Body(), vucut_harita=_VucutHaritasi())
        assert ko2.yükle(yol) is True
        assert ko2.toplam_komut == 1
        assert ko2.başarılı_öğrenme == 1
        assert ko2.öğrenme_tamamlandı_mi is True
        assert "ls" in ko2.öğrenilen_komutlar