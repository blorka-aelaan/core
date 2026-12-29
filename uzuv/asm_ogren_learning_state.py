"""asm_ogren — kalıcı öğrenme durumu."""

from __future__ import annotations

import copy
import json
import os
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

try:
    from .asm_ogren_core import _gecmis_kaydi_gecerli
except ImportError:
    from asm_ogren_core import _gecmis_kaydi_gecerli

try:
    from .asm_ogren_weight_table import WeightTable
except ImportError:
    from asm_ogren_weight_table import WeightTable


@dataclass
class LearningState:
    YEDEK_DOSYA_ADI = "asm_ogren_8mb_yedek.json"
    YEDEK_ARALIGI = 50

    path: Path
    weights: WeightTable = field(default_factory=WeightTable)
    history: List[Dict[str, Any]] = field(default_factory=list)
    max_length: int = 1
    level_max_length: Dict[int, int] = field(default_factory=lambda: {1: 1, 2: 1, 3: 1, 4: 1})
    level_start_idx: int = 0
    max_level: int = 1
    total_tasks: int = 0
    failures: Dict[str, Set[Tuple[str, ...]]] = field(default_factory=dict)
    failure_types: Dict[str, Dict[str, int]] = field(default_factory=dict)
    primitives: Dict[str, List[str]] = field(default_factory=dict)
    programs: Dict[str, List[List[str]]] = field(default_factory=dict)
    yedek_sayaci: int = 0

    def __post_init__(self):
        self._kilit = threading.RLock()

    @property
    def yedek_dosya(self):
        return self.path.parent / self.YEDEK_DOSYA_ADI

    def __deepcopy__(self, memo):
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result
        for k, v in self.__dict__.items():
            if k == "_kilit":
                continue
            setattr(result, k, copy.deepcopy(v, memo))
        result._kilit = threading.RLock()
        return result

    def remember_program(self, contexts, codes):
        program = list(codes)
        if not program:
            return
        for context in dict.fromkeys(contexts):
            programs = self.programs.setdefault(context, [])
            if program not in programs:
                programs.append(program)
                del programs[:-32]
            if len(program) == 1:
                primitives = self.primitives.setdefault(context, [])
                if program[0] not in primitives:
                    primitives.append(program[0])
                    del primitives[:-256]

    def _durum_yukle(self, data):
        self.max_length = data.get("max_length", 1)
        self.level_max_length = data.get("level_max_length", {1: 1, 2: 1, 3: 1, 4: 1})
        if not isinstance(self.level_max_length, dict):
            self.level_max_length = {1: 1, 2: 1, 3: 1, 4: 1}
        else:
            self.level_max_length = {int(k): v for k, v in self.level_max_length.items()}
        self.level_start_idx = data.get("level_start_idx", 0)
        self.max_level = data.get("max_level", 1)
        self.total_tasks = data.get("total_tasks", 0)
        raw_failures = data.get("failures", {})
        self.failures = {}
        if isinstance(raw_failures, dict):
            for k, v in raw_failures.items():
                if not isinstance(k, str) or not isinstance(v, list):
                    continue
                values = {tuple(x) for x in v if isinstance(x, list)}
                if values:
                    self.failures[k] = set(list(values)[-200:])
        raw_failure_types = data.get("failure_types", {})
        self.failure_types = {}
        if isinstance(raw_failure_types, dict):
            for k, v in raw_failure_types.items():
                if isinstance(k, str) and isinstance(v, dict):
                    self.failure_types[k] = {
                        str(ft): int(c) for ft, c in v.items()
                        if isinstance(ft, str) and isinstance(c, (int, float))
                    }
        raw_primitives = data.get("primitives", {})
        self.primitives = {}
        if isinstance(raw_primitives, dict):
            for k, v in raw_primitives.items():
                if isinstance(k, str) and isinstance(v, list):
                    strings = [x for x in v if isinstance(x, str)]
                    if strings:
                        self.primitives[k] = list(dict.fromkeys(strings))[-256:]
        raw_programs = data.get("programs", {})
        self.programs = {}
        if isinstance(raw_programs, dict):
            for ctx, candidates in raw_programs.items():
                if isinstance(ctx, str) and isinstance(candidates, list):
                    self.programs[ctx] = [
                        list(p) for p in candidates
                        if isinstance(p, list) and all(isinstance(l, str) for l in p)
                    ]
        self.weights.records = data.get("bagil", {})
        raw_history = data.get("gecmis", [])
        if not isinstance(raw_history, list):
            import logging
            logging.getLogger("asm_ogren").warning("ASM öğrenme geçmişi liste değil; sıfırlandı")
            self.history = []
            return
        self.history = [dict(r) for r in raw_history if _gecmis_kaydi_gecerli(r)]

    def load(self):
        with self._kilit:
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                data = None
        if data is not None:
            self._durum_yukle(data)
            return
        self.yedekten_yukle()

    def yedekten_yukle(self):
        with self._kilit:
            try:
                data = json.loads(self.yedek_dosya.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return False
        self._durum_yukle(data)
        return True

    def yedekle(self):
        with self._kilit:
            payload = {
                "bagil": self.weights.records,
                "gecmis": self.history,
                "max_length": self.max_length,
                "level_max_length": self.level_max_length,
                "level_start_idx": self.level_start_idx,
                "max_level": self.max_level,
                "total_tasks": self.total_tasks,
                "failures": {k: [list(x) for x in v] for k, v in self.failures.items()},
                "failure_types": self.failure_types,
                "primitives": self.primitives,
                "programs": self.programs,
            }
            tmp = self.yedek_dosya.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.yedek_dosya)

    def save(self, keep_history=300):
        with self._kilit:
            for k, v in self.failures.items():
                if len(v) > 200:
                    v = set(list(v)[-200:])
                self.failures[k] = v
            for k, v in self.failure_types.items():
                if sum(v.values()) > 200:
                    # En çok görülen 200'ı tut
                    sorted_items = sorted(v.items(), key=lambda x: -x[1])[:200]
                    self.failure_types[k] = dict(sorted_items)
            for k, v in self.primitives.items():
                if len(v) > 256:
                    self.primitives[k] = list(dict.fromkeys(v))[-256:]
            for k, v in self.programs.items():
                if len(v) > 32:
                    self.programs[k] = [list(p) for p in v[-32:] if isinstance(p, list)]
            payload = {
                "bagil": self.weights.records,
                "gecmis": self.history[-keep_history:],
                "max_length": self.max_length,
                "level_max_length": self.level_max_length,
                "level_start_idx": self.level_start_idx,
                "max_level": self.max_level,
                "total_tasks": self.total_tasks,
                "failures": {k: [list(x) for x in v] for k, v in self.failures.items()},
                "failure_types": self.failure_types,
                "primitives": self.primitives,
                "programs": self.programs,
            }
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)
            self.yedek_sayaci += 1
            if self.yedek_sayaci % self.YEDEK_ARALIGI == 0:
                self.yedekle()


__all__ = ["LearningState"]
