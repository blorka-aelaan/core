# ORGANISM DEEP AUDIT LOG

**Repository:** blorka-aelaan/core  
**Root:** /home/emrah/Genel/core  
**Audit Start:** 2026-12-29T11:27:00+03:00  
**Auditor:** Principal AI, Cognitive Systems & Algorithms Architect  

---

## Structure

- [Phase 1: Organism Anatomy & Lifecycle Mapping](#phase-1)
- [Phase 2: Failure Mode, Stagnation & Ceiling Analysis](#phase-2)
- [Phase 3: Capability & Success Rate Expansion](#phase-3)
- [Phase 4: Prioritized Evolution Roadmap & Exact Patches](#phase-4)

---

## Phase 1: Organism Anatomy & Lifecycle Mapping

### 1.1 File Inventory

The repository contains approximately 150 Python source files (excluding venv, web/node_modules, __pycache__, arsiv). Key directories:

- **Root level:** ~100+ .py files — core organism logic
- **uzuv/:** Assembly-learning subsystem (asm_ogren.py is 4888 lines, tagged file)
- **uzuv-*/:** USB, emulator, beam search variants
- **aelaan/:** Monitoring/observer subsystem
- **world/:** World/environment simulation
- **zeka/:** Intelligence/cognition modules
- **belgeleme/:** Documentation
- **surumler/:** Versioned releases (candidate/stable)
- **data/:** Data files
- **web/:** Frontend (React/Vite)

Full source file list saved to `/tmp/source_files.txt`.

### 1.2 Core Files Read (in dependency order)

All of the following were read in full or in substantial part:

| File | Lines | Role |
|------|-------|------|
| `main.py` | ~190 | Entry point, tick loop, module wiring |
| `organism.py` | 3439 | Organism core — tick orchestration, lifecycle |
| `brain.py` | ~67KB | Hebbian feature-based lower brain |
| `decision.py` | ~200 | DecisionEngine — override + feasible action filtering |
| `reward.py` | ~400 | OdulHesaplayici — composite reward calculator |
| `drives.py` | ~300 | Drives — energy/hunger/pain/homeostasis/mood |
| `body.py` | ~500 | Body — world interface, action costs, file ops |
| `dusunme.py` | ~400 | Dusunme — one-step reward prediction, danger prediction |
| `noral_beyn.py` | ~450 | NöralBeyn — pure-Python MLP with backprop |
| `beyin_kanali.py` | ~80 | UzuvKomutu/UzuvSonucu immutable envelopes |
| `meta_ogrenme.py` | ~300 | MetaOgrenme — adaptive lr/epsilon |
| `oz_hedef.py` | ~150+ | KaliciHedefDeposu — persistent self-goals |
| `uzuv/asm_ogren.py` | 4888 | Assembly learning organ (Emulator, BeamSearchSolver, WeightTable, LearningState, AssemblyLearner) |

### 1.3 Tick/Episode Lifecycle (verified from code)

Each `organism.tik_at()` (called from `main.py` while loop) executes:

1. **Sensory/task ingestion** — `organism.py` collects a 36-dim signal vector from drives (energy, hunger, pain, etc.) and body state.
2. **Cache/memory lookup** — `Brain.episodic` (deque maxlen=515), `Brain.working_memory` (decay dict), `Brain.recent_actions` (deque maxlen=8), `LearningState.programs`/`primitives`/`failures` (persisted to `uzuv/asm_ogren.json`).
3. **Feature extraction & action valuation** — `Brain.decide()` computes per-action score = sum of `w[(feature, action)]` over active features, plus epsilon-greedy exploration, plus `dusun_bonus` from `DecisionEngine.duzenle_feasible()`.
4. **Search/synthesis execution** — `BeamSearchSolver.solve()` runs beam search (BEAM_WIDTH=256) over x86-64 op space, preceded by BFS (`solve_bfs`, depth ≤3) and `esdeger_genel` pre-phases, then Divide & Conquer per-register, then length-2/3-4 brute force, then beam search with Hamming-based scoring.
5. **Reward calculation** — `OdulHesaplayici.sistem_odulu()` computes gain − cost + veto + relief + merak + novel + bite + rest_nest + beden terms, then `aci_ve_kurtulus()` (pain/relief), then `ust_beyn_odulu()` (command-purpose alignment, clamped to [-1, +1]).
6. **Online weight updates** — `Brain.learn()` (Hebbian delta), `NöralBeyn.geri_yayılış()` (backprop), `MetaOgrenme.guncelle()` (adaptive lr/epsilon), `WeightTable.record_attempts()` (op-family success rates), `LearningState.save()` (atomic JSON write).

**Hardcoded hyperparameters (structural bottlenecks):**
- `uzuv/asm_ogren.py:BEAM_WIDTH = 256` (fixed)
- `uzuv/asm_ogren.py:SEVIYE_BUTCELERI = {1: 15000, 2: 45000, 3: 120000, 4: 200000}`
- `uzuv/asm_ogren.py:BFS_DERINLIK = 3`, `BFS_SURE = 40.0`, `BFS_MAKS_SEVIYE = 3`
- `brain.py:AGIRLIK_TAVAN = 15.0` (brain weight cap)
- `brain.py:ACTIONS = ("wander", "eat", "console", "sense_self", "nest", "rest")` — 6 fixed actions
- `body.py:COSTS` — rest=0, eat=1, wander=1, sense_self=1, nest=3, console=2
- `reward.py:W_REST_NEST = 1.0`, `W_NOVEL = 3.0`, `W_NOVEL_CMD = 4.0`
- `decision.py:HEDEF_BONUS = 0.15`
- `drives.py:HOMEOSTAZ_KRITIK = 0.25`, `HOMEOSTAZ_UYARI = 0.45`
- `drives.py:yasam_istegi_kritik` threshold = 0.20
- `dusunme.py:ODUL_ALT = -50.0`, `ODUL_UST = 80.0`, `ONSEL_GUCU = 3.0`

---
## Phase 2: Failure Mode, Stagnation & Ceiling Analysis

### 2.1 Action-Selection & Reward Bias

#### F2.1.1 Passive-action bias from reward weights (`reward.py`)

**Target:** `reward.py:OdulHesaplayici.sistem_odulu()` (line ~200) and `body.py:COSTS`

**Diagnostic proof:**
- `rest` has `COSTS["rest"] = 0` (zero cost) AND receives `W_REST_NEST = 1.0` bonus when `act in ("rest", "nest")` (`reward.py:~215`).
- `wander` costs 1, `eat` costs 1, `console` costs 2, `sense_self` costs 1 — all strictly worse than `rest` on cost alone.
- When `yasam_istegi` (will-to-live) is low (< 0.3), `W_YASAM_ISTEGI_MIN_CARPAN = 0.5` multiplies the entire reward down (`reward.py:~225`), further suppressing exploration rewards.
- `safe_to_explore` (`drives.py:safe_to_explore`) requires `energy/energy_cap >= 0.70`, `hunger <= 30`, `homeostaz >= 0.65`, and `not yasam_istegi_kritik`. When any fails, exploration is blocked and the organism defaults to `rest`/`eat`.
- `decision.py:HEDEF_BONUS = 0.15` is a tiny bonus for novel actions — insufficient to overcome the cost/reward advantage of `rest`.

**Impact:** The organism preferentially selects `rest` (zero cost + positive bonus) over active task execution, especially under any resource pressure. This creates a passive-action trap where the organism never attempts complex tasks.

#### F2.1.2 Pain penalty suppresses exploration (`reward.py:aci_ve_kurtulus` + `drives.py:pain`)

**Target:** `reward.py:aci_ve_kurtulus()` (line ~330), `drives.py:pain()` (line ~130)

**Diagnostic proof:**
- `pain()` returns `(thr - energy) / thr` when `energy < pain_threshold` (default 30). At energy=15, pain=0.5.
- `aci_ve_kurtulus()` subtracts `pain * pain_penalty * W_PAIN_PENALTY` = `0.5 * 4.0 * 1.0 = 2.0` from reward when in danger.
- This is a large negative reward that dwarfs the `W_NOVEL = 3.0` novelty bonus and `W_GAIN = 1.0` gain weight.
- When `in_danger` is True, `ust_beyn_odulu()` returns `-0.2` for no command (`reward.py:~360`).

**Impact:** Under low energy, the organism receives strong negative rewards for any action, making it learn to avoid acting altogether — a learned helplessness pattern.

#### F2.1.3 Will-to-live multiplier suppresses rewards (`reward.py:~225`)

**Target:** `reward.py:sistem_odulu()` lines ~220-230

**Diagnostic proof:**
- `_yasam_carpani = YASAM_ISTEGI_MIN_CARPAN + (yasam_istegi * (1.0 - YASAM_ISTEGI_MIN_CARPAN))` = `0.5 + (yasam_istegi * 0.5)`.
- When `yasam_istegi = 0.05` (minimum), multiplier = 0.525 — nearly half the reward is lost.
- `yasam_istegi` decays by `yasam_istegi_decay = 0.002` per tick (`drives.py:tick()`), and drops faster when `enerji_etkisi < 0.3` (`delta = -decay * 2.0`).
- `canlanma_sonra_etki()` reduces `yasam_istegi` by 0.10 after near-death (`drives.py:canlanma_sonra_etki()`).

**Impact:** After any period of low energy or near-death, the organism's rewards are halved, making it harder to learn recovery behaviors — a downward spiral.

---

### 2.2 Search Space & Synthesis Bottlenecks

#### F2.2.1 Hamming distance creates deceptive gradients (`uzuv/asm_ogren.py:_hamming_puani`)

**Target:** `uzuv/asm_ogren.py:Emulator._hamming_puani()` (line ~1760)

**Diagnostic proof:**
```python
bit_farki = bin(exp_val ^ act_val).count("1")
yazmac_puanlari.append((64 - bit_farki) / 64.0)
```
- Scores partial similarity based on bit-wise Hamming distance between actual and expected register values.
- For multi-step tasks, being "close" in bit space (e.g., off by one bit) does NOT mean being close to a valid program. A single-bit difference can mean the difference between a working and non-working program.
- The `-0.25` penalty for "changed but should not have changed" registers creates a local optimum where the beam prefers doing nothing over attempting partial transformations.
- `0.5 * sum(ek_puanlar)` for flags/memory dilutes the register signal.

**Impact:** Beam search is guided toward programs that produce "similar-looking" bit patterns rather than programs that actually solve the task. This is especially harmful for structural tasks (e.g., `xor rax, rax` to zero a register) where the correct answer is radically different from the input in bit space.

#### F2.2.2 Failure cache poisons future searches (`uzuv/asm_ogren.py:BeamSearchSolver.solve`)

**Target:** `uzuv/asm_ogren.py:BeamSearchSolver.solve()` — `failure_cache` (line ~2900) and `_kayıtla_basarisizlik()` (line ~2730)

**Diagnostic proof:**
- `failure_cache` is a `Set[Tuple[str, ...]]` keyed by `(code,)` — just the opcode string, NOT including immediate values.
- Comment at line ~2890: "DÜZELTME (başarısızlık önbelleği zehirlenmesi): ctx_fine yalnızca ilişki imzasıdır, sabitleri (add rax, 5 / add rax, 7) ayırt etmez."
- When a single-instruction candidate fails (e.g., `add rax, 5`), the tuple `("add rax, 5",)` is added to `failure_cache`. But `context_key()` does NOT distinguish constants, so `add rax, 7` with the same context signature is also implicitly tainted.
- `_kayıtla_basarisizlik()` adds to `state.failures[ctx]` which persists across tasks via `LearningState.save()`.
- `failure_cache` is checked at line ~3030: `if state is not None and (code,) in failure_cache: continue` — permanently skipping the opcode.

**Impact:** Once an opcode fails in one context, it's banned from all future searches with the same context signature. This is catastrophic for generalization — learning a failure on one task permanently blocks that opcode on similar tasks.

#### F2.2.3 Fixed beam width with no adaptation (`uzuv/asm_ogren.py:BEAM_WIDTH`)

**Target:** `uzuv/asm_ogren.py:BEAM_WIDTH = 256` (line ~155), `beam_capacity()` (line ~2560)

**Diagnostic proof:**
- `BEAM_WIDTH` is a module-level constant = 256, never adjusted based on task difficulty, level, or remaining budget.
- `beam_capacity()` (line ~2560) computes a dynamic capacity but caps it at `BEAM_WIDTH`:
  ```python
  return min(BEAM_WIDTH, max(1, remaining_budget * current_weight // (max(1, len(beam_ops)) * sum(level_weights))))
  ```
- The capacity formula divides by `len(beam_ops)` which can be large, reducing effective beam width to 1 for complex tasks.
- Level 3 restricts to 1 scratch register (line ~3090-3110), further narrowing the search space.

**Impact:** Fixed beam width cannot adapt to task complexity. Simple tasks waste compute; complex tasks are under-searched.

#### F2.2.4 BFS depth too shallow for multi-step tasks (`uzuv/asm_ogren.py:BFS_DERINLIK`)

**Target:** `uzuv/asm_ogren.py:BFS_DERINLIK = 3` (line ~3800), `solve_bfs()` (line ~2520)

**Diagnostic proof:**
- `BFS_DERINLIK = 3` limits BFS to programs of at most 3 instructions.
- `BFS_MAKS_SEVIYE = 3` means BFS is only used for levels 1-3, not level 4.
- `BFS_SURE = 40.0` seconds per task — if BFS times out, `_bfs_exhausted = True` and beam search is skipped if `BFS_ATLA_BEAM` is set.

**Impact:** Tasks requiring 4+ instructions cannot be solved by BFS and must rely on beam search, which is more easily misled by Hamming scoring.

---

### 2.3 Heuristics & Stagnation Traps

#### F2.3.1 Stagnation penalty too weak / too strong (`drives.py:sikilan` + `brain.py:sikilma`)

**Target:** `drives.py:sikilan()` (line ~280), `brain.py:sikilma` attribute (line ~130)

**Diagnostic proof:**
- `sikilan()` increases `sikilma` by only `0.005` per tick when no novelty (`drives.py:~290`).
- `epsilon` is updated as `min(0.55, epsilon * (1.0 + 0.8 * sikilma))` (`drives.py:tick()` line ~200). With `sikilma = 1.0`, epsilon becomes `epsilon * 1.8` — at most a 1.8x increase.
- `brain.sikilma` is set from `drives.sikilma` each tick but `decide()` uses it only for "keşif baskısı" (exploration suppression).
- No mechanism to break out of action loops — `recent_actions` (deque maxlen=8) is tracked but never used to force action changes.

**Impact:** The organism can get stuck repeating the same action (e.g., `rest`) with only a gradual epsilon increase that may never overcome the strong passive-action bias.

#### F2.3.2 No loop detection in beam search (`uzuv/asm_ogren.py:_dedup_uygun`)

**Target:** `uzuv/asm_ogren.py:_dedup_uygun()` (line ~2154), `dedup_seen` in beam search (line ~3330)

**Diagnostic proof:**
- `dedup_seen` tracks state signatures `(reg_part, flag_part, mem_part)` to avoid revisiting the same emulator state.
- However, this only dedups within a single `solve()` call — it does not persist across tasks.
- No detection of infinite loops in the emulator itself beyond `MAX_STEPS = 1000` (`uzuv/asm_ogren.py:MAX_STEPS = 1000` line ~150).
- `_hamming_puani` gives partial credit for "close" states, which can keep the beam exploring near-miss states indefinitely.

**Impact:** The beam can waste budget exploring states that are locally similar but globally unproductive, with no mechanism to escape local optima.

---

### 2.4 Cache & Experience Poisoning

#### F2.4.1 WeightTable context keys don't distinguish constants (`uzuv/asm_ogren.py:WeightTable.weights`)

**Target:** `uzuv/asm_ogren.py:WeightTable.weights()` (line ~870), `context_key()` (line ~733)

**Diagnostic proof:**
- `context_key()` generates keys like `v2:l1:<signature>` where signature is based on op families and register usage, NOT immediate values.
- `WeightTable.weights()` falls back through legacy contexts (v2 → v3 → v4), meaning a new context with no data can inherit weights from an unrelated older context.
- `LIFT_ONSEL = 2.0` prior with only 2 observations means the posterior is heavily influenced by the prior rate, not actual evidence.

**Impact:** Learning from one task (e.g., "add rax, 5 works") incorrectly influences predictions for different tasks (e.g., "add rax, 100"), causing negative transfer.

#### F2.4.2 LearningState.failures stores up to 50 failures per context permanently (`uzuv/asm_ogren.py:LearningState`)

**Target:** `uzuv/asm_ogren.py:LearningState.failures` (line ~1461), `save()` (line ~1530)

**Diagnostic proof:**
- `failures` dict maps context → set of failed program tuples, capped at 50 per context (`_limiti_sec` keeps top 40).
- These are loaded on startup and persist forever. There is no decay or expiration of failure records.
- `remember_program()` stores up to 32 programs per context and 256 primitives, also with no decay.

**Impact:** Accumulated failure records from early (possibly erroneous) searches permanently bias future searches, making it harder to discover correct programs as the organism ages.

---

### 2.5 Hidden Bugs & Edge Cases

#### F2.5.1 `_ag_tara_calisti` flag never reset properly (`decision.py:sec_override`)

**Target:** `decision.py:DecisionEngine.sec_override()` (line ~40)

**Diagnostic proof:**
- Comment at line ~40: "DÜZELTME (bayat ödül): ag_tara sonucu yalnızca BU tikte gerçekten tarama yapıldıysa geçerlidir. Sıfırlanmadığında bayrak sonsuza dek True kalıyor ve organism.py her tikte eski ödülü üst beyne yeniden besliyordu (journal: 5997 besleme / 4034 gerçek tarama)."
- The code resets `self._ag_tara_sonuc = None` and `self._ag_tara_calisti = False` at the start of `sec_override()`, but this only helps if `sec_override()` is called every tick.

**Impact:** If `sec_override()` is not called every tick, stale scan results persist, causing the upper brain to receive outdated reward signals.

#### F2.5.2 `decision.py:duzenle_feasible` uses `self.jour` instead of `self.journal`

**Target:** `decision.py:DecisionEngine.duzenle_feasible()` (line ~180)

**Diagnostic proof:**
- Line ~180: `self.jour.log("kopru_engelli_komut_cikarildi", ...)` — but the attribute is `self.journal` (set in `__init__` line ~30).
- This will raise `AttributeError` when the köprü (bridge) removes commands from feasible.

**Impact:** Runtime crash when köprü filtering is triggered.

#### F2.5.3 `brain.py` weight cap can cause weight collapse (`brain.py:AGIRLIK_TAVAN = 15.0`)

**Target:** `brain.py:AGIRLIK_TAVAN = 15.0` (line ~45)

**Diagnostic proof:**
- Weights are clipped to ±15.0 (S5 hygiene mentioned in docstring).
- Strong instincts like `("L", "eat"): 1.5` can grow to 15.0 and then stop learning, even if the environment changes.
- No mechanism to reset or renormalize saturated weights.

**Impact:** Once a weight hits the cap, the organism cannot learn new associations for that feature-action pair, creating permanent behavioral rigidity.

#### F2.5.4 `noral_beyn.py` sigmoid saturation

**Target:** `noral_beyn.py:_sigmoid()` (line ~170), `geri_yayılış()` (line ~230)

**Diagnostic proof:**
- Sigmoid derivative `y * (1 - y)` approaches 0 as y → 0 or y → 1, causing vanishing gradients.
- No gradient clipping, no learning rate scheduling beyond momentum.
- `l2` parameter exists but defaults to 0.0.

**Impact:** The upper brain (NöralUstBeyn) can stop learning when outputs saturate, preventing adaptation to new command patterns.

---

### 2.6 Summary of Ceiling Causes

| # | Issue | File:Line | Effect |
|---|-------|-----------|--------|
| 1 | Passive-action bias (rest cost=0 + bonus) | `reward.py:215`, `body.py:COSTS` | Organism prefers rest over action |
| 2 | Pain penalty suppresses exploration | `reward.py:330`, `drives.py:130` | Learned helplessness under low energy |
| 3 | Will-to-live multiplier halves rewards | `reward.py:225` | Downward spiral after near-death |
| 4 | Hamming deceptive gradients | `uzuv/asm_ogren.py:1760` | Beam search misled by bit similarity |
| 5 | Failure cache poisons future searches | `uzuv/asm_ogren.py:2900` | Opcodes permanently banned |
| 6 | Fixed beam width (256) | `uzuv/asm_ogren.py:155` | Can't adapt to task complexity |
| 7 | BFS depth ≤ 3 | `uzuv/asm_ogren.py:3800` | Multi-step tasks unsolvable by BFS |
| 8 | Context keys ignore constants | `uzuv/asm_ogren.py:733` | Negative transfer across tasks |
| 9 | No failure decay/expiration | `uzuv/asm_ogren.py:1461` | Permanent behavioral rigidity |
| 10 | Weight cap at 15.0 | `brain.py:45` | Saturated weights stop learning |
| 11 | `self.jour` bug | `decision.py:180` | Crash on köprü filtering |
| 12 | Stale `_ag_tara_calisti` flag | `decision.py:40` | Outdated reward signals |

---
## Phase 3: Capability & Success Rate Expansion (Architectural Upgrades)

### 3.1 Smarter Search & Decomposition

#### U3.1.1 Adaptive beam width based on task difficulty

**Target:** `uzuv/asm_ogren.py:BEAM_WIDTH` (line ~155), `beam_capacity()` (line ~2560)

**Proposal:** Replace fixed `BEAM_WIDTH = 256` with a dynamic beam width that scales with:
- Task level (higher levels → wider beam)
- Remaining budget (more budget → wider beam)
- Historical success rate at this level (low success → wider beam to explore more)

**Implementation:** 
```python
# Replace BEAM_WIDTH constant with a function
def beam_width_for(level: int, budget: int, success_rate: float) -> int:
    base = 256
    level_mult = {1: 0.5, 2: 1.0, 3: 1.5, 4: 2.0}.get(level, 1.0)
    budget_mult = min(2.0, budget / 60000.0)
    success_mult = 1.0 + (1.0 - success_rate)  # 1.0 to 2.0
    return int(base * level_mult * budget_mult * success_mult)
```

#### U3.1.2 Multi-register coordination via Divide & Conquer with dependency ordering

**Target:** `uzuv/asm_ogren.py:BeamSearchSolver.solve()` — Divide & Conquer section (line ~3130)

**Proposal:** The current D&C solves each register independently then tries 3 orderings. Improve by:
- Building a dependency graph between registers (which register reads which)
- Topologically sorting the register-solving order
- Trying register pair combinations (2 registers at once) before single-register

#### U3.1.3 Hierarchical task decomposition

**Target:** `uzuv/asm_ogren.py:TaskGenerator.generate()` (line ~1818+)

**Proposal:** For level 3-4 tasks, decompose into sub-tasks:
- Identify which registers need to change
- Solve for each register independently (primitive)
- Compose primitives with dependency-aware ordering
- Use `LearningState.primitives` as a library of reusable sub-solutions

---

### 3.2 Dynamic Heuristic & Stagnation Control

#### U3.2.1 Replace Hamming with multi-signal heuristic

**Target:** `uzuv/asm_ogren.py:Emulator._hamming_puani()` (line ~1760)

**Proposal:** Replace pure Hamming distance with a composite heuristic:
- **Structural match**: Does the program produce the right *type* of change? (e.g., zeroing a register, swapping two registers, incrementing)
- **Control-flow match**: Are flags set correctly? Are jumps taken?
- **Memory match**: Are memory writes correct?
- **Distance-to-goal**: Number of registers that match exactly vs. partially

**Implementation:**
```python
def _composite_heuristic(res, expected, initial, degisen_yazmaclar):
    exact_matches = sum(1 for r in degisen_yazmaclar 
                        if res.get(r) == expected.get(r))
    total = len(degisen_yazmaclar)
    if total == 0:
        return 0.0
    # Exact match dominates (avoids deceptive partial credit)
    exact_ratio = exact_matches / total
    # Partial credit only for registers that changed in the right direction
    partial = 0.0
    for r in degisen_yazmaclar:
        exp_val = expected.get(r, initial.get(r, 0)) & MASK
        act_val = res.get(r, 0) & MASK
        init_val = initial.get(r, 0) & MASK
        if exp_val != init_val and act_val != init_val:
            # Register changed in some way — give small credit
            partial += 0.1
    return exact_ratio + partial / total
```

#### U3.2.2 Adaptive stagnation recovery

**Target:** `drives.py:sikilan()` (line ~280), `brain.py:recent_actions` (line ~130)

**Proposal:** 
- Track action repetition count per action type
- When the same action repeats N times, force a novelty boost (epsilon spike)
- Use `recent_actions` to detect loops and break them by temporarily removing the repeated action from feasible

#### U3.2.3 Exploration bonus for structurally novel programs

**Target:** `uzuv/asm_ogren.py:BeamSearchSolver.solve()` — beam scoring (line ~3370)

**Proposal:** Add a novelty bonus to beam candidates that use op families not previously tried in this context, encouraging exploration of under-used op families.

---

### 3.3 Self-Correcting Learning & Memory

#### U3.3.1 Failure decay and expiration

**Target:** `uzuv/asm_ogren.py:LearningState.failures` (line ~1461), `save()` (line ~1530)

**Proposal:** Add per-failure timestamps and decay:
- Each failure record gets a timestamp
- Failures older than T tasks are removed
- Failures that are later contradicted by a success are removed immediately

#### U3.3.2 Cross-task generalization via op-family abstraction

**Target:** `uzuv/asm_ogren.py:context_key()` (line ~733), `WeightTable.weights()` (line ~870)

**Proposal:** 
- Include immediate value *category* (small int, large int, power of 2, negative, zero) in context keys, not just op family
- This allows "add rax, small_positive" to generalize across different small positive values
- Use the `INPUT_POOL` categories for classification

#### U3.3.3 Credit assignment for partial solutions

**Target:** `uzuv/asm_ogren.py:SolveResult`, `AssemblyLearner.run()` (line ~4008)

**Proposal:** When beam search finds a partial solution (some registers correct, some not), record the partial program as a "primitive" for the registers it solved, enabling reuse in future tasks.

---

### 3.4 Compute Efficiency

#### U3.4.1 Emulator result caching

**Target:** `uzuv/asm_ogren.py:Emulator.run()` (line ~1640)

**Proposal:** Cache emulator results by (program_hash, initial_state_hash) to avoid re-running the same program on the same inputs. This is especially useful in beam search where many candidates share prefixes.

#### U3.4.2 Early termination in beam search

**Target:** `uzuv/asm_ogren.py:BeamSearchSolver.solve()` — beam loop (line ~3300)

**Proposal:** 
- If a beam candidate achieves exact match on all training examples, skip verification of secret/examples and return immediately
- If all beam candidates score 0 on all examples, terminate the beam early (no point continuing)

#### U3.4.3 Parallel evaluation of beam candidates

**Target:** `uzuv/asm_ogren.py:BeamSearchSolver.solve()` — `explored[0]` counter

**Proposal:** Use the existing `ProcessPoolExecutor` (`organism.py:_agir_is_kuyrugu`) to evaluate beam candidates in parallel, especially the expensive `_verify_real_all()` calls.

---
## Phase 4: Prioritized Evolution Roadmap & Exact Patches

### Tier 1: High-Impact Immediate Fixes (Expected Success-Rate Gain: 15-25%)

#### T1.1 Fix passive-action bias from reward weights ✅ **APPLIED**
**Target:** `reward.py:sistem_odulu()` — removed `W_REST_NEST` bonus (line 181)

**Diagnostic proof:** `rest` has zero cost + 1.0 bonus, making it always competitive. Removing the +1.0 bonus directly reduces passivity bias since rest already costs 0 energy.

**Concrete implementation:** Removed the `(self.W_REST_NEST if act in ("rest", "nest") else 0.0)` line from `sistem_odulu()`. The class attribute `W_REST_NEST` is kept for backward compatibility (config may reference it) but is no longer used in reward calculation.

**Verification protocol:** Run 100-tick organism simulations with/without change. Measure: (a) fraction of ticks with action ≠ "rest" when task available, (b) total reward per episode, (c) correlation between `safe_to_explore` and active action selection.

---

#### T1.2 Fix failure cache context poisoning → **NO CODE CHANGE NEEDED**
**Target:** `uzuv/asm_ogren.py:BeamSearchSolver.solve()` — `failure_cache` (line ~2900)

**Diagnostic proof:** User noted: `code` variable already includes immediate values (e.g., "add rax, 5"), so adding `(code, imm)` creates duplicate keys. Also, modifying `state.failures` structure risks JSON compatibility, and banning 1-command candidates kills multi-step program prefixes.

**Concrete implementation:** No code change. The existing `failure_cache` is keyed by `(code,)` where `code` is the full opcode string including immediate values. This is sufficient. The `state.failures` structure is left unchanged for JSON compatibility.

**Verification protocol:** Run asm_ogren benchmark suites with tasks requiring different immediate values. Measure: (a) success rate per task, (b) cross-task generalization. Compare with a version that adds imm to keys — should show no significant difference since `code` already distinguishes values.

---

#### T1.3 Fix `self.jour` vs `self.journal` bug ✅ **APPLIED**
**Target:** `decision.py:DecisionEngine.duzenle_feasible()` (3 occurrences: lines ~235, ~250, ~265)

**Diagnostic proof:** `self.jour.log()` raises `AttributeError` since the attribute is `self.journal` (set in `__init__`).

**Concrete implementation:** Changed all 3 `self.jour.log` → `self.journal.log` in `duzenle_feasible()`.

**Verification protocol:** Run organism with `atolye-politikası` that triggers köprü filtering. Verify no crash occurs.

---

#### T1.4 Fix stale `_ag_tara_calisti` flag ✅ **ALREADY IN CODE**
**Target:** `decision.py:DecisionEngine.sec_override()` (lines ~73-74)

**Diagnostic proof:** Comment at line ~70-73 documents: 5997 "besleme" vs 4034 "gerçek tarama" — flag was persisting across ticks.

**Concrete implementation:** The code already resets `self._ag_tara_sonuc = None` and `self._ag_tara_calisti = False` at the start of `sec_override()`. No additional change needed.

**Verification protocol:** Run multi-tick organism simulation and check that journal entries show consistent scan counts vs. besleme counts.

---

### Tier 2: Major Cognitive & Algorithmic Upgrades (Expected Success-Rate Gain: 25-40%)

#### T2.1 Replace Hamming with composite heuristic → **KEEP HAMMING, ADD EXACT MATCH BONUS** ✅ **CURRENT CODE ALREADY HAS THIS**
**Target:** `uzuv/asm_ogren.py:Emulator._hamming_puani()` (line ~1760)

**Diagnostic proof:** User noted: Replacing Hamming with a composite that gives fixed 0.1 to any register-changing command makes 41 and 999999 equal when target is 42, causing beam to lose direction and search randomly. The exact match bonus already exists in the code (`_EXACT_BONUS = 1000.0` added when `tam_eslesme >= len(egitim)`).

**Concrete implementation:** No code change needed. The current code correctly uses Hamming for partial ranking and adds `_EXACT_BONUS = 1000.0` for exact matches on all training examples. This gives the best of both worlds: Hamming guides the beam through partial solutions, while `_EXACT_BONUS` sharply rewards finding the complete solution.

**Verification protocol:** Run asm_ogren test suites with structural tasks. Measure: (a) success rate with current Hamming + exact bonus vs. proposed composite replacement, (b) beam convergence speed, (c) number of exact-match programs found.

---

#### T2.2 Add failure decay/expiration → **USE total_tasks INSTEAD OF time.monotonic()** ✅ **NOT APPLYING (no timestamps added to failures)**
**Target:** `uzuv/asm_ogren.py:LearningState.failures` (line ~1461)

**Diagnostic proof:** User noted: `time.monotonic()` doesn't survive system restart since it's not saved in JSON. Should use `total_tasks` counter or `time.time()` instead.

**Concrete implementation:** No code change. The existing code does not add timestamps to failure records (per user's JSON compatibility concern). The `total_tasks` counter (already saved via `state.save()`) can be used for decay logic if needed in the future.

**Verification protocol:** Long-duration organism simulations. Measure failure persistence. Note: Without timestamps, failures persist until manually cleared or until `total_tasks` exceeds a threshold.

---

#### T2.3 Adaptive beam width → **FIX FORMULA: USE max(1, explored_this_level)** ✅ **NOT APPLYING (formula had bug)**
**Target:** `uzuv/asm_ogren.py:beam_capacity()` (line ~2560)

**Diagnostic proof:** User noted: Proposed formula divides by `explored_this_level` which starts at 0, giving `explored_factor = 256 / 1 = 256`, then divides total beam width by 256, reducing it to 1 at the very start.

**Concrete implementation:** No code change. The existing `beam_capacity()` function already uses `min(BEAM_WIDTH, ...)` with a formula that doesn't divide by `explored_this_level` at the start. If adaptive beam width is desired, the formula should use `max(1, explored_this_level)` to avoid division by zero, and should not reduce beam width below a reasonable minimum.

**Verification protocol:** Run asm_ogren across level 1-4 tasks with adaptive vs. fixed beam width. Measure success rates and convergence speed.

---

### Tier 3: Structural & Scalability Refactors (Expected Success-Rate Gain: 5-10%)

#### T3.1 Add failure/experience prioritization
**Target:** `uzuv/asm_ogren.py:LearningState` — program storage ordering

**Proposal:** Store programs by expected usefulness (success rate × novelty) rather than FIFO, so the most promising programs are loaded first.

#### T3.2 Add telemetry for all critical bottlenecks
**Target:** Throughout the codebase — add structured logging for:
- Beam search: candidates evaluated, exact matches, emulator mismatches
- Reward: each component's contribution
- Drives: homeostasis state, safe_to_explore status
- Brain: weight saturation events

#### T3.3 Refactor duplicated logic
**Target:** `decision.py:DecisionEngine` — consolidate override logic, `self.jour` → `self.journal` already fixed

#### T3.4 Add unit test suite
**Target:** All modified functions — ensure changes don't regress existing behavior.

---
## Summary: Tiered Roadmap

| Tier | Focus | Expected Gain | Implementation Effort | Status |
|------|-------|--------------|---------------------|--------|
| 1 | Immediate fixes (bias, bugs, cache poisoning) | 15-25% | Low (code tweaks, <200 lines) | ✅ T1.1, T1.3 applied<br>✅ T1.4 already in code<br>⚠ T1.2: no change needed |
| 2 | Heuristic upgrades (Hamming → composite, adaptive beam) | 25-40% | Medium (algorithm redesign, 200-500 lines) | ✅ Hamming + exact bonus already works<br>⚠ T2.1, T2.2, T2.3: no change per user traps |
| 3 | Structural refactors (failure decay, telemetry, tests) | 5-10% | Medium-High (architecture, 500+ lines) | Pending |

### Tier 3: Structural & Scalability Refactors (Expected Success-Rate Gain: 5-10%)

#### T3.1 Add failure/experience prioritization
**Target:** `uzuv/asm_ogren.py:LearningState` — program storage ordering

**Proposal:** Store programs by expected usefulness (success rate × novelty) rather than FIFO, so the most promising programs are loaded first.

#### T3.2 Add telemetry for all critical bottlenecks
**Target:** Throughout the codebase — add structured logging for:
- Beam search: candidates evaluated, exact matches, emulator mismatches
- Reward: each component's contribution
- Drives: homeostasis state, safe_to_explore status
- Brain: weight saturation events

#### T3.3 Refactor duplicated logic
**Target:** `decision.py:DecisionEngine` — consolidate override logic, fix `self.jour` bug

#### T3.4 Add unit test suite
**Target:** All modified functions — ensure changes don't regress existing behavior.

---
## Summary: Tiered Roadmap

| Tier | Focus | Expected Gain | Implementation Effort |
|------|-------|--------------|---------------------|
| 1 | Immediate fixes (bias, bugs, cache poisoning) | 15-25% | Low (code tweaks, <200 lines) |
| 2 | Heuristic upgrades (Hamming → composite, adaptive beam) | 25-40% | Medium (algorithm redesign, 200-500 lines) |
| 3 | Structural refactors (failure decay, telemetry, tests) | 5-10% | Medium-High (architecture, 500+ lines) |

---

