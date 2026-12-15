#!/usr/bin/env python3
"""run() döngüsünde ASM_BFS_ATLA_BEAM=1 ile beam_skipped kaynağının oluşup oluşmadığını denetle."""
import sys, os, tempfile, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "uzuv"))
import asm_ogren as ao
from pathlib import Path

print("BFS_ATLA_BEAM =", ao.BFS_ATLA_BEAM)
assert ao.BFS_ATLA_BEAM, "Bu test ASM_BFS_ATLA_BEAM=1 ile calistirilmali"

asm = ao.AsmUzuv(root=Path(tempfile.mkdtemp()))
state = ao.LearningState(Path(tempfile.mkdtemp()) / "s.json")
ogr = ao.AssemblyLearner(asm, state, ao.CURRICULUM, ao.OPS, ao.Emulator(), random.Random(3))
ogr.run(0.3)

h = state.history
skipped = [g for g in h if g.get("kaynak") == "beam_skipped"]
bfs = [g for g in h if g.get("kaynak") == "bfs"]
beam = [g for g in h if g.get("kaynak") == "beam"]
print(f"toplam={len(h)} bfs={len(bfs)} beam_skipped={len(skipped)} beam={len(beam)}")
for g in skipped:
    print("  SKIPPED: seviye=", g["seviye"], "uzunluk=", g["uzunluk"], "cozuldu=", g["cozuldu"], "kaynak=", g["kaynak"])
assert len(skipped) >= 1, "en az bir beam_skipped bekleniyordu"
print("OK: beam_skipped kaynagi run() dogrulamasi basarili")