#!/usr/bin/env python3
"""Candidate/stable surum yoneticisi testleri."""
import tempfile
from pathlib import Path
from surum_yonetimi import SurumYoneticisi

with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    yon = SurumYoneticisi(root)
    yon.candidate_kaydet({"deneme.py": "if True print(1)"}, "gecersiz kod testi")
    assert not yon.candidate_dogrula()["basarili"]
    assert yon.candidate_stable_yap(onay=True)["uygulandi"] is False

    yon.candidate_kaydet({"deneme.py": "x = 1"}, "guncelleme")
    assert yon.candidate_dogrula()["basarili"] is True
    assert yon.candidate_stable_yap(onay=False)["uygulandi"] is False
    assert not (root / "deneme.py").exists()
    promoted = yon.candidate_stable_yap(onay=True)
    assert promoted["uygulandi"] is True
    assert (root / "deneme.py").read_text(encoding="utf-8") == "x = 1"
    assert yon.stable_geri_al(onay=False)["uygulandi"] is False
    (root / "deneme.py").write_text("y = 2", encoding="utf-8")
    rollback = yon.stable_geri_al(onay=True)
    assert rollback["uygulandi"] is True
    assert (root / "deneme.py").read_text(encoding="utf-8") == "x = 1"

print("surum yoneticisi testleri: ALL PASSED")
