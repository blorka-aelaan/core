#!/usr/bin/env python3
"""test_komut_beyn_yeni.py — KomutBeyn yeni özellikler testi.

Kapsam:
  * Intent-özel komut skorları (intent_komut_skorlari)
  * Dinamik epsilon (drives'e göre)
  * komut_tehlike entegrasyonu (tehlikeli komut filtreleme)
  * Komut kullanım geçmişi (komut_kullanim_gecmisi)
  * komut_beyn_isci önbellekleme
  * Kalıcılık: intent skorları ve kullanım geçmişi diske yazılır
"""

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from komut_beyn import KomutBeyn, KATEGORI_ANAHTARLARI, _komutu_kategorize_et
from komut_beyn_isci import komut_beyn_isci_gorevi, _isci_onbellek, _beyn_al


def _yaz_json(yol, veri):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")


def _olustur_komut_ogrenme(root, komutlar=None):
    """zeka/komut_ogrenme.json dosyası oluşturur."""
    if komutlar is None:
        komutlar = {
            "ls": {"komut": "ls", "durum": "basarili", "aciklama": "list directory contents",
                   "paketler": ["coreutils"], "vucut_parcasi": "benek",
                   "guvenli_mi": True, "guvenlik_notu": "salt_okunur",
                   "zaman": 1000.0, "ogrenme_sirasi": 0},
            "cat": {"komut": "cat", "durum": "basarili", "aciklama": "concatenate files",
                    "paketler": ["coreutils"], "vucut_parcasi": "benek",
                    "guvenli_mi": True, "guvenlik_notu": "salt_okunur",
                    "zaman": 1001.0, "ogrenme_sirasi": 1},
            "rm": {"komut": "rm", "durum": "basarisiz", "aciklama": "remove files",
                   "paketler": ["coreutils"], "vucut_parcasi": "benek",
                   "guvenli_mi": False, "guvenlik_notu": "yazma_yetkisi_gerekli",
                   "zaman": 1002.0, "ogrenme_sirasi": 2},
            "ping": {"komut": "ping", "durum": "basarili", "aciklama": "send ICMP ECHO_REQUEST",
                     "paketler": ["iputils-ping"], "vucut_parcasi": "benek",
                     "guvenli_mi": True, "guvenlik_notu": "salt_okunur",
                     "zaman": 1003.0, "ogrenme_sirasi": 3},
            "systemctl": {"komut": "systemctl", "durum": "basarili", "aciklama": "control systemd",
                          "paketler": ["systemd"], "vucut_parcasi": "benek",
                          "guvenli_mi": False, "guvenlik_notu": "yazma_yetkisi_gerekli",
                          "zaman": 1004.0, "ogrenme_sirasi": 4},
            "uname": {"komut": "uname", "durum": "basarili", "aciklama": "print system information",
                      "paketler": ["coreutils"], "vucut_parcasi": "benek",
                      "guvenli_mi": True, "guvenlik_notu": "salt_okunur",
                      "zaman": 1005.0, "ogrenme_sirasi": 5},
        }
    _yaz_json(root / "zeka" / "komut_ogrenme.json", {
        "schema": 1,
        "toplam_komut": len(komutlar),
        "basarili_ogrenme": sum(1 for v in komutlar.values() if v["durum"] == "basarili"),
        "basarisiz_ogrenme": sum(1 for v in komutlar.values() if v["durum"] == "basarisiz"),
        "ogrenme_tamamlandi_mi": True,
        "gecerli_komut_indeksi": len(komutlar),
        "ogrenme_sirasi": list(komutlar.keys()),
        "ogrenilen_komutlar": komutlar,
        "baslangic_zamani": 1000.0,
        "bitis_zamani": 2000.0,
    })


def _olustur_komut_katalog(root, komutlar=None):
    """zeka/komut_katalog.json dosyası oluşturur."""
    if komutlar is None:
        komutlar = {
            "ls": {"paths": ["/bin/ls"], "description": "list directory contents",
                   "packages": ["coreutils"]},
            "cat": {"paths": ["/bin/cat"], "description": "concatenate files",
                    "packages": ["coreutils"]},
            "rm": {"paths": ["/bin/rm"], "description": "remove files",
                   "packages": ["coreutils"]},
            "ping": {"paths": ["/bin/ping"], "description": "send ICMP ECHO_REQUEST",
                     "packages": ["iputils-ping"]},
            "systemctl": {"paths": ["/bin/systemctl"], "description": "control systemd",
                          "packages": ["systemd"]},
            "uname": {"paths": ["/bin/uname"], "description": "print system information",
                      "packages": ["coreutils"]},
        }
    _yaz_json(root / "zeka" / "komut_katalog.json", {
        "schema": 1,
        "command_count": len(komutlar),
        "commands": komutlar,
    })


class _Drives:
    """Sahte drives nesnesi."""
    def __init__(self, energy=50.0, in_danger=False, pain=0.0):
        self.energy = energy
        self.in_danger = in_danger
        self.pain = pain

    def pain(self):
        return self.pain


class _KomutTehlike:
    """Sahte komut_tehlike nesnesi."""
    def __init__(self, tehlikeli_komutlar=None):
        self.tehlikeli_komutlar = tehlikeli_komutlar or set()

    def tahmin(self, komut, zarar_tipi="bilinmeyen", enerji_etkisi=0, olum_olasiligi=0.0):
        if komut in self.tehlikeli_komutlar:
            return 0.95  # çok tehlikeli
        return 0.10  # normal

    def _zarar_tipi(self, komut):
        return "bilinmeyen"

    def _enerji_etkisi(self, komut):
        return 0

    def _olum_olasiligi(self, komut):
        return 0.0


# ------------------------------------------------------------------ intent-özel skorlar
def test_intent_komut_skoru_guncellenir():
    """Intent-özel skor doğru güncellenir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)

        # İlk skor
        eski = beyn.komut_skorlari["ls"]

        # "dosya_bul" intent'i için başarılı öğrenme
        beyn.ogren("ls", True, 0.5, "dosya_bul")

        # Genel skor artmalı
        assert beyn.komut_skorlari["ls"] > eski

        # Intent-özel skor da kaydedilmeli
        assert "dosya_bul" in beyn.intent_komut_skorlari
        assert "ls" in beyn.intent_komut_skorlari["dosya_bul"]
        assert beyn.intent_komut_skorlari["dosya_bul"]["ls"] > 0.5


def test_intent_skor_secime_etki_eder():
    """Intent-özel skor, komut seçimini etkiler."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.epsilon = 0.0  # keşif kapalı

        # "ls" için "dosya_bul" intent'inde çok başarılı
        for _ in range(10):
            beyn.ogren("ls", True, 1.0, "dosya_bul")
        # "cat" için "dosya_bul" intent'inde başarısız
        for _ in range(10):
            beyn.ogren("cat", False, -1.0, "dosya_bul")

        # "dosya_bul" intent'i için "ls" seçilmeli
        secim = beyn.komut_sec("dosya_bul", [0.5] * 48)
        assert secim is not None
        assert secim["komut"] == "ls"
        # Intent skoru yüksek olmalı (çok sayıda başarılı öğrenme sonrası)
        assert secim["intent_skor"] > 0.8


def test_intent_skor_kaliciligi():
    """Intent skorları diske kaydedilir ve yeniden yüklenir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.ogren("ls", True, 1.0, "dosya_bul")
        beyn.kaydet()

        # Yeni instance
        beyn2 = KomutBeyn(root=root, seed=42)
        assert "dosya_bul" in beyn2.intent_komut_skorlari
        assert "ls" in beyn2.intent_komut_skorlari["dosya_bul"]
        assert beyn2.intent_komut_skorlari["dosya_bul"]["ls"] > 0.5


# ------------------------------------------------------------------ dinamik epsilon
def test_epsilon_tehlikede_duser():
    """Tehlikede epsilon düşer."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        drives_tehlikeli = _Drives(energy=50.0, in_danger=True, pain=0.8)
        beyn = KomutBeyn(root=root, seed=42, drives=drives_tehlikeli)
        beyn._epsilon_guncelle()
        assert beyn.epsilon < 0.10  # temel 0.10'dan düşük


def test_epsilon_rahatlamada_normal():
    """Rahatlamada epsilon normal seviyede."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        drives_rahat = _Drives(energy=100.0, in_danger=False, pain=0.0)
        beyn = KomutBeyn(root=root, seed=42, drives=drives_rahat)
        beyn._epsilon_guncelle()
        assert beyn.epsilon >= 0.075  # %75 oranında


def test_epsilon_dusuk_enerjide_duser():
    """Düşük enerjide epsilon düşer."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        drives_dusuk = _Drives(energy=20.0, in_danger=False, pain=0.0)
        beyn = KomutBeyn(root=root, seed=42, drives=drives_dusuk)
        beyn._epsilon_guncelle()
        assert beyn.epsilon < 0.10


def test_epsilon_sinirli():
    """Epsilon her zaman 0.02 ile 0.60 arasında kalır."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        drives = _Drives(energy=50.0, in_danger=False, pain=0.0)
        beyn = KomutBeyn(root=root, seed=42, drives=drives)
        beyn.epsilon_base = 0.01  # çok düşük
        beyn._epsilon_guncelle()
        assert beyn.epsilon >= 0.02

        beyn.epsilon_base = 0.90  # çok yüksek
        beyn._epsilon_guncelle()
        assert beyn.epsilon <= 0.60


# ------------------------------------------------------------------ komut_tehlike entegrasyonu
def test_tehlikeli_komut_filtrelenir():
    """komut_tehlike ile tehlikeli komut filtrelenir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        tehlike = _KomutTehlike(tehlikeli_komutlar={"rm", "systemctl"})
        beyn = KomutBeyn(root=root, seed=42, komut_tehlike=tehlike)
        beyn.epsilon = 0.0

        # "rm" dosya kategorisinde ama tehlikeli → filtrelenmeli
        secim = beyn.komut_sec("dosya_sil", [0.5] * 48)
        assert secim is not None
        assert secim["komut"] != "rm"  # rm seçilmemeli

        # "systemctl" sistem kategorisinde ama tehlikeli → filtrelenmeli
        secim2 = beyn.komut_sec("sistem_sor", [0.5] * 48)
        assert secim2 is not None
        assert secim2["komut"] != "systemctl"
        # Güvenli sistem komutu seçilmeli (uname)
        assert secim2["komut"] == "uname"


def test_komut_tehlike_yoksa_hiç_filtreleme_yok():
    """komut_tehlike yoksa hiçbir komut filtrelenmez."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)  # komut_tehlike yok
        beyn.epsilon = 0.0

        secim = beyn.komut_sec("dosya_sil", [0.5] * 48)
        assert secim is not None  # rm seçilebilir (filtreleme yok)


# ------------------------------------------------------------------ kullanım geçmişi
def test_kullanim_gecmisi_kaydi():
    """Komut kullanım geçmişi doğru kaydedilir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.epsilon = 0.0

        # Bir kez seç
        secim = beyn.komut_sec("dosya_bul", [0.5] * 48)
        assert secim is not None
        komut = secim["komut"]

        # Kullanım geçmişinde olmalı
        assert komut in beyn.komut_kullanim_gecmisi
        gecmis = beyn.komut_kullanim_gecmisi[komut]
        assert gecmis["son_intent"] == "dosya_bul"
        assert "son_kullanim" in gecmis


def test_kullanim_gecmisi_basarili_basarisiz():
    """Başarılı/başarısız sayaçları kullanım geçmişinde tutulur."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.epsilon = 0.0

        # 3 başarılı, 2 başarısız
        for _ in range(3):
            beyn.ogren("ls", True, 0.5, "dosya_bul")
        for _ in range(2):
            beyn.ogren("ls", False, -0.5, "dosya_bul")

        gecmis = beyn.komut_kullanim_gecmisi["ls"]
        assert gecmis["basarili"] == 3
        assert gecmis["basarisiz"] == 2


def test_kullanim_gecmisi_kaliciligi():
    """Kullanım geçmişi diske kaydedilir ve yeniden yüklenir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.epsilon = 0.0
        beyn.komut_sec("dosya_bul", [0.5] * 48)
        beyn.ogren("ls", True, 0.5, "dosya_bul")
        beyn.kaydet()

        beyn2 = KomutBeyn(root=root, seed=42)
        assert "ls" in beyn2.komut_kullanim_gecmisi
        assert beyn2.komut_kullanim_gecmisi["ls"]["basarili"] == 1


# ------------------------------------------------------------------ komut_beyn_isci önbellekleme
def test_isci_onbellek_tekrarli_cagri():
    """Aynı root/seed ile aynı KomutBeyn örneği döner."""
    with tempfile.TemporaryDirectory() as tmp:
        root = str(Path(tmp))
        _olustur_komut_ogrenme(Path(root))
        _olustur_komut_katalog(Path(root))

        # Önbelleği temizle
        _isci_onbellek.clear()

        beyn1 = _beyn_al(root, 42)
        beyn2 = _beyn_al(root, 42)
        assert beyn1 is beyn2  # aynı nesne

        # Farklı seed → farklı nesne
        beyn3 = _beyn_al(root, 99)
        assert beyn3 is not beyn1


def test_isci_gorevi_yeni_alanlar():
    """komut_beyn_isci_gorevi yeni alanları döner."""
    with tempfile.TemporaryDirectory() as tmp:
        root = str(Path(tmp))
        _olustur_komut_ogrenme(Path(root))
        _olustur_komut_katalog(Path(root))

        # Önbelleği temizle
        _isci_onbellek.clear()

        sonuc = komut_beyn_isci_gorevi(root, "dosya_bul", [0.5] * 48, 42)
        assert sonuc["durum"] == "var"
        assert "genel_skor" in sonuc
        assert "intent_skor" in sonuc
        assert "epsilon" in sonuc
        assert sonuc["intent"] == "dosya_bul"


# ------------------------------------------------------------------ rapor yenisi
def test_rapor_epsilon_icerir():
    """rapor() epsilon'ı içerir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        rapor = beyn.rapor()
        assert "epsilon" in rapor
        assert isinstance(rapor["epsilon"], float)


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
