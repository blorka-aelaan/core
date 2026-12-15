"""BenlikSnapshot — yaşayan organizmanın kimlik, hedef ve gelişim kanıtını kaydeder."""
from __future__ import annotations
import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

SINAPSHOT_DOSYA = "benlik.json"

class BenlikSnapshot:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.yol = self.root / "zeka" / SINAPSHOT_DOSYA
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        self.veri: Dict[str, Any] = self.yukle()

    def yukle(self) -> Dict[str, Any]:
        if self.yol.exists():
            try:
                veri = json.loads(self.yol.read_text(encoding="utf-8") )
                if isinstance(veri, dict):
                    return veri
            except (OSError, ValueError):
                pass
        return {"surum": 1, "dogum": time.time(), "son_guncelleme": time.time(), "kimlik": {}, "hedefler": {}, "asm": {}, "sistem": {}, "gelisim": [], "karar_gecmisi": []}

    def kaydet(self, tik: int = 0, kimlik: Optional[Dict[str, Any]] = None, hedefler: Optional[Dict[str, Any]] = None, asm: Optional[Dict[str, Any]] = None, sistem: Optional[Dict[str, Any]] = None) -> bool:
        veri = dict(self.veri)
        veri.update({
            "surum": 1,
            "son_guncelleme": time.time(),
            "son_tik": int(tik),
            "kimlik": dict(kimlik or veri.get("kimlik", {})),
            "hedefler": dict(hedefler or veri.get("hedefler", {})),
            "asm": dict(asm or veri.get("asm", {})),
            "sistem": dict(sistem or veri.get("sistem", {})),
        })
        tmp = self.yol.with_suffix(".tmp")
        tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.yol)
        self.veri = veri
        return True
    def gelisim_ekle(self, olay: Dict[str, Any]) -> None:
        gelisim = list(self.veri.get("gelisim", []))
        gelisim.append(dict(olay, zaman=time.time()))
        del gelisim[:-200]
        self.veri["gelisim"] = gelisim
        tmp = self.yol.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.veri, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.yol)

    def karar_kaydet(self, karar: Dict[str, Any]) -> None:
        kayit = dict(karar, zaman=time.time())
        self.veri["son_karar"] = kayit
        gecmis = list(self.veri.get("karar_gecmisi", []))
        gecmis.append(kayit)
        del gecmis[:-200]
        self.veri["karar_gecmisi"] = gecmis
        tmp = self.yol.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.veri, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.yol)
        return True
