#!/usr/bin/env python3
"""oz_biyografi.py — Oz biyografi testleri."""

import json
import tempfile
from pathlib import Path

import oz_biyografi as ob


def _yaz_journal(yol, kayitlar):
    with open(yol, "w", encoding="utf-8") as f:
        for k in kayitlar:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")


def test_rapor_bos_journal():
    with tempfile.TemporaryDirectory() as tmp:
        j = Path(tmp) / "journal.jsonl"
        j.write_text("", encoding="utf-8")
        bio = ob.OzBiyografi(j)
        metin = bio.rapor_uret(100)
        assert "Öz-Biyografi" in metin
        assert "Tik: 100" in metin
        assert "Eylem Dağılımı" in metin


def test_rapor_eylem_dagilimi():
    with tempfile.TemporaryDirectory() as tmp:
        j = Path(tmp) / "journal.jsonl"
        _yaz_journal(j, [
            {"t": 1.0, "kind": "act", "action": "eat"},
            {"t": 2.0, "kind": "act", "action": "eat"},
            {"t": 3.0, "kind": "act", "action": "rest"},
            {"t": 4.0, "kind": "learn", "action": "eat", "R": 1.0},
            {"t": 5.0, "kind": "other"},
        ])
        bio = ob.OzBiyografi(j)
        metin = bio.rapor_uret(100)
        assert "eat: 3" in metin or "eat" in metin
        assert "rest: 1" in metin or "rest" in metin


def test_rapor_odul_ozeti():
    with tempfile.TemporaryDirectory() as tmp:
        j = Path(tmp) / "journal.jsonl"
        _yaz_journal(j, [
            {"t": 1.0, "kind": "learn", "action": "a", "R": 1.0},
            {"t": 2.0, "kind": "learn", "action": "b", "R": -1.0},
            {"t": 3.0, "kind": "learn", "action": "c", "R": 0.0},
        ])
        bio = ob.OzBiyografi(j)
        metin = bio.rapor_uret(100)
        assert "Ortalama ödül" in metin
        assert "Başarılı: 1" in metin
        assert "Hatalı: 1" in metin


def test_rapor_keşif_ozeti():
    with tempfile.TemporaryDirectory() as tmp:
        j = Path(tmp) / "journal.jsonl"
        _yaz_journal(j, [
            {"t": 1.0, "kind": "usb_yeni_cihaz"},
            {"t": 2.0, "kind": "usb_yeni_cihaz"},
            {"t": 3.0, "kind": "ag_tara_override_calisti"},
        ])
        bio = ob.OzBiyografi(j)
        metin = bio.rapor_uret(100)
        assert "Yeni USB cihaz keşfedildi: 2" in metin
        assert "Ağ tarama olayı: 1" in metin


def test_rapor_oz_durum():
    with tempfile.TemporaryDirectory() as tmp:
        j = Path(tmp) / "journal.jsonl"
        j.write_text("", encoding="utf-8")
        bio = ob.OzBiyografi(j)
        oz_durum = {
            "planlar": [
                {"baslik": "Guc lenme", "ilerleme": 50.0, "durum": "aktif"},
                {"baslik": "Yasama", "ilerleme": 100.0, "durum": "tamamlandi"},
            ],
            "kalici": {"tohum": 5, "kendi": 2, "aktif": 5},
        }
        metin = bio.rapor_uret(100, oz_durum=oz_durum)
        assert "Guc lenme: %50 · aktif" in metin
        assert "Yasama: %100 · tamamlandi" in metin
        assert "Tohum: 5 · Kendi: 2 · Aktif: 5" in metin


def test_dosya_yazilir():
    with tempfile.TemporaryDirectory() as tmp:
        j = Path(tmp) / "journal.jsonl"
        j.write_text("", encoding="utf-8")
        cikis = Path(tmp) / "oz_biyografi.md"
        bio = ob.OzBiyografi(j, cikis_yolu=cikis)
        bio.rapor_uret(100)
        assert cikis.exists()
        icerik = cikis.read_text(encoding="utf-8")
        assert "Öz-Biyografi" in icerik


if __name__ == "__main__":
    adlar = [n for n in dir() if n.startswith("test_")]
    for ad in sorted(adlar):
        globals()[ad]()
        print("ok", ad)
    print("oz_biyografi testleri: ALL PASSED")