#!/usr/bin/env python3
"""BFS_ATLA_BEAM davranışını denetle: BFS tükenmiş + zor görev => beam atlanır."""
import sys, os, tempfile, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "uzuv"))
import asm_ogren as ao
from pathlib import Path

print("BFS_ATLA_BEAM =", ao.BFS_ATLA_BEAM)
_EMU = ao.Emulator()
_GEN = ao.TaskGenerator(_EMU, ao.OPS, ao.CURRICULUM)
_ASM = ao.AsmUzuv(root=Path(tempfile.mkdtemp()))
rng = random.Random(7)

found = 0; skipped = 0; solved_bfs = 0; exhausted_none = 0
for i in range(30):
    t = _GEN.generate(_ASM, rng, 1, 4)
    if t is None:
        continue
    found += 1
    solver = ao.BeamSearchSolver(ao.Emulator(), ao.OPS, ao.CURRICULUM)
    res = solver.solve_bfs(_ASM, t, 1, record_to_brain=False)
    ex = getattr(solver, "_bfs_exhausted", None)
    if res is not None:
        solved_bfs += 1
        print(f"task {found}: len_prog={len(t.program)} bfs_solved=True exhausted={ex}")
    elif ex and len(t.program) > 3:
        exhausted_none += 1
        skipped += 1
        print(f"task {found}: len_prog={len(t.program)} bfs_solved=False exhausted=True  -> WOULD SKIP BEAM")
    else:
        print(f"task {found}: len_prog={len(t.program)} bfs_solved=False exhausted={ex} -> beam denenecek")

print(f"\nfound={found} solved_bfs={solved_bfs} exhausted_skip={skipped}")
print("BFS_ATLA_BEAM=" + ("1" if ao.BFS_ATLA_BEAM else "0") + " -> skip mantigi aktif mi:", ao.BFS_ATLA_BEAM)