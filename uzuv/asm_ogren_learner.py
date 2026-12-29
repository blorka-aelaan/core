"""asm_ogren — öğrenme döngüsü (AssemblyLearner) ve karşılaştırma."""

from __future__ import annotations

import copy
import json
import logging
import math
import os
import random
import re
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

try:
    from .asm_ogren_beam_search import BeamSearchSolver, SymbolicFlowPruner
except ImportError:
    from asm_ogren_beam_search import BeamSearchSolver, SymbolicFlowPruner

try:
    from .asm_ogren_core import (
        SolveResult, Task, _family_of, _gorev_ozellik_vektoru,
        _iliski_turu, _normalize_memory_mapping, _prefix_to_nn_category,
        _verified_family_evidence, context_key,
    )
except ImportError:
    from asm_ogren_core import (
        SolveResult, Task, _family_of, _gorev_ozellik_vektoru,
        _iliski_turu, _normalize_memory_mapping, _prefix_to_nn_category,
        _verified_family_evidence, context_key,
    )

try:
    from .asm_ogren_curriculum import CURRICULUM, CURRICULUM_MAX_LEVEL, CurriculumLevel
except ImportError:
    from asm_ogren_curriculum import CURRICULUM, CURRICULUM_MAX_LEVEL, CurriculumLevel

try:
    from .asm_ogren_emulator import Emulator, OPS, REGISTERS, MASK
except ImportError:
    from asm_ogren_emulator import Emulator, OPS, REGISTERS, MASK

try:
    from .asm_ogren_learning_state import LearningState
except ImportError:
    from asm_ogren_learning_state import LearningState

try:
    from .asm_ogren_nn import ASMOgretimModel, NNWeightBlender
except ImportError:
    from asm_ogren_nn import ASMOgretimModel, NNWeightBlender

try:
    from .asm_ogren_task_generator import TaskGenerator
except ImportError:
    from asm_ogren_task_generator import TaskGenerator

try:
    from .asm_ogren_constants import SENSOR_KESIF_ON_ASAMA
except ImportError:
    from asm_ogren_constants import SENSOR_KESIF_ON_ASAMA

logger = logging.getLogger("asm_ogren")

ZOR_ESIK = 3
TEKRAR_PENCERE = 200
TEKRAR_SINIRI = 3
NN_ISINMA = 500
ZOR_ORANI = 0.5
KONTROL_PENCERE = 30
KONTROL_MIN_ZOR = 8
TERFI_ORANI = 0.50
DUSUS_ORANI = 0.20
MIN_KALIS = 15
SOGUMA = 100
SEVIYE_BUTCELERI = {1: 15000, 2: 45000, 3: 120000, 4: 300000}


def _bilgilendirici(kayit):
    uzunluk = kayit.get("uzunluk")
    if isinstance(uzunluk, bool) or not isinstance(uzunluk, int) or uzunluk < ZOR_ESIK:
        return False
    cozuldu = kayit.get("cozuldu")
    if not isinstance(cozuldu, bool):
        return False
    if not cozuldu:
        return True
    cozum = kayit.get("cozum_uzunluk")
    return isinstance(cozum, int) and not isinstance(cozum, bool) and cozum >= ZOR_ESIK


def _gecmis_kaydi_gecerli(kayit):
    if not isinstance(kayit, dict) or not isinstance(kayit.get("cozuldu"), bool):
        return False
    for alan, minimum in (("seviye", 1), ("uzunluk", 1), ("deneme", 0)):
        deger = kayit.get(alan)
        if isinstance(deger, bool) or not isinstance(deger, int) or deger < minimum:
            return False
    return True


def _metrik_kayit(kayit: dict) -> dict:
    """Tek bir geçmiş kaydını standart metrik sözlüğüne çevirir.

    Döner: {solved, kaynak, attempts, uzunluk, bilgilendirici, seviye}
    """
    return {
        "solved": bool(kayit.get("cozuldu", False)),
        "kaynak": kayit.get("kaynak", "beam"),
        "attempts": int(kayit.get("deneme", 0)),
        "uzunluk": int(kayit.get("uzunluk", 0)),
        "bilgilendirici": _bilgilendirici(kayit),
        "seviye": int(kayit.get("seviye", 0)),
    }


def _metrik_ozet(kayitlar: list[dict]) -> dict:
    """Bir dizi geçmiş kaydından özet metrikler üretir.

    Döner: {toplam, cozulen, basari_orani, bilgilendirici, bilgilendirici_cozulen,
            bilgilendirici_orani, kaynak_dagilimi, ort_deneme, medyan_deneme}
    """
    metrikler = [_metrik_kayit(k) for k in kayitlar]
    toplam = len(metrikler)
    cozulen = sum(1 for m in metrikler if m["solved"])
    basari_orani = cozulen / toplam if toplam else 0.0

    bilg = [m for m in metrikler if m["bilgilendirici"]]
    bilg_cozulen = sum(1 for m in bilg if m["solved"])
    bilg_orani = bilg_cozulen / len(bilg) if bilg else 0.0

    denemeler = sorted(m["attempts"] for m in metrikler if m["solved"])
    ort_deneme = sum(denemeler) / len(denemeler) if denemeler else 0.0
    medyan_deneme = denemeler[len(denemeler) // 2] if denemeler else 0

    kaynak_dagilimi: dict[str, int] = {}
    for m in metrikler:
        k = m["kaynak"]
        kaynak_dagilimi[k] = kaynak_dagilimi.get(k, 0) + 1

    return {
        "toplam": toplam,
        "cozulen": cozulen,
        "basari_orani": basari_orani,
        "bilgilendirici": len(bilg),
        "bilgilendirici_cozulen": bilg_cozulen,
        "bilgilendirici_orani": bilg_orani,
        "kaynak_dagilimi": kaynak_dagilimi,
        "ort_deneme": ort_deneme,
        "medyan_deneme": medyan_deneme,
    }


def seviye_karari(history, level, max_level):
    kalis = 0
    for g in reversed(history):
        if not isinstance(g, dict) or g.get("seviye") != level:
            break
        kalis += 1
    kalan = history[len(history) - kalis:] if kalis else []
    pencere = [g for g in kalan if _bilgilendirici(g)][-KONTROL_PENCERE:]
    if len(pencere) < KONTROL_MIN_ZOR:
        return 0
    oran = sum(1 for g in pencere if g.get("cozuldu") is True) / len(pencere)
    soguyor = False
    for i in range(len(history) - 1, 0, -1):
        ok, sk = history[i - 1], history[i]
        if not isinstance(ok, dict) or not isinstance(sk, dict):
            soguyor = True
            break
        o, s = ok.get("seviye"), sk.get("seviye")
        if isinstance(o, bool) or not isinstance(o, int) or isinstance(s, bool) or not isinstance(s, int):
            soguyor = True
            break
        if o != s:
            soguyor = s < o and (len(history) - i) < SOGUMA
            break
    if oran >= TERFI_ORANI and level < max_level and kalis >= MIN_KALIS and not soguyor:
        return 1
    if oran < DUSUS_ORANI and level > 1:
        return -1
    return 0


class AssemblyLearner:
    def __init__(self, asm, state, curriculum, ops, emulator, rng, adapter=None):
        self.asm = asm
        self.state = state
        self.curriculum = curriculum
        self.ops = ops
        self.emulator = emulator
        self.rng = rng
        self.adapter = adapter
        self.generator = TaskGenerator(emulator, ops, curriculum, adapter=adapter)
        self.verify_cache = {}
        self.tekrar_yolu = state.path.with_suffix(".tekrar.json")
        self._tekrar = {"son": [], "atlanan": 0, "nn_ogretim": 0}
        try:
            self._tekrar.update(json.loads(self.tekrar_yolu.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        self.state.max_length = max(2, self.state.max_length)
        self.bfs_cozum_kayitlari = []
        self.ogretim_model_yolu = state.path.with_suffix(".model.json")
        try:
            loaded = ASMOgretimModel.load(self.ogretim_model_yolu)
        except (OSError, ValueError, TypeError):
            logger.warning("ASM öğretim modeli yüklenemedi: %s", self.ogretim_model_yolu, exc_info=True)
            loaded = ASMOgretimModel()
        self.ogretim_modeli = loaded if loaded.samples else None
        if self.ogretim_modeli is not None:
            self.ogretim_modeli.yol = self.ogretim_model_yolu
        self._ogretim_son_gorev_sayisi = 0
        self._ogretim_islenen_kayit = 0
        self.solver = BeamSearchSolver(
            emulator, ops, curriculum, ogretim_modeli=self.ogretim_modeli, adapter=adapter)
        self._durum_kilidi = threading.Lock()
        self._durum_cache = self._durum_raporu_uret()
        self.sensor_motoru = None
        if SENSOR_KESIF_ON_ASAMA:
            try:
                from .sensor_kesif import SensorKesifMotoru
            except ImportError:
                from sensor_kesif import SensorKesifMotoru
            try:
                self.sensor_motoru = SensorKesifMotoru()
            except Exception:
                logger.warning("SensorKesifMotoru baslatilamadi", exc_info=True)
                self.sensor_motoru = None
        self._sensor_adim_no = 1
        self._sensor_tamamlanan_adimlar = set()
        self._sensor_budget_bonusu = 0
        self._sensor_journal = None
        try:
            from ..journal import Journal as _J
        except ImportError:
            try:
                from journal import Journal as _J
            except ImportError:
                _J = None
        if _J is not None:
            try:
                self._sensor_journal = _J(Path(__file__).resolve().parent.parent.parent / "journal.jsonl")
            except Exception:
                self._sensor_journal = None

    def solve_examples(self, training, validation, level=1, max_length=None,
                       budget=10000, timeout_seconds=10.0):
        if isinstance(level, bool) or not isinstance(level, int) or level not in self.curriculum:
            raise ValueError(f"unknown curriculum level: {level}")
        cfg = self.curriculum[level]
        if not training or not validation:
            raise ValueError("training and validation examples must both be non-empty")
        if len(training) + len(validation) > 128:
            raise ValueError("at most 128 examples may be supplied")
        if max_length is not None and (isinstance(max_length, bool)
                                       or not isinstance(max_length, int)
                                       or not 1 <= max_length <= cfg.max_instructions):
            raise ValueError(f"max_length must be between 1 and {cfg.max_instructions}")
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 1:
            raise ValueError("budget must be positive")
        timeout_seconds = float(timeout_seconds)
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")

        writable = set(cfg.registers) - {"rsp"}

        def normalize(rows, group):
            out = []
            allowed = {"input", "output", "bellek_girdi", "bellek"}
            for i, row in enumerate(rows):
                if not isinstance(row, dict):
                    raise ValueError(f"{group}[{i}] must be a mapping")
                if not {"input", "output"}.issubset(set(row)) or not set(row).issubset(allowed):
                    raise ValueError(f"{group}[{i}] must contain input and output")
                inp, outp = row["input"], row["output"]
                if not isinstance(inp, dict) or not isinstance(outp, dict):
                    raise ValueError(f"{group}[{i}] input/output must be mappings")
                if not outp and "bellek" not in row:
                    raise ValueError(f"{group}[{i}].output must not be empty")
                init = {r: 0 for r in cfg.registers}
                no = {}
                for vals, tgt, lbl, al in ((inp, init, "input", set(cfg.registers) - {"rsp"}),
                                           (outp, no, "output", writable)):
                    seen = set()
                    for rr, v in vals.items():
                        r = rr.lower() if isinstance(rr, str) else ""
                        if r not in al:
                            raise ValueError(f"{group}[{i}].{lbl}: unsupported register {rr!r}")
                        if r in seen:
                            raise ValueError(f"{group}[{i}].{lbl} repeats register {r}")
                        seen.add(r)
                        if isinstance(v, bool) or not isinstance(v, int):
                            raise ValueError(f"{group}[{i}].{lbl}.{r} must be an integer")
                        tgt[r] = v & MASK
                exp = {r: init[r] for r in writable}
                exp.update(no)
                kayit = {**init, "cikti": exp}
                if "bellek_girdi" in row:
                    kayit["bellek_girdi"] = _normalize_memory_mapping(row["bellek_girdi"], f"{group}[{i}].bellek_girdi")
                if "bellek" in row:
                    exp["bellek"] = _normalize_memory_mapping(row["bellek"], f"{group}[{i}].bellek")
                out.append(kayit)
            return out

        nt = normalize(training, "training")
        nv = normalize(validation, "validation")
        ti = {tuple(e.get(r, 0) for r in cfg.registers if r != "rsp") for e in nt}
        vi = {tuple(e.get(r, 0) for r in cfg.registers if r != "rsp") for e in nv}
        if ti & vi:
            raise ValueError("validation inputs must be separate from training inputs")

        task = Task(level=level, length=max_length or cfg.max_instructions,
                    program=[], code="user_examples",
                    training=nt, secret=nv)
        sonuc = self.solver.solve(
            self.asm, task, self.state.weights, random.Random(7), level,
            state=self.state, record_to_brain=True, budget=budget,
            max_length=max_length, deadline=time.monotonic() + timeout_seconds,
        )
        if sonuc.solved:
            cf, cco = context_key(nt, level)
            ev = _verified_family_evidence(sonuc)
            self.state.weights.record_attempts(cf, ev)
            self.state.weights.record_attempts(cco, ev)
            self.state.save()
        self._durum_raporu_guncelle()
        return sonuc

    def run(self, minutes, solution_path=None, nn_ana=None, nn_asm=None, stim_features=None):
        deadline = time.monotonic() + max(0.0, float(minutes)) * 60
        solution_path = solution_path or (self.asm.uzuv_dir / "asm_cozumler.jsonl")
        if self.asm is not None:
            for pat, _msg in self.asm.hata_dersleri.items():
                self.state.failures.setdefault("", set()).add((pat,))
        while time.monotonic() < deadline:
            level = self.state.max_level
            cfg = self.curriculum[level]
            self._sensor_kesif_adim_calistir()
            zt = min(ZOR_ESIK, cfg.max_instructions)
            self.state.max_length = max(zt, min(self.state.max_length, cfg.max_instructions))
            tav = max(1, min(self.state.max_length, cfg.max_instructions))
            if tav >= ZOR_ESIK and self.rng.random() < ZOR_ORANI:
                length = self.rng.randint(ZOR_ESIK, tav)
            else:
                length = self.rng.randint(1, tav)
            task = self.generator.generate(self.asm, self.rng, level, length,
                                           max_attempts=20, deadline=deadline)
            if task is None:
                if time.monotonic() >= deadline:
                    break
                continue
            # Döngü kırıcı: aynı görev son TEKRAR_PENCERE görevde çok geçtiyse atla.
            imza = task.code
            if self._tekrar["son"].count(imza) >= TEKRAR_SINIRI:
                self._tekrar["atlanan"] += 1
                if self._tekrar["atlanan"] % 500 == 1:
                    logger.warning("tekrar eden görev atlandı (flow_id=%s): %r",
                                   getattr(task, "flow_id", None), imza)
                    self._tekrar_kaydet()
                time.sleep(0.01)
                continue
            self._tekrar["son"] = (self._tekrar["son"] + [imza])[-TEKRAR_PENCERE:]
            self._tekrar_kaydet()
            ozellik = _gorev_ozellik_vektoru(task.training, level, 0)
            cf, cco = context_key(task.training, level)
            bw = NNWeightBlender(
                self.state.weights, nn_asm,
                ozellik,
                alpha=(0.8 * min(1.0, self._tekrar["nn_ogretim"] / NN_ISINMA)
                       if nn_asm is not None else 0.0),
            )
            sw = bw
            if hasattr(sw, "set_context_keys"):
                sw.set_context_keys(cf, cco)
            result = None
            if hasattr(self.solver, "solve_bfs"):
                result = self.solver.solve_bfs(self.asm, task, level, deadline=deadline, record_to_brain=True)
            if result is not None and result.solved and result.kaynak == "bfs":
                self._bfs_cozumunu_kaydet(task, level, length, result)
            if result is None and hasattr(self.solver, "solve_esdeger"):
                result = self.solver.solve_esdeger(self.asm, task, level, deadline=deadline, record_to_brain=True)
            if result is not None and result.solved and result.kaynak == "esdeger":
                self._bfs_cozumunu_kaydet(task, level, length, result)
            if result is None:
                atla = (os.environ.get("ASM_BFS_ATLA_BEAM", "0") != "0"
                        and getattr(self.solver, "_bfs_exhausted", False)
                        and task.program and len(task.program) > ZOR_ESIK)
                if atla:
                    result = SolveResult(False, None, 0, 0, {}, {}, timed_out=False, kaynak="beam_skipped")
                else:
                    result = self.solver.solve(
                        self.asm, task, sw, self.rng, level, self.state,
                        record_to_brain=True, deadline=deadline,
                        max_length=self.state.max_length,
                        budget=SEVIYE_BUTCELERI.get(level, 60000) + self._sensor_budget_bonusu,
                    )
                    if result is not None and not result.solved:
                        result = self._try_cached_program_mutation(self.asm, task, level, deadline=deadline)
            if result is not None and nn_asm is not None and isinstance(sw, NNWeightBlender):
                sw.report_result(result.solved)
            sf = []
            if result is not None and result.solved:
                sf = [f for c in (result.program or []) if (f := _family_of(c)) is not None]
            if result is not None and result.solved:
                ev = _verified_family_evidence(result)
                self.state.weights.record_attempts(cf, ev)
                self.state.weights.record_attempts(cco, ev)
                if nn_asm is not None:
                    # Geri besleme daraltma: yalnızca bilgilendirici (zor,
                    # indirgenemez) görevlerde ve yeni kalıp kombinasyonlarında
                    # öğret. Ağırlık çökmesini (collapse) önler.
                    if _bilgilendirici({"uzunluk": length, "cozuldu": True,
                                       "cozum_uzunluk": len(result.program or [])}):
                        v = list(ozellik)
                        while len(v) < 48:
                            v.append(0.0)
                        hedef = [0.1] * 8
                        yeni_kapi = False
                        for fam in sf:
                            cat = _prefix_to_nn_category(fam)
                            idx = {"control": 0, "mov": 1, "arithmetic": 2, "logic": 3,
                                   "shift": 4, "unary": 5, "memory": 6, "other": 7}.get(cat, 7)
                            hedef[idx] = 1.0
                            # Yeni (stim_features, aile) kombinasyonu mu?
                            anahtar = (tuple(round(x, 2) for x in v), cat)
                            if not hasattr(self, "_nn_asm_taught"):
                                self._nn_asm_taught = set()
                            if anahtar not in self._nn_asm_taught:
                                self._nn_asm_taught.add(anahtar)
                                yeni_kapi = True
                        if yeni_kapi:
                            nn_asm.öğren(v, hedef, diske_yaz=False)
                            self._tekrar["nn_ogretim"] += 1
                            self._tekrar_kaydet()
                            self._nn_asm_teach_count = getattr(self, "_nn_asm_teach_count", 0) + 1
                            if self._nn_asm_teach_count % 50 == 0:
                                nn_asm.kaydet()
            self.state.total_tasks += 1
            s10 = [g for g in self.state.history[-10:] if g.get("seviye") == self.state.max_level]
            b10 = sum(g["cozuldu"] for g in s10) / len(s10) if s10 else 0.0
            if b10 >= 0.5:
                self.state.max_length = min(self.state.max_length + 1, cfg.max_instructions)
            elif b10 < 0.3 and self.state.max_length > min(ZOR_ESIK, cfg.max_instructions):
                self.state.max_length -= 1
            if result is not None:
                self.state.history.append({
                    "seviye": level, "uzunluk": length, "cozuldu": result.solved,
                    "deneme": result.attempts, "emu_yanilgi": result.emulator_mismatch,
                    "cozum_uzunluk": len(result.program) if result.program else None,
                    "kaynak": getattr(result, "kaynak", "beam"),
                })
                if result.solved:
                    with open(solution_path, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps({"t": time.time(), "program": result.program,
                                             "seviye": level, "uzunluk": length,
                                             "deneme": result.attempts, "gorev": imza,
                                             "flow_id": getattr(task, "flow_id", None)}, ensure_ascii=False) + "\n")
            karar = seviye_karari(self.state.history, self.state.max_level, CURRICULUM_MAX_LEVEL)
            if karar > 0:
                self.state.max_level += 1
                logger.info("müfredat: ileri seviye %d", self.state.max_level)
            elif karar < 0:
                self.state.max_level -= 1
                logger.info("müfredat: geri seviye %d", self.state.max_level)
            if self.state.total_tasks % 10 == 0:
                self.state.save()
                self.report()
                if len(self.bfs_cozum_kayitlari) >= 5 and (
                        self.state.total_tasks - self._ogretim_son_gorev_sayisi) >= 20:
                    self._ogretim_modelini_egit()
                    self.solver.ogretim_modeli = self.ogretim_modeli
                    self._ogretim_son_gorev_sayisi = self.state.total_tasks
                self._durum_raporu_guncelle()
        self._durum_raporu_guncelle()
        self.state.save()
        if self.asm is not None:
            self.asm.log("asm_ogren", gorev=self.state.total_tasks, maks_seviye=self.state.max_level)

    def _sensor_kesif_adim_calistir(self):
        if self.sensor_motoru is None:
            return
        try:
            from .sensor_kesif import KEISF_AKISI
        except ImportError:
            from sensor_kesif import KEISF_AKISI
        for adim in KEISF_AKISI.get("adimlar", []):
            an = int(adim["adim_no"])
            if an in self._sensor_tamamlanan_adimlar:
                continue
            if f"adim{an}" in (self.sensor_motoru.kefedilen_sensorler or {}):
                self._sensor_tamamlanan_adimlar.add(an)
                continue
            try:
                from .asm_ogren_constants import TERMAL_SENSOR_YOLU
            except ImportError:
                from asm_ogren_constants import TERMAL_SENSOR_YOLU
            sy = "/sys/class/thermal/" if an == 1 else TERMAL_SENSOR_YOLU
            try:
                sonuc = self.sensor_motoru.kesfet(an, sensor_yolu=sy, dogrula=True)
            except Exception:
                logger.exception("sensor keisf adimi %d basarisiz", an)
                return
            if sonuc.get("basarili"):
                self._sensor_keisf_basarili_uygula(an, sonuc, sy)
                self._sensor_tamamlanan_adimlar.add(an)
            break

    def _sensor_keisf_basarili_uygula(self, adim_no, sonuc, sensor_yolu):
        ak = self.sensor_motoru._asm_kodu_yukle(adim_no) if self.sensor_motoru else None
        ks = ak.splitlines() if ak else []
        baglam = f"sensor_kesif_adim{adim_no}"
        if ks:
            self.state.remember_program([baglam], ks)
        kap = sonuc.get("kapasite_artis") or {}
        bw = int(kap.get("beam_width", 0) or 0)
        bb = int(kap.get("budget", 0) or 0)
        if bw:
            self.state.max_length += bw
        self._sensor_budget_bonusu += bb
        msg = sonuc.get("mesaj") or f"sensor adim {adim_no} kesfedildi"
        od = sonuc.get("odul", 0.0)
        logger.info("sensor_keisf: %s (adim %d, odul %s, bw +%s, budget +%s)",
                    msg, adim_no, od, bw, bb)
        if self._sensor_journal is not None:
            try:
                self._sensor_journal.log("sensor_kesif", adim=adim_no, mesaj=msg, odul=od,
                                         beam_width_bonus=bw, budget_bonus=bb,
                                         max_length=self.state.max_length, sensor_yolu=sensor_yolu)
            except Exception:
                logger.exception("sensor keisf gunlugu yazilamadi")

    def _tekrar_kaydet(self):
        try:
            tmp = self.tekrar_yolu.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(self._tekrar), encoding="utf-8")
            os.replace(tmp, self.tekrar_yolu)
        except OSError:
            logger.warning("tekrar kaydı yazılamadı: %s", self.tekrar_yolu)

    def _bfs_cozumunu_kaydet(self, task, level, length, result):
        if not result.solved or result.kaynak not in ("bfs", "esdeger") or not result.program:
            return
        cf, cco = context_key(task.training, level)
        self.state.remember_program((cf, cco), result.program)
        feats = _gorev_ozellik_vektoru(task.training, level, 0)
        self.bfs_cozum_kayitlari.append((feats, list(result.program), level, length))

    def _ogretim_modelini_egit(self):
        model = self.ogretim_modeli or ASMOgretimModel()
        nr = self.bfs_cozum_kayitlari[self._ogretim_islenen_kayit:]
        for feats, codes, _l, _ln in nr:
            if not codes:
                continue
            fam = _family_of(codes[0])
            if fam is not None:
                model.add(feats, fam)
        self._ogretim_islenen_kayit = len(self.bfs_cozum_kayitlari)
        if len(model.samples) < 5:
            return
        try:
            model.save(self.ogretim_model_yolu)
        except OSError:
            logger.exception("ASM model kaydedilemedi: %s", self.ogretim_model_yolu)
        model.yol = self.ogretim_model_yolu
        self.ogretim_modeli = model
        logger.info("ASM model güncellendi: %d örnek", len(model.samples))

    def _mutate_immediate_values(self, program):
        muts = []
        for idx, line in enumerate(program):
            for m in re.finditer(r'\b\d+\b', line):
                orig = m.group()
                v = int(orig)
                for nv in [v + 1, v - 1, v + 2, v - 2, v ^ 1, v + 5, v - 5, v * 2, v // 2]:
                    if nv != v and -1000 <= nv <= 1000:
                        np_ = list(program)
                        np_[idx] = line[:m.start()] + str(nv) + line[m.end():]
                        muts.append(np_)
        return muts[:10]

    def _try_cached_program_mutation(self, asm, task, level, deadline=None):
        if not task or not task.training:
            return None
        cf, cco = context_key(task.training, level)
        cps = []
        for ctx in [cf, cco]:
            if ctx in self.state.programs:
                cps.extend(self.state.programs[ctx])
        if not cps:
            return None
        regs = self.curriculum[level].registers
        egitim, sakli = task.training, task.secret
        for prog in cps[:10]:
            for mut in self._mutate_immediate_values(prog):
                cs = "\n".join(mut)
                cache = {}
                try:
                    ok1, _ = self._verify_real_all(asm, cs, egitim, regs, cache, deadline, record_evidence=True)
                    ok2, _ = self._verify_real_all(asm, cs, sakli, regs, cache, deadline, record_evidence=True)
                    if ok1 and ok2:
                        self.state.remember_program([cf], list(mut))
                        aileler = {}
                        for cl in mut:
                            p = cl.split(":")[0] if ":" in cl else cl.split()[0]
                            aileler[p] = aileler.get(p, 0) + 1
                        return SolveResult(True, list(mut), len(mut), 0, dict(aileler), dict(aileler), kaynak="mutasyon")
                except Exception:
                    continue
        return None

    def _determine_failure_type(self, sonuc):
        """asm_dogrula sonucundan failure type'ı çıkarır."""
        if not sonuc.get("tamam"):
            asama = sonuc.get("asama", "")
            hata = sonuc.get("hata", "") or ""
            if asama == "derleme":
                return "derleme"
            if asama == "calisma":
                if "SIGSEGV" in hata or "SIGBUS" in hata:
                    return "sinyal"
                if "SIGXCPU" in hata or "zaman aşımı" in hata.lower():
                    return "zaman_asimi"
                if "sandbox_kill" in hata:
                    return "sinyal"
                return "calisma_hatasi"
            return "bilinmiyor"
        return "cikis_hatasi"

    def _verify_real_all(self, asm, code, examples, registers, cache,
                         deadline=None, record_evidence=True):
        for ex in examples:
            initial = {r: ex.get(r, 0) for r in registers}
            if deadline is not None and time.monotonic() >= deadline:
                return False, "zaman_asimi"
            expected = ex["cikti"]
            im = ex.get("bellek_girdi")
            mo = expected.get("bellek")
            ma = mo.keys() if isinstance(mo, dict) else None
            key = (code, tuple(sorted(initial.items())),
                   tuple(sorted(im.items())) if isinstance(im, dict)
                   else tuple(im) if im is not None else None,
                   tuple(sorted(ma)) if ma is not None else None)
            if key in cache:
                if not cache[key]:
                    return False, "bilinmiyor"
                continue
            if record_evidence:
                sonuc = asm.tahmin_dene(code, expected, initial, im)
                ok = sonuc.get("dogru", False)
                failure_type = None if ok else self._determine_failure_type(sonuc.get("sonuc", {}))
            else:
                s = asm._calistir(code, initial, im, ma)
                try:
                    from .asm_dogrula import karsilastir
                except ImportError:
                    from asm_dogrula import karsilastir
                ok = s["tamam"] and not karsilastir(expected, s)
                failure_type = None if ok else self._determine_failure_type(s)
            cache[key] = ok
            if not ok:
                return False, failure_type or "bilinmiyor"
        return True, None

    def _durum_raporu_uret(self):
        s = [k for k in self.state.history[-20:]
             if isinstance(k, dict) and isinstance(k.get("cozuldu"), bool)]
        ozet = _metrik_ozet(s)
        return {
            "toplam_gorev": self.state.total_tasks,
            "maks_seviye": self.state.max_level,
            "azami_uzunluk": self.state.max_length,
            "son_ornek_sayisi": ozet["toplam"],
            "son_cozulen": ozet["cozulen"],
            "son_basari_orani": ozet["basari_orani"],
            "bilgilendirici_ornek_sayisi": ozet["bilgilendirici"],
            "bilgilendirici_cozulen": ozet["bilgilendirici_cozulen"],
            "bilgilendirici_basari_orani": ozet["bilgilendirici_orani"],
            "kaynak_dagilimi": ozet["kaynak_dagilimi"],
            "ort_deneme": ozet["ort_deneme"],
            "medyan_deneme": ozet["medyan_deneme"],
            "primtik": sum(len(v) for v in self.state.primitives.values()
                           if isinstance(v, (list, tuple, set))),
            "basarisiz_kumbara": sum(len(v) for v in self.state.failures.values()
                                     if isinstance(v, (list, tuple, set))),
            "baglam_sayisi": len(self.state.weights.records),
            "ogretim_model_ornek": len(self.ogretim_modeli.samples) if self.ogretim_modeli else 0,
        }

    def _durum_raporu_guncelle(self):
        with self._durum_kilidi:
            self._durum_cache = self._durum_raporu_uret()

    def durum_raporu(self):
        with self._durum_kilidi:
            return dict(self._durum_cache)

    def report(self, n=20):
        s = self.state.history[-n:]
        if not s:
            print("henüz görev yok")
            return
        ozet = _metrik_ozet(s)
        tp = sum(len(v) for v in self.state.primitives.values())
        tb = sum(len(v) for v in self.state.failures.values())
        print(f"[{self.state.total_tasks:4d}] son {len(s)}: çözüm %{ozet['basari_orani']*100:.0f} | "
              f"seviye {self.state.max_level} | ort. deneme {ozet['ort_deneme']:.0f} | "
              f"primtik {tp} | başarısız önbellek {tb}")
        genis = self.state.history[-100:]
        genis_ozet = _metrik_ozet(genis)
        uz = {}
        for g in genis:
            c = uz.setdefault(g.get("uzunluk", 0), [0, 0])
            c[1] += 1
            c[0] += 1 if g.get("cozuldu") else 0
        print("      uzunluğa göre (son 100): " + " ".join(
            f"{k}:{v[0]}/{v[1]}" for k, v in sorted(uz.items()))
            + f" | zor görev başarısı {genis_ozet['bilgilendirici_cozulen']}/{genis_ozet['bilgilendirici']}"
            + f" | kaynak: {dict(sorted(genis_ozet['kaynak_dagilimi'].items()))}")


def _sonuc_to_metrik(ln: int, r: SolveResult, task: Task) -> dict:
    """SolveResult'u standart metrik sözlüğüne çevirir."""
    kayit = {
        "cozuldu": r.solved,
        "seviye": task.level,
        "uzunluk": ln,
        "deneme": r.attempts,
        "kaynak": getattr(r, "kaynak", "beam"),
    }
    return _metrik_kayit(kayit)


def compare(asm, state, count, seed=7):
    try:
        from .asm_ogren_emulator import AILELER
    except ImportError:
        from asm_ogren_emulator import AILELER
    duz = {a: 1.0 for a in AILELER}
    emu = Emulator()
    adapter = asm.dataset_adapter
    gen = TaskGenerator(emu, OPS, CURRICULUM, adapter=adapter)
    sol = BeamSearchSolver(emu, OPS, CURRICULUM, adapter=adapter)
    rng = random.Random(seed)
    sonuc = {"düz": [], "ağırlık": [], "tam": []}
    for i in range(count):
        lv = min(state.max_level, CURRICULUM_MAX_LEVEL)
        cfg = CURRICULUM[lv]
        ln = rng.randint(1, cfg.max_instructions)
        task = gen.generate(asm, rng, lv, ln)
        if task is None:
            continue
        cf, cco = context_key(task.training, lv)
        lw = state.weights.weights(cf, AILELER, cco)
        for label, w, um in (("düz", duz, False), ("ağırlık", lw, False), ("tam", lw, True)):
            tr = random.Random(seed * 1000 + i)
            ms = copy.deepcopy(state) if um else None
            r = sol.solve(asm, task, w, tr, lv, ms, record_to_brain=False)
            sonuc[label].append((ln, r, task))
    for label, liste in sonuc.items():
        metrikler = [_sonuc_to_metrik(ln, r, task) for ln, r, task in liste]
        ozet = _metrik_ozet([m for m in metrikler])
        cz = ozet["cozulen"]
        ort = ozet["ort_deneme"]
        med = ozet["medyan_deneme"]
        bs = [(i + 1, m["uzunluk"], m["attempts"]) for i, m in enumerate(metrikler) if not m["solved"]]
        print(f"{label:11}: {cz}/{len(liste)} çözüldü | ort. deneme {ort:.0f}, medyan {med}")
        print(f"  başarısız: {bs}")
        print(f"  kaynak dağılımı: {dict(sorted(ozet['kaynak_dagilimi'].items()))}")
        print(f"  bilgilendirici: {ozet['bilgilendirici_cozulen']}/{ozet['bilgilendirici']} "
              f"(%{ozet['bilgilendirici_orani']*100:.0f})")
    print("eşleştirilmiş başarı farkı:")
    for b, c in (("düz", "ağırlık"), ("ağırlık", "tam"), ("düz", "tam")):
        br, cr = sonuc[b], sonuc[c]
        k = [i + 1 for i, ((_, x), (_, y)) in enumerate(zip(br, cr)) if not x.solved and y.solved]
        kay = [i + 1 for i, ((_, x), (_, y)) in enumerate(zip(br, cr)) if x.solved and not y.solved]
        print(f"  {c} vs {b}: +{len(k)} / -{len(kay)} | kazandı={k} kaybetti={kay}")


def _cozum_aciklamasi(program):
    if not program:
        return "çözüm bulunamadı"
    acik = {
        "mov": "kaynak değerini hedef yazmac/belleğe kopyalar",
        "arithmetic": "aritmetik işlem gerçekleştirir",
        "logic": "mantıksal işlem gerçekleştirir",
        "shift": "bit kaydırma işlemi gerçekleştirir",
        "unary": "tek operandlı işlem gerçekleştirir",
        "control": "akış kontrolü / sistem çağrısı / yığın işlemi gerçekleştirir",
        "memory": "bellek okuma/yazma işlemi gerçekleştirir",
        "diger": "diğer işlem gerçekleştirir",
    }
    satirlar = []
    for i, kod in enumerate(program, 1):
        fam = _family_of(kod)
        cat = _prefix_to_nn_category(fam) if fam else "diger"
        satirlar.append(f"  {i}. {kod} — {acik.get(cat, acik['diger'])}")
    return "\n".join(satirlar)


def build_parser():
    import argparse
    ap = argparse.ArgumentParser(description="x86-64 Assembly öğrenme organu")
    ap.add_argument("--dakika", type=float, default=0)
    ap.add_argument("--kiyas", type=int, default=0)
    ap.add_argument("--rapor", action="store_true")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--kok", default=None)
    ap.add_argument("--coz-json", default=None)
    ap.add_argument("--seviye", type=int, default=1)
    ap.add_argument("--azami-komut", type=int, default=None)
    ap.add_argument("--butce", type=int, default=600000)
    ap.add_argument("--zaman-asimi", type=float, default=60.0)
    return ap


def main(argv=None):
    import sys
    args = build_parser().parse_args(argv)
    root = Path(args.kok).resolve() if args.kok else Path(__file__).resolve().parent.parent
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        from .asm_uzuv import AsmUzuv
    except ImportError:
        from asm_uzuv import AsmUzuv
    asm = AsmUzuv(root=root)
    sp = asm.uzuv_dir / "asm_ogren.json"
    state = LearningState(sp)
    state.load()
    rng = random.Random(args.seed)
    emu = Emulator()
    adapter = asm.dataset_adapter
    learner = AssemblyLearner(asm, state, CURRICULUM, OPS, emu, rng, adapter=adapter)
    if args.coz_json:
        try:
            spec = json.loads(Path(args.coz_json).read_text(encoding="utf-8"))
            if not isinstance(spec, dict):
                raise ValueError("JSON root must be an object")
            tr = spec.get("training")
            va = spec.get("validation")
            if not isinstance(tr, list) or not isinstance(va, list):
                raise ValueError("JSON must contain training and validation arrays")
            result = learner.solve_examples(tr, va, level=args.seviye,
                                            max_length=args.azami_komut,
                                            budget=args.butce,
                                            timeout_seconds=args.zaman_asimi)
        except (OSError, ValueError, TypeError) as e:
            print(json.dumps({"hata": str(e)}, ensure_ascii=False), file=sys.stderr)
            return 2
        print(json.dumps({
            "cozuldu": result.solved, "program": result.program,
            "aciklama": _cozum_aciklamasi(result.program),
            "deneme": result.attempts,
            "emulator_uyusmazligi": result.emulator_mismatch,
            "zaman_asimi": result.timed_out,
        }, ensure_ascii=False))
        return 0 if result.solved else 1
    if args.dakika:
        learner.run(args.dakika)
    if args.kiyas:
        compare(asm, state, args.kiyas, seed=args.seed or 7)
    if args.rapor or not (args.dakika or args.kiyas or args.coz_json):
        learner.report()
        print(f"öğrenilen kalıp sayısı: {len(state.primitives)}")
        for ctx in sorted(state.primitives,
                          key=lambda c: -sum(v[1] for v in state.weights.records.get(c, {}).values()))[:5]:
            wm = state.weights.weights(ctx, AILELER)
            ei = sorted(wm, key=lambda a: -wm[a])[:3]
            print(f"  kalıp {ctx}: önce {', '.join(ei)}")
        asm.rapor()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


try:
    from .asm_ogren_emulator import AILELER
except ImportError:
    from asm_ogren_emulator import AILELER


__all__ = [
    "AssemblyLearner", "compare", "_cozum_aciklamasi", "build_parser", "main",
    "ZOR_ESIK", "ZOR_ORANI", "KONTROL_PENCERE", "KONTROL_MIN_ZOR",
    "TERFI_ORANI", "DUSUS_ORANI", "MIN_KALIS", "SOGUMA", "SEVIYE_BUTCELERI",
    "_bilgilendirici", "_gecmis_kaydi_gecerli", "seviye_karari",
    "_normalize_memory_mapping",
]
