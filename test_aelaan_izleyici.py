#!/usr/bin/env python3
"""aelaan/izleyici.py için testler: envanter, tarama kapsamı, yol normalleştirme.

Çalıştırma (core/ dizininden):
    python3 test_aelaan_izleyici.py
    python3 -m pytest test_aelaan_izleyici.py
"""

import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from aelaan import izleyici
from aelaan.izleyici import AelaanBeyini


KAYNAK_A = '''\
class A:
    def m(self):
        self.enerji = self.aclik + 1

    def f(self):
        return self.m()


def serbest():
    return 1
'''

KAYNAK_B = '''\
def b1():
    return 2
'''


@contextmanager
def _ortam():
    """Geçici bir KOK + durum dosyaları kurar; izleyici.KOK'u ona çevirir."""
    eski_kok = izleyici.KOK
    eski_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as t:
        kok = Path(t).resolve() / "core"
        durum = Path(t).resolve() / "durum"
        kok.mkdir()
        durum.mkdir()
        izleyici.KOK = kok
        try:
            yield kok, durum
        finally:
            izleyici.KOK = eski_kok
            os.chdir(eski_cwd)


def _beyin(durum):
    """Tüm durum dosyaları geçici 'durum' dizininde olan bir AelaanBeyini üretir (canlı beyin.json'a dokunmaz)."""
    return AelaanBeyini(
        beyin_dosya=durum / "beyin.json",
        egitim_dosya=durum / "egitim.jsonl",
        kod_haritasi_dosya=durum / "kod_haritasi.json",
        sozluk_dosya=durum / "sozluk.json",
        ayar_dosya=durum / "ayar.json",
    )


def _olaylar(durum):
    """Geçici egitim.jsonl'deki olayları sözlük listesi olarak okur; dosya yoksa boş liste döner."""
    yol = durum / "egitim.jsonl"
    if not yol.exists():
        return []
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


# ------------------------------------------------------------------ 1) envanter

def test_ilk_tarama_envanteri_doldurur():
    """İlk taramada her .py dosyası envantere sınıf/def sayısı, imzalar ve etki bilgisiyle girer ve yeniden yüklemede korunur."""
    with _ortam() as (kok, durum):
        (kok / "a.py").write_text(KAYNAK_A, encoding="utf-8")
        (kok / "b.py").write_text(KAYNAK_B, encoding="utf-8")
        beyin = _beyin(durum)
        sonuc = beyin.tarla(kok)
        assert len(sonuc["yeni"]) == 2

        assert len(beyin.beyin_envanter) == 2
        a = beyin.beyin_envanter[str((kok / "a.py").resolve())]
        assert a["sinif"] == 1, a["sinif"]
        assert a["def"] == 3, a["def"]  # A.m, A.f, serbest
        assert set(a["imzalar"]) == {"A", "A.m", "A.f", "serbest"}
        assert "A.m" in a["etki"] and "enerji" in a["etki"]["A.m"]["yazar"]
        assert a["durum"] == "bekliyor"

        # diske yazılmış ve yeniden yüklenince duruyor
        beyin2 = _beyin(durum)
        assert len(beyin2.beyin_envanter) == 2


def test_ilk_tarama_ilk_dosyayi_def_olayina_bogmaz():
    """İlk kez görülen dosya 'def eklendi' değişikliği sayılmaz; sadece sonraki taramalardaki farklar raporlanır."""
    with _ortam() as (kok, durum):
        (kok / "a.py").write_text(KAYNAK_A, encoding="utf-8")
        sonuc = _beyin(durum).tarla(kok)
        assert sonuc["def_eklendi"] == []  # ilk görülen dosya "değişiklik" değil


def test_bozuk_dosya_envanteri_kirletmez():
    """Sözdizimi hatalı dosya envantere girmez; yalnızca 'dosya_bozuk' olayı yazılır."""
    with _ortam() as (kok, durum):
        (kok / "kirik.py").write_text("def x(:\n", encoding="utf-8")
        (kok / "b.py").write_text(KAYNAK_B, encoding="utf-8")
        beyin = _beyin(durum)
        beyin.tarla(kok)
        assert str((kok / "kirik.py").resolve()) not in beyin.beyin_envanter
        assert len(beyin.beyin_envanter) == 1
        assert any(o["olay"] == "dosya_bozuk" for o in _olaylar(durum))


def test_envanter_bos_eski_durum_iyilesir():
    """Dosyalar kayıtlı ama envanter boş (eski beyin.json) -> sonraki taramada dolar."""
    with _ortam() as (kok, durum):
        (kok / "a.py").write_text(KAYNAK_A, encoding="utf-8")
        beyin = _beyin(durum)
        beyin.tarla(kok)
        yeni_sayisi = sum(o["olay"] == "yeni" for o in _olaylar(durum))

        beyin.beyin_envanter = {}
        beyin._kaydet()
        beyin2 = _beyin(durum)
        assert beyin2.beyin_envanter == {}
        beyin2.tarla(kok)
        assert len(beyin2.beyin_envanter) == 1
        # iyileşme sahte "yeni" olayı üretmemeli
        assert sum(o["olay"] == "yeni" for o in _olaylar(durum)) == yeni_sayisi


def test_degisen_dosyada_def_farki_hesaplanir():
    """Var olan dosyaya yeni fonksiyon eklenince sonraki tarama 'def_eklendi' içinde onu bildirir ve sayaçları günceller."""
    with _ortam() as (kok, durum):
        (kok / "a.py").write_text(KAYNAK_A, encoding="utf-8")
        beyin = _beyin(durum)
        beyin.tarla(kok)
        (kok / "a.py").write_text(KAYNAK_A + "\n\ndef yeni_fonk():\n    return 3\n", encoding="utf-8")
        sonuc = beyin.tarla(kok)
        assert sonuc["def_eklendi"] == ["yeni_fonk"], sonuc["def_eklendi"]
        a = beyin.beyin_envanter[str((kok / "a.py").resolve())]
        assert a["def"] == 4 and a["sinif"] == 1


def test_utf8_olmayan_py_taramayi_dusurmez():
    """UTF-8 olmayan veya NUL baytı içeren .py dosyaları taramayı çökertmez; envantere girmeden atlanır."""
    with _ortam() as (kok, durum):
        (kok / "latin.py").write_bytes(b"# \xe7\xf6\xfc\ndef x():\n    return 1\n")
        (kok / "null.py").write_bytes(b"def y():\n    return 1\x00\n")
        (kok / "b.py").write_text(KAYNAK_B, encoding="utf-8")
        beyin = _beyin(durum)
        sonuc = beyin.tarla(kok)  # çökmemeli
        assert len(sonuc["yeni"]) == 3
        assert list(beyin.beyin_envanter) == [str((kok / "b.py").resolve())]


def test_bozuk_dosya_olayi_her_taramada_tekrarlanmaz():
    """Aynı bozuk içerik için 'dosya_bozuk' olayı bir kez yazılır; içerik değişip hâlâ bozuksa yeniden yazılır."""
    with _ortam() as (kok, durum):
        kirik = kok / "kirik.py"
        kirik.write_text("def x(:\n", encoding="utf-8")
        beyin = _beyin(durum)
        for _ in range(3):
            beyin.tarla(kok)
        sayi = lambda: sum(o["olay"] == "dosya_bozuk" for o in _olaylar(durum))
        assert sayi() == 1, sayi()
        kirik.write_text("def y(:\n", encoding="utf-8")  # içerik değişti, hâlâ bozuk
        beyin.tarla(kok)
        assert sayi() == 2, sayi()


# ------------------------------------------------------------------ 2) kapsam

def test_dar_tarama_kapsam_disini_silmez():
    """Alt klasöre daraltılmış tarama, kapsam dışındaki dosyaları 'silindi' saymaz."""
    with _ortam() as (kok, durum):
        (kok / "sub").mkdir()
        (kok / "a.py").write_text(KAYNAK_A, encoding="utf-8")
        (kok / "sub" / "c.py").write_text(KAYNAK_B, encoding="utf-8")
        beyin = _beyin(durum)
        beyin.tarla(kok)
        assert len(beyin.dosyalar) == 2

        sonuc = beyin.tarla(kok / "sub")  # dar kapsam
        assert sonuc["silindi"] == [], sonuc["silindi"]
        assert len(beyin.dosyalar) == 2
        assert len(beyin.beyin_envanter) == 2
        assert not any(o["olay"] == "silindi" for o in _olaylar(durum))


def test_kapsam_icinde_gercek_silme_yine_yakalanir():
    """Kapsam içindeki gerçek silme yakalanır; kapsam dışındaki kayıtlar dokunulmadan kalır."""
    with _ortam() as (kok, durum):
        (kok / "sub").mkdir()
        (kok / "a.py").write_text(KAYNAK_A, encoding="utf-8")
        c = kok / "sub" / "c.py"
        c.write_text(KAYNAK_B, encoding="utf-8")
        beyin = _beyin(durum)
        beyin.tarla(kok)

        c.unlink()
        sonuc = beyin.tarla(kok / "sub")
        assert sonuc["silindi"] == [str(c.resolve())]
        assert str(c.resolve()) not in beyin.dosyalar
        assert str(c.resolve()) not in beyin.beyin_envanter
        assert str((kok / "a.py").resolve()) in beyin.dosyalar  # dışarıdaki dokunulmadı


# ------------------------------------------------------------------ 3) yol

def test_gorele_yol_goreli_girdiyi_cwd_ye_gore_cozmez():
    """Göreli yol çalışma dizinine göre çözülmez; 'aelaan/' içinden çalışınca başa fazladan 'aelaan/' eklenmez."""
    with _ortam() as (kok, durum):
        (kok / "aelaan").mkdir()
        os.chdir(kok / "aelaan")
        assert izleyici._gorele_yol("aelaan/x.py") == "aelaan/x.py"
        assert izleyici._gorele_yol(kok / "aelaan" / "x.py") == "aelaan/x.py"


def test_yol_tekrarli_yukleme_kaydetmede_sismez():
    """Alt dizinden çalışırken tekrarlı yükle/kaydet döngüsü yolu şişirmez ('aelaan/aelaan/...' oluşmaz)."""
    with _ortam() as (kok, durum):
        (kok / "aelaan").mkdir()
        (kok / "aelaan" / "x.py").write_text(KAYNAK_B, encoding="utf-8")
        os.chdir(kok / "aelaan")  # hatayı tetikleyen çalışma dizini
        for _ in range(5):
            beyin = _beyin(durum)
            beyin.tarla(kok)
        veri = json.loads((durum / "beyin.json").read_text(encoding="utf-8"))
        yollar = [v["yol"] for v in veri["dosyalar"].values()]
        assert yollar == ["aelaan/x.py"], yollar


def test_onceden_sismis_yol_kendini_onarir():
    """Canlı sistemde görülen şişmiş yol kaydı sonraki taramada doğru göreli yola onarılır."""
    with _ortam() as (kok, durum):
        (kok / "aelaan").mkdir()
        dosya = kok / "aelaan" / "x.py"
        dosya.write_text(KAYNAK_B, encoding="utf-8")
        beyin = _beyin(durum)
        beyin.tarla(kok)

        veri = json.loads((durum / "beyin.json").read_text(encoding="utf-8"))
        for v in veri["dosyalar"].values():
            v["yol"] = "aelaan/aelaan/aelaan/x.py"  # canlı sistemde görülen bozulma
        (durum / "beyin.json").write_text(json.dumps(veri), encoding="utf-8")

        beyin2 = _beyin(durum)
        beyin2.tarla(kok)
        veri2 = json.loads((durum / "beyin.json").read_text(encoding="utf-8"))
        assert [v["yol"] for v in veri2["dosyalar"].values()] == ["aelaan/x.py"]


def test_kod_haritasi_yeniden_yuklenince_bulunur():
    """Eklenen kod haritası kaydı diske yazılır ve yeni bir beyin nesnesi yüklendiğinde bulunur."""
    with _ortam() as (kok, durum):
        (kok / "aelaan").mkdir()
        dosya = kok / "aelaan" / "x.py"
        dosya.write_text(KAYNAK_B, encoding="utf-8")
        beyin = _beyin(durum)
        beyin.kod_harita_ekle(dosya, "b1", "iki döndürür")
        assert len(beyin.kod_parcalari(dosya)) == 1

        beyin2 = _beyin(durum)
        parcalar = beyin2.kod_parcalari(dosya)
        assert [p.kod_parcasi for p in parcalar] == ["b1"], parcalar


if __name__ == "__main__":
    import sys
    import traceback

    testler = [(a, f) for a, f in sorted(globals().items())
               if a.startswith("test_") and callable(f)]
    hatalar = 0
    for ad, f in testler:
        try:
            f()
            print(f"  ok    {ad}")
        except Exception:
            hatalar += 1
            print(f"  HATA  {ad}")
            traceback.print_exc()
    print(f"\n{len(testler) - hatalar}/{len(testler)} geçti")
    sys.exit(1 if hatalar else 0)
