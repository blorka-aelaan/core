#!/usr/bin/env python3
"""test_katalog.py — Katalog deposu (SQLite) birim testleri.

Kapsam:
  * Klasör ve dosya yazma / okuma
  * Arama sorguları: dosya_bul, klasor_bul, son_degistirilen, en_buyuk_dosyalar
  * Boyut yönetimi: _boyut_kontrol_et
  * Salt-okunur mod
  * Anlık kopya (anlik_kopya)
  * Sıfırlama (sifirla)
  * İstatistik (istatistik)
"""

import json
import os
import tempfile
from pathlib import Path

import katalog as katalog_mod


def _yaz_json(yol, veri):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")


# ------------------------------------------------------------------ yazma / okuma
def test_klasor_yaz_ve_okuma():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        yeni, onceki = k.klasor_yaz("/etc", 150, 4096, durum="ok")
        assert yeni is True
        assert onceki == 0
        # Tekrar yaz → güncelleme, yeni değil
        yeni2, onceki2 = k.klasor_yaz("/etc", 160, 4200, durum="ok")
        assert yeni2 is False
        assert onceki2 == 4096
        assert k.klasor_sayisi() == 1
        k.kapat()


def test_dosya_yaz_ve_sorgula():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        kayitlar = [
            ("/bin/ls", 132000, None, "0o755"),
            ("/bin/cat", 89000, None, "0o755"),
            ("/etc/hostname", 15, None, "0o644"),
        ]
        n = k.dosya_yaz(kayitlar)
        assert n == 3
        # Yürütülebilirleri sorgula
        calistirilebilir = k.yurutulebilirler(sinir=10)
        assert len(calistirilebilir) == 2
        yollar = [c[0] for c in calistirilebilir]
        assert "/bin/ls" in yollar
        assert "/bin/cat" in yollar
        assert "/etc/hostname" not in yollar
        k.kapat()


# ------------------------------------------------------------------ arama sorguları
def test_dosya_bul_uzanti():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.dosya_yaz([
            ("/etc/hosts", 200, None, "0o644"),
            ("/etc/resolv.conf", 150, None, "0o644"),
            ("/bin/ls", 132000, None, "0o755"),
        ])
        # .conf uzantılı dosyalar
        sonuc = k.dosya_bul(uzanti=".conf")
        assert len(sonuc) == 1
        assert sonuc[0][0] == "/etc/resolv.conf"
        k.kapat()


def test_dosya_bul_boyut_araligi():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.dosya_yaz([
            ("/etc/hostname", 15, None, "0o644"),
            ("/bin/ls", 132000, None, "0o755"),
            ("/bin/cat", 89000, None, "0o755"),
        ])
        # 10.000 ile 100.000 byte arasında
        sonuc = k.dosya_bul(min_boyut=10_000, max_boyut=100_000)
        assert len(sonuc) == 1
        assert sonuc[0][0] == "/bin/cat"
        k.kapat()


def test_dosya_bul_klasor():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.dosya_yaz([
            ("/etc/hosts", 200, None, "0o644"),
            ("/bin/ls", 132000, None, "0o755"),
        ])
        sonuc = k.dosya_bul(klasor="/etc")
        assert len(sonuc) == 1
        assert sonuc[0][0] == "/etc/hosts"
        k.kapat()


def test_dosya_bul_limit():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.dosya_yaz([
            (f"/bin/cmd{i}", i * 1000, None, "0o755") for i in range(10)
        ])
        sonuc = k.dosya_bul(limit=3)
        assert len(sonuc) == 3
        # Boyuta göre azalan sıralı
        assert sonuc[0][3] >= sonuc[1][3] >= sonuc[2][3]
        k.kapat()


def test_klasor_bul_durum():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.klasor_yaz("/etc", 10, 100, durum="ok")
        k.klasor_yaz("/root", 5, 50, durum="erisilemez")
        k.klasor_yaz("/tmp", 20, 200, durum="ok")
        sonuc = k.klasor_bul(durum="ok")
        yollar = [s[0] for s in sonuc]
        assert "/etc" in yollar
        assert "/tmp" in yollar
        assert "/root" not in yollar
        k.kapat()


def test_klasor_bul_ad_icerir():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.klasor_yaz("/etc", 10, 100, durum="ok")
        k.klasor_yaz("/var/log", 5, 50, durum="ok")
        k.klasor_yaz("/usr/bin", 100, 1000, durum="ok")
        sonuc = k.klasor_bul(ad_icerir="bin")
        yollar = [s[0] for s in sonuc]
        assert "/usr/bin" in yollar
        assert "/etc" not in yollar
        k.kapat()


def test_son_degistirilen():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.dosya_yaz([
            ("/bin/ls", 132000, None, "0o755"),
            ("/bin/cat", 89000, None, "0o755"),
        ])
        sonuc = k.son_degistirilen(tablo="dosya", limit=1)
        assert len(sonuc) == 1
        assert sonuc[0][0] in ("/bin/ls", "/bin/cat")
        k.kapat()


def test_en_buyuk_dosyalar():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.dosya_yaz([
            ("/bin/ls", 132000, None, "0o755"),
            ("/bin/cat", 89000, None, "0o755"),
            ("/etc/hostname", 15, None, "0o644"),
        ])
        sonuc = k.en_buyuk_dosyalar(limit=2)
        assert len(sonuc) == 2
        assert sonuc[0][2] >= sonuc[1][2]
        assert sonuc[0][0] == "/bin/ls"
        k.kapat()


# ------------------------------------------------------------------ boyut yönetimi
def test_boyut_kontrol_et_asimda_temizler():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        # 5 dosya yaz (her biri sayac=1)
        for i in range(5):
            k.dosya_yaz([(f"/bin/cmd{i}", i * 100, None, "0o755")])
        # max_satir=3 → 2 dosya silinmeli
        silinen = k._boyut_kontrol_et(max_satir=3)
        assert silinen == 2
        assert k.dosya_sayisi() == 3
        k.kapat()


def test_boyut_kontrol_et_asimda_temizlemez():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.dosya_yaz([("/bin/ls", 132000, None, "0o755")])
        silinen = k._boyut_kontrol_et(max_satir=50_000)
        assert silinen == 0
        assert k.dosya_sayisi() == 1
        k.kapat()


# ------------------------------------------------------------------ salt-okunur mod
def test_salt_okunur_mod():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        # Önce normal yaz
        k = katalog_mod.Katalog(db_yolu)
        k.klasor_yaz("/etc", 10, 100, durum="ok")
        k.kapat()
        # Salt-okunur aç
        k2 = katalog_mod.Katalog(db_yolu, salt_okunur=True)
        assert k2.salt_okunur is True
        # Yazma metodu yok (salt okunur), sadece okuma
        assert k2.klasor_sayisi() == 1
        k2.kapat()


# ------------------------------------------------------------------ anlık kopya
def test_anlik_kopya_tutarliligi():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.klasor_yaz("/etc", 10, 100, durum="ok")
        k.dosya_yaz([("/etc/hostname", 15, None, "0o644")])
        k.kapat()
        kopya = katalog_mod.anlik_kopya(db_yolu)
        assert kopya is not None
        assert os.path.exists(kopya)
        os.unlink(kopya)


# ------------------------------------------------------------------ sıfırlama
def test_sifirla_arsivler():
    with tempfile.TemporaryDirectory() as tmp:
        katalog_dizin = Path(tmp) / "world" / "katalog"
        katalog_dizin.mkdir(parents=True)
        db_yolu = katalog_dizin / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.klasor_yaz("/etc", 10, 100, durum="ok")
        k.kapat()
        sonuc = katalog_mod.sifirla(str(katalog_dizin), zorla=True)
        assert sonuc["uyari"] is None
        assert sonuc["arsiv"] is not None
        assert os.path.exists(os.path.join(sonuc["arsiv"], "katalog.db"))
        # Yeni boş depo oluşturulmuş olmalı
        k2 = katalog_mod.Katalog(db_yolu)
        assert k2.klasor_sayisi() == 0
        k2.kapat()


# ------------------------------------------------------------------ tazeleme
def test_tazele_degisen_dosya_gunceller():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        # Bir dosya yaz
        dosya_yolu = Path(tmp) / "test.txt"
        dosya_yolu.write_text("merhaba dünya")
        k.dosya_yaz([(str(dosya_yolu), dosya_yolu.stat().st_size,
                      dosya_yolu.stat().st_mtime, "0o644")])

        # Dosya içeriğini değiştir
        dosya_yolu.write_text("merhaba dünya!!!!")
        yeni_mtime = dosya_yolu.stat().st_mtime
        yeni_boyut = dosya_yolu.stat().st_size

        sonuc = k.tazele(max_kontrol=100)
        assert sonuc["kontrol_edilen"] >= 1
        assert sonuc["degisen"] >= 1

        # Katalogdaki boyut güncellenmiş olmalı
        satir = k.db.execute(
            "SELECT boyut FROM dosya WHERE yol=?", (str(dosya_yolu),)).fetchone()
        assert satir is not None
        assert satir[0] == yeni_boyut
        k.kapat()


def test_tazele_silinen_dosya_isaretler():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        # Bir dosya kaydı ekle ama diskte oluşturma
        k.dosya_yaz([("/tmp/olmayan_dosya_xyz.txt", 100, 1000.0, "0o644")])

        sonuc = k.tazele(max_kontrol=100)
        assert sonuc["silindi"] >= 1

        # Katalogda durum='silindi' olmalı
        satir = k.db.execute(
            "SELECT durum FROM dosya WHERE yol=?", ("/tmp/olmayan_dosya_xyz.txt",)).fetchone()
        assert satir is not None
        assert satir[0] == "silindi"
        k.kapat()


def test_tazele_klasor_gunceller():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        test_dizin = Path(tmp) / "testdir"
        test_dizin.mkdir()
        (test_dizin / "a.txt").write_text("a")
        (test_dizin / "b.txt").write_text("bb")

        k.klasor_yaz(str(test_dizin), 2, 100, durum="ok")

        # Yeni dosya ekle
        (test_dizin / "c.txt").write_text("ccc")

        sonuc = k.tazele(klasor_yolu=str(test_dizin), max_kontrol=100)
        assert sonuc["kontrol_edilen"] >= 1
        assert sonuc["degisen"] >= 1

        # Katalogdaki dosya sayısı güncellenmiş olmalı
        satir = k.db.execute(
            "SELECT dosya FROM klasor WHERE yol=?", (str(test_dizin),)).fetchone()
        assert satir is not None
        assert satir[0] == 3
        k.kapat()


def test_tazele_silinen_klasor_isaretler():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        # Klasör kaydı ekle ama diskte oluşturma
        k.klasor_yaz("/tmp/olmayan_dizin_xyz", 0, 0, durum="ok")

        sonuc = k.tazele(max_kontrol=100)
        assert sonuc["silindi"] >= 1

        satir = k.db.execute(
            "SELECT durum FROM klasor WHERE yol=?", ("/tmp/olmayan_dizin_xyz",)).fetchone()
        assert satir is not None
        assert satir[0] == "silindi"
        k.kapat()


# ------------------------------------------------------------------ komut katalogu entegrasyonu
def test_komut_yaz_ve_bul():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        eklendi = k.komut_yaz("ls", "/bin/ls",
                              aciklama="list directory contents",
                              paketler=["coreutils"],
                              mod="0o755", x=1, shebang="")
        assert eklendi is True

        # Aynı komutu tekrar yaz → güncelleme
        eklendi2 = k.komut_yaz("ls", "/bin/ls",
                               aciklama="list directory contents (updated)",
                               paketler=["coreutils"])
        assert eklendi2 is False

        # Komutu bul
        satir = k.komut_bul("ls")
        assert satir is not None
        assert satir[0] == "/bin/ls"  # yol
        assert satir[1] == "ls"  # ad
        assert satir[8] == "komut"  # tur
        assert "list directory contents" in satir[9]  # aciklama
        assert "coreutils" in satir[10]  # paketler
        k.kapat()


def test_komutlari_yaz_toplu():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        komutlar = {
            "ls": {"paths": ["/bin/ls"], "description": "list directory",
                   "packages": ["coreutils"]},
            "cat": {"paths": ["/bin/cat"], "description": "concatenate files",
                    "packages": ["coreutils"]},
            "ping": {"paths": ["/bin/ping"], "description": "send ICMP",
                     "packages": ["iputils-ping"]},
        }
        sonuc = k.komutlari_yaz(komutlar)
        assert sonuc["toplam"] == 3
        assert sonuc["yeni"] == 3
        assert sonuc["guncellenen"] == 0

        # Tekrar yaz → hepsi güncellenme
        sonuc2 = k.komutlari_yaz(komutlar)
        assert sonuc2["toplam"] == 3
        assert sonuc2["yeni"] == 0
        assert sonuc2["guncellenen"] == 3
        k.kapat()


def test_komutlari_listele():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        k.komut_yaz("ls", "/bin/ls", "list directory", ["coreutils"])
        k.komut_yaz("cat", "/bin/cat", "concatenate files", ["coreutils"])
        k.komut_yaz("ping", "/bin/ping", "send ICMP", ["iputils-ping"])

        komutlar = k.komutlari_listele(limit=10)
        assert len(komutlar) == 3
        adlar = [k[1] for k in komutlar]
        assert "ls" in adlar
        assert "cat" in adlar
        assert "ping" in adlar
        k.kapat()


def test_komut_bul_yoksa_none():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        assert k.komut_bul("yok_bir_komut") is None
        k.kapat()


def test_komut_dogrula():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)

        # Komutu x=1 ile ekle
        k.komut_yaz("ls", "/bin/ls",
                    aciklama="list directory", paketler=["coreutils"],
                    mod="0o755", x=1, shebang="")

        # Doğrula
        sonuc = k.komut_dogrula("ls")
        assert sonuc is not None
        assert sonuc["yol"] == "/bin/ls"
        assert sonuc["x"] is True
        assert "list directory" in sonuc["aciklama"]
        assert "coreutils" in sonuc["paketler"]

        # x=0 olan komut doğrulanamaz
        k.komut_yaz("cat", "/bin/cat",
                    aciklama="concatenate", paketler=["coreutils"],
                    mod="0o644", x=0, shebang="")
        assert k.komut_dogrula("cat") is None

        # Yoksa None
        assert k.komut_dogrula("yok_komut") is None
        k.kapat()


# ------------------------------------------------------------------ istatistik
def test_istatistik():
    with tempfile.TemporaryDirectory() as tmp:
        db_yolu = Path(tmp) / "katalog.db"
        k = katalog_mod.Katalog(db_yolu)
        k.klasor_yaz("/etc", 10, 100, durum="ok")
        k.dosya_yaz([("/bin/ls", 132000, None, "0o755")])
        stats = k.istatistik()
        assert stats["klasor"] >= 1
        assert stats["dosya"] >= 1
        assert "en_buyuk" in stats
        assert "uzantilar" in stats
        k.kapat()


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
