"""Candidate/stable surum yoneticisi. Otomatik canli degisim yapmaz."""
from __future__ import annotations
import hashlib
import json
import py_compile
import shutil
import subprocess
import subprocess
import time
from pathlib import Path
from typing import Any, Dict

class SurumYoneticisi:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.kok = self.root / "surumler"
        self.candidate = self.kok / "candidate"
        self.stable = self.kok / "stable"
        self.manifest = self.kok / "surumler.json"
        self.candidate.mkdir(parents=True, exist_ok=True)
        self.stable.mkdir(parents=True, exist_ok=True)
        self.veri = self._manifest_yukle()

    def _manifest_yukle(self) -> Dict[str, Any]:
        if self.manifest.exists():
            try:
                veri = json.loads(self.manifest.read_text(encoding="utf-8"))
                if isinstance(veri, dict):
                    return veri
            except (OSError, ValueError):
                pass
        return {"surum": 1, "aktif_stable": None, "onceki_stable": None, "candidate": None, "gecmis": []}

    def _manifest_kaydet(self) -> None:
        tmp = self.manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.veri, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.manifest)

    def candidate_kaydet(self, dosyalar: Dict[str, str], gerekce: str = "") -> Dict[str, Any]:
        if self.candidate.exists():
            shutil.rmtree(self.candidate)
        self.candidate.mkdir(parents=True, exist_ok=True)
        kayit = {"gerekce": str(gerekce), "zaman": time.time(), "dosyalar": sorted(dosyalar)}
        for relatif, icerik in dosyalar.items():
            hedef = (self.candidate / relatif).resolve()
            try:
                hedef.relative_to(self.candidate.resolve())
            except ValueError:
                raise ValueError("candidate yolu disi")
            if not hedef.name.endswith(".py"):
                raise ValueError("yalnizca .py candidate dosyasi")
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_text(str(icerik), encoding="utf-8")
        ham = json.dumps(kayit, sort_keys=True, ensure_ascii=False).encode("utf-8")
        kayit["id"] = hashlib.sha1(ham).hexdigest()[:12]
        kayit["sha1"] = hashlib.sha1(b"".join(str(dosyalar[k]).encode("utf-8") for k in sorted(dosyalar))).hexdigest()[:12]
        self.veri["candidate"] = kayit
        self._manifest_kaydet()
        return kayit

    def odakli_testleri_calistir(self) -> Dict[str, Any]:
        testler = ["test_atolye_onarim.py", "test_organism_asm.py", "test_organism_sleep.py", "test_surum_yonetimi.py"]
        mevcut = [ad for ad in testler if (self.root / ad).exists()]
        sonuclar = []
        for ad in mevcut:
            try:
                p = subprocess.run(["python3", ad], cwd=str(self.root), capture_output=True, text=True, timeout=120)
                sonuclar.append({"test": ad, "rc": p.returncode, "cikti": (p.stdout + p.stderr)[-500:]})
            except (OSError, subprocess.TimeoutExpired) as exc:
                sonuclar.append({"test": ad, "rc": -1, "cikti": type(exc).__name__})
        return {"basarili": all(r["rc"] == 0 for r in sonuclar), "test_sayisi": len(sonuclar), "sonuclar": sonuclar}

    def candidate_dogrula(self) -> Dict[str, Any]:
        hatalar = []
        dosyalar = sorted(self.candidate.rglob("*.py"))
        for yol in dosyalar:
            try:
                py_compile.compile(str(yol), doraise=True)
            except py_compile.PyCompileError as exc:
                hatalar.append({"dosya": str(yol.relative_to(self.candidate)), "hata": str(exc)[:300]})
        return {"basarili": not hatalar, "dosya_sayisi": len(dosyalar), "hatalar": hatalar}

    def candidate_stable_yap(self, onay: bool = False) -> Dict[str, Any]:
        dogrulama = self.candidate_dogrula()
        if not onay:
            return {"uygulandi": False, "neden": "acik onay yok", "dogrulama": dogrulama}
        if not dogrulama["basarili"]:
            return {"uygulandi": False, "neden": "candidate derleme hatasi", "dogrulama": dogrulama}
        test_dogrulama = self.odakli_testleri_calistir()
        if not test_dogrulama["basarili"]:
            return {"uygulandi": False, "neden": "odakli test hatasi", "dogrulama": dogrulama, "test_dogrulama": test_dogrulama}
        candidate = self.veri.get("candidate") or {}
        dosyalar = candidate.get("dosyalar", [])
        eski_stable = self.veri.get("aktif_stable")
        if eski_stable and self.stable.exists():
            self.veri["onceki_stable"] = eski_stable
            eski_kok = self.kok / "archive" / eski_stable
            eski_kok.parent.mkdir(parents=True, exist_ok=True)
            if eski_kok.exists():
                shutil.rmtree(eski_kok)
            shutil.copytree(self.stable, eski_kok)
        for ad in dosyalar:
            kaynak = (self.candidate / ad).resolve()
            hedef_stable = (self.stable / ad).resolve()
            hedef_stable.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef_stable)
            hedef_canli = (self.root / ad).resolve()
            hedef_canli.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef_canli)
        self.veri["aktif_stable"] = candidate.get("id")
        self.veri.setdefault("gecmis", []).append({"id": candidate.get("id"), "zaman": time.time(), "durum": "stable"})
        del self.veri["gecmis"][:-200]
        self._manifest_kaydet()
        return {"uygulandi": True, "stable": candidate.get("id"), "dosyalar": dosyalar}


    def stable_geri_al(self, onay: bool = False) -> Dict[str, Any]:
        if not onay:
            return {"uygulandi": False, "neden": "acik onay yok"}
        onceki_id = self.veri.get("onceki_stable")
        kaynak_kok = (self.kok / "archive" / onceki_id) if onceki_id else self.stable
        stable_dosyalar = sorted(kaynak_kok.rglob("*.py"))
        for kaynak in stable_dosyalar:
            ad = str(kaynak.relative_to(kaynak_kok))
            hedef = (self.root / ad).resolve()
            hedef.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef)
        if onceki_id:
            self.veri["aktif_stable"] = onceki_id
            self.veri.setdefault("gecmis", []).append({"id": onceki_id, "zaman": time.time(), "durum": "rollback"})
            del self.veri["gecmis"][:-200]
            self._manifest_kaydet()
        return {"uygulandi": True, "dosya_sayisi": len(stable_dosyalar)}

