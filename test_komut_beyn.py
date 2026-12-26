"""test_komut_beyn.py — KomutBeyn birim testleri.

Kapsam:
  * komut_ogrenme.json'dan komut bilgilerinin yüklenmesi
  * komut_katalog.json'dan açıklama/paket bilgilerinin yüklenmesi
  * komutların kategori'ye ayrılması
  * komut_sec() ile intent'e göre komut seçimi
  * ogren() ile skor güncellemesi ve kalıcılık
  * rapor() çıktısı
"""

import json
import os
import random
import tempfile
from pathlib import Path

from komut_beyn import KomutBeyn, KATEGORI_ANAHTARLARI, _komutu_kategorize_et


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
        }
    _yaz_json(root / "zeka" / "komut_katalog.json", {
        "schema": 1,
        "command_count": len(komutlar),
        "commands": komutlar,
    })


def test_yukle_komut_bilgileri():
    """Komut bilgileri komut_ogrenme.json'dan yüklenir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)

        assert len(beyn.komut_bilgileri) == 5
        assert beyn.komut_bilgileri["ls"]["durum"] == "basarili"
        assert beyn.komut_bilgileri["rm"]["durum"] == "basarisiz"
        assert beyn.toplam_secim == 5  # 4 başarılı + 1 başarısız


def test_kategori_ayrilmasi():
    """Komutlar doğru kategorilere ayrılır."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)

        assert "ls" in beyn.kategori_komutlari["dosya"]
        assert "cat" in beyn.kategori_komutlari["dosya"]
        assert "rm" in beyn.kategori_komutlari["dosya"]
        assert "ping" in beyn.kategori_komutlari["ağ"]
        assert "systemctl" in beyn.kategori_komutlari["sistem"]


def test_komut_sec_dosya_intent():
    """'dosya_bul' intent'i dosya kategorisinden komut seçer."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.epsilon = 0.0  # keşif kapalı, deterministik seçim

        secim = beyn.komut_sec("dosya_bul", [0.5] * 48)
        assert secim is not None
        assert secim["durum"] == "var"
        assert secim["kategori"] == "dosya"
        assert secim["komut"] in ("ls", "cat", "rm")
        assert secim["skor"] > 0


def test_komut_sec_ag_intent():
    """'ag_tara' intent'i ağ kategorisinden komut seçer."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.epsilon = 0.0  # keşif kapalı, deterministik seçim

        secim = beyn.komut_sec("ag_tara", [0.5] * 48)
        assert secim is not None
        assert secim["kategori"] == "ağ"
        assert secim["komut"] == "ping"


def test_komut_sec_bilinmeyen_intent():
    """Bilinmeyen intent 'diğer' kategorisine düşer."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root, komutlar={
            "xyzzy": {"komut": "xyzzy", "durum": "basarili", "aciklama": "unknown",
                      "paketler": [], "vucut_parcasi": "bilinmiyor",
                      "guvenli_mi": True, "guvenlik_notu": "salt_okunur",
                      "zaman": 1005.0, "ogrenme_sirasi": 5},
        })
        _olustur_komut_katalog(root, komutlar={
            "xyzzy": {"paths": ["/bin/xyzzy"], "description": "unknown command",
                      "packages": []},
        })

        beyn = KomutBeyn(root=root, seed=42)
        beyn.epsilon = 0.0

        secim = beyn.komut_sec("bilinmeyen_islem", [0.5] * 48)
        assert secim is not None
        assert secim["kategori"] == "diğer"
        assert secim["komut"] == "xyzzy"


def test_ogren_basarili_skor_artar():
    """Başarılı öğrenme komut skorunu artırır."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)

        eski_skor = beyn.komut_skorlari["ls"]
        beyn.ogren("ls", True, 0.5, "dosya_bul")
        yeni_skor = beyn.komut_skorlari["ls"]

        assert yeni_skor > eski_skor
        assert beyn.basarili_secim > 0


def test_ogren_basarisiz_skor_azalir():
    """Başarısız öğrenme komut skorunu azaltır."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)

        eski_skor = beyn.komut_skorlari["ls"]
        beyn.ogren("ls", False, -0.5, "dosya_bul")
        yeni_skor = beyn.komut_skorlari["ls"]

        assert yeni_skor < eski_skor
        assert beyn.basarisiz_secim > 0


def test_skor_sinirli_0_1_arasi():
    """Skor her zaman 0.0 ile 1.0 arasında kalır."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)

        # Çok fazla başarılı öğrenme
        for _ in range(100):
            beyn.ogren("ls", True, 1.0, "dosya_bul")
        assert beyn.komut_skorlari["ls"] <= 1.0

        # Çok fazla başarısız öğrenme
        for _ in range(100):
            beyn.ogren("ls", False, -1.0, "dosya_bul")
        assert beyn.komut_skorlari["ls"] >= 0.0


def test_rapor_ciktisi():
    """rapor() doğru yapıda çıktı verir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        rapor = beyn.rapor()

        assert "toplam_komut" in rapor
        assert "kategori_sayilari" in rapor
        assert "ortalama_skor" in rapor
        assert "toplam_secim" in rapor
        assert "basarili_secim" in rapor
        assert "basarisiz_secim" in rapor
        assert "basari_orani" in rapor
        assert "epsilon" in rapor
        assert rapor["toplam_komut"] == 5


def test_kategorize_et_dosya():
    """_komutu_kategorize_et dosya komutlarını doğru kategorilerde."""
    assert _komutu_kategorize_et("ls", {"description": "list directory",
                                        "packages": ["coreutils"]}) == "dosya"
    assert _komutu_kategorize_et("cat", {"description": "concatenate files",
                                         "packages": ["coreutils"]}) == "dosya"
    assert _komutu_kategorize_et("grep", {"description": "search text",
                                          "packages": ["grep"]}) == "dosya"


def test_kategorize_et_ag():
    """_komutu_kategorize_et ağ komutlarını doğru kategorilerde."""
    assert _komutu_kategorize_et("ping", {"description": "send ICMP",
                                          "packages": ["iputils"]}) == "ağ"
    assert _komutu_kategorize_et("curl", {"description": "transfer URL",
                                          "packages": ["curl"]}) == "ağ"
    assert _komutu_kategorize_et("nmap", {"description": "network scan",
                                          "packages": ["nmap"]}) == "ağ"


def test_kategorize_et_sistem():
    """_komutu_kategorize_et sistem komutlarını doğru kategorilerde."""
    assert _komutu_kategorize_et("systemctl", {"description": "control systemd",
                                               "packages": ["systemd"]}) == "sistem"
    assert _komutu_kategorize_et("dpkg", {"description": "package manager",
                                          "packages": ["dpkg"]}) == "sistem"
    assert _komutu_kategorize_et("lscpu", {"description": "CPU info",
                                           "packages": ["util-linux"]}) == "sistem"


def test_kategorize_et_islem():
    """_komutu_kategorize_et işlem komutlarını doğru kategorilerde."""
    assert _komutu_kategorize_et("ps", {"description": "process status",
                                        "packages": ["procps"]}) == "işlem"
    assert _komutu_kategorize_et("kill", {"description": "terminate process",
                                          "packages": ["util-linux"]}) == "işlem"
    assert _komutu_kategorize_et("top", {"description": "display processes",
                                         "packages": ["procps"]}) == "sistem"


def test_kategorize_et_dizin():
    """_komutu_kategorize_et dizin komutlarını doğru kategorilerde."""
    assert _komutu_kategorize_et("tree", {"description": "directory tree",
                                          "packages": ["tree"]}) == "dizin"
    assert _komutu_kategorize_et("lsblk", {"description": "block devices",
                                           "packages": ["util-linux"]}) == "dizin"


def test_kategorize_et_diger():
    """Bilinmeyen komutlar 'diğer' kategorisine düşer."""
    assert _komutu_kategorize_et("xyzzy", {"description": "unknown command",
                                           "packages": []}) == "diğer"


def test_kaydet_ve_yukle():
    """Skorlar diske kaydedilir ve yeniden yüklenir."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _olustur_komut_ogrenme(root)
        _olustur_komut_katalog(root)

        beyn = KomutBeyn(root=root, seed=42)
        beyn.ogren("ls", True, 0.5, "dosya_bul")
        beyn.ogren("rm", False, -0.5, "dosya_sil")
        beyn.kaydet()

        # Yeni bir KomutBeyn oluşturup kaydedilen skorları yükle
        beyn2 = KomutBeyn(root=root, seed=42)
        assert beyn2.komut_skorlari["ls"] == beyn.komut_skorlari["ls"]
        assert beyn2.komut_skorlari["rm"] == beyn.komut_skorlari["rm"]
        assert beyn2.toplam_secim == beyn.toplam_secim
        assert beyn2.basarili_secim == beyn.basarili_secim
        assert beyn2.basarisiz_secim == beyn.basarisiz_secim


def test_bos_klasor():
    """Boş klasörde KomutBeyn hata vermemeli."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        beyn = KomutBeyn(root=root, seed=42)

        assert len(beyn.komut_bilgileri) == 0
        assert len(beyn.komut_skorlari) == 0

        secim = beyn.komut_sec("dosya_bul", [0.5] * 48)
        assert secim is None


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
