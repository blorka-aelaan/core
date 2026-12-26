"""test_vucut_harita.py — Vücut haritası testleri.

Bilgisayarı organizmanın kendi vücudu gibi haritalama test eder:
  * 8 vücut parçasının tanımlı olması
  * Komutların doğru parçaya dağıtılması
  * Parça öğrenme durumu
  * Öğrenilme oranı
"""

from pathlib import Path
from vucut_harita import VucutHaritasi


class _Katalog:
    """Sahte komut kataloğu."""
    def __init__(self):
        self.komutlar = {
            "lscpu": {"paths": ["/usr/bin/lscpu"], "description": "CPU bilgisi"},
            "free": {"paths": ["/usr/bin/free"], "description": "Bellek bilgisi"},
            "df": {"paths": ["/bin/df"], "description": "Disk kullanımı"},
            "ip": {"paths": ["/sbin/ip"], "description": "Ağ arayüzü"},
            "lsusb": {"paths": ["/usr/bin/lsusb"], "description": "USB cihazları"},
            "ps": {"paths": ["/bin/ps"], "description": "Süreç listesi"},
            "systemctl": {"paths": ["/bin/systemctl"], "description": "Servis yönetimi"},
            "dpkg": {"paths": ["/usr/bin/dpkg"], "description": "Paket yönetimi"},
            "ls": {"paths": ["/bin/ls"], "description": "Dosya listesi"},
            "grep": {"paths": ["/bin/grep"], "description": "Metin arama"},
            "cat": {"paths": ["/bin/cat"], "description": "Dosya içeriği"},
            "stat": {"paths": ["/usr/bin/stat"], "description": "Dosya durumu"},
        }


def test_vucut_harita_8_parca():
    """8 vücut parçasının tanımlı olması gerekir."""
    vh = VucutHaritasi(Path("."))
    assert len(vh.parcalar) == 8
    assert "beyin" in vh.parcalar
    assert "kalp" in vh.parcalar
    assert "benek" in vh.parcalar
    assert "solunum" in vh.parcalar
    assert "dokunma" in vh.parcalar
    assert "sinir" in vh.parcalar
    assert "hormon" in vh.parcalar
    assert "beslenme" in vh.parcalar


def test_parca_turleri():
    """Her parça doğru türe sahip olmalı."""
    vh = VucutHaritasi(Path("."))
    assert vh.parcalar["beyin"]["tur"] == "islemci"
    assert vh.parcalar["kalp"]["tur"] == "bellek"
    assert vh.parcalar["benek"]["tur"] == "depolama"
    assert vh.parcalar["solunum"]["tur"] == "ag"
    assert vh.parcalar["dokunma"]["tur"] == "usb"
    assert vh.parcalar["sinir"]["tur"] == "surec"
    assert vh.parcalar["hormon"]["tur"] == "servis"
    assert vh.parcalar["beslenme"]["tur"] == "paket"


def test_komut_da_tama():
    """Komut kataloğundaki komutlar doğru parçalara dağıtılmalı."""
    vh = VucutHaritasi(Path("."))
    vh._komut_katalog = {
        "commands": {
            "lscpu": {"paths": ["/usr/bin/lscpu"], "description": "CPU bilgisi"},
            "free": {"paths": ["/usr/bin/free"], "description": "Bellek bilgisi"},
            "df": {"paths": ["/bin/df"], "description": "Disk kullanımı"},
            "ip": {"paths": ["/sbin/ip"], "description": "Ağ arayüzü"},
            "lsusb": {"paths": ["/usr/bin/lsusb"], "description": "USB cihazları"},
            "ps": {"paths": ["/bin/ps"], "description": "Süreç listesi"},
            "systemctl": {"paths": ["/bin/systemctl"], "description": "Servis yönetimi"},
            "dpkg": {"paths": ["/usr/bin/dpkg"], "description": "Paket yönetimi"},
            "ls": {"paths": ["/bin/ls"], "description": "Dosya listesi"},
            "grep": {"paths": ["/bin/grep"], "description": "Metin arama"},
            "cat": {"paths": ["/bin/cat"], "description": "Dosya içeriği"},
            "stat": {"paths": ["/usr/bin/stat"], "description": "Dosya durumu"},
        }
    }
    dağıtılan = vh.komutlari_parçaya_dağıt()
    assert dağıtılan > 0

    # lscpu → beyin
    assert "lscpu" in vh.parcalar["beyin"]["komutlar"]
    # free → kalp
    assert "free" in vh.parcalar["kalp"]["komutlar"]
    # df → benek
    assert "df" in vh.parcalar["benek"]["komutlar"]
    # ip → solunum
    assert "ip" in vh.parcalar["solunum"]["komutlar"]
    # lsusb → dokunma
    assert "lsusb" in vh.parcalar["dokunma"]["komutlar"]
    # ps → sinir
    assert "ps" in vh.parcalar["sinir"]["komutlar"]
    # systemctl → hormon
    assert "systemctl" in vh.parcalar["hormon"]["komutlar"]
    # dpkg → beslenme
    assert "dpkg" in vh.parcalar["beslenme"]["komutlar"]


def test_parca_ogrenildi():
    """Parça öğrenildi olarak işaretlenebilir."""
    vh = VucutHaritasi(Path("."))
    assert vh.parcalar["beyin"]["ogrenildi_mi"] is False
    vh.parça_öğrenildi("beyin")
    assert vh.parcalar["beyin"]["ogrenildi_mi"] is True


def test_parca_saglik_guncelle():
    """Parça sağlığı 0..1 arasında güncellenir."""
    vh = VucutHaritasi(Path("."))
    vh.parça_sağlığını_güncelle("beyin", 0.75)
    assert vh.parcalar["beyin"]["durum"] == 0.75

    # Sınırlar
    vh.parça_sağlığını_güncelle("beyin", 1.5)
    assert vh.parcalar["beyin"]["durum"] == 1.0
    vh.parça_sağlığını_güncelle("beyin", -0.5)
    assert vh.parcalar["beyin"]["durum"] == 0.0


def test_ogrenilme_orani():
    """Öğrenilme oranı 0..1 arasında olmalı."""
    vh = VucutHaritasi(Path("."))
    assert vh.öğrenilme_oranı() == 0.0  # Hiç parça öğrenilmemiş

    vh.parça_öğrenildi("beyin")
    vh.parça_öğrenildi("kalp")
    assert vh.öğrenilme_oranı() == 0.25  # 2/8 = 0.25

    for parca in vh.parcalar:
        vh.parça_öğrenildi(parca)
    assert vh.öğrenilme_oranı() == 1.0


def test_rapor():
    """Rapor doğru yapıda olmalı."""
    vh = VucutHaritasi(Path("."))
    rapor = vh.rapor()
    assert "parça_sayısı" in rapor
    assert "öğrenilme_oranı" in rapor
    assert "komut_öğrenilme_oranı" in rapor
    assert "parçalar" in rapor
    assert rapor["parça_sayısı"] == 8
    assert len(rapor["parçalar"]) == 8