"""asm_ogren — nöral ağırlık karıştırcısı ve öğretim modeli."""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

try:
    from .asm_ogren_core import _prefix_to_nn_category
except ImportError:
    from asm_ogren_core import _prefix_to_nn_category


def nn_predict_op_weights(nn_ana, stim_features, families):
    if nn_ana is None:
        return {a: 0.5 for a in families}
    vektor = [0.0] * 48
    for i, val in enumerate(stim_features[:48]):
        vektor[i] = max(0.0, min(1.0, float(val)))
    raw_outputs = nn_ana.ileri_geçiş(vektor)
    category_scores = {
        "control":   float(raw_outputs[0]) if len(raw_outputs) > 0 else 0.5,
        "mov":       float(raw_outputs[1]) if len(raw_outputs) > 1 else 0.5,
        "arithmetic":float(raw_outputs[2]) if len(raw_outputs) > 2 else 0.5,
        "logic":     float(raw_outputs[3]) if len(raw_outputs) > 3 else 0.5,
        "shift":     float(raw_outputs[4]) if len(raw_outputs) > 4 else 0.5,
        "unary":     float(raw_outputs[5]) if len(raw_outputs) > 5 else 0.5,
        "memory":    float(raw_outputs[6]) if len(raw_outputs) > 6 else 0.5,
        "other":     float(raw_outputs[7]) if len(raw_outputs) > 7 else 0.5,
    }
    return {
        a: max(0.0, min(1.0, category_scores[_prefix_to_nn_category(a)]))
        for a in families
    }


class NNWeightBlender:
    def __init__(self, weight_table, nn_ana, stim_features, alpha=0.8):
        self.weight_table = weight_table
        self.nn_ana = nn_ana
        self.stim_features = list(stim_features or [0.0] * 48)
        self.alpha_base = max(0.0, min(1.0, alpha))
        self.alpha = self.alpha_base
        self._nn_cache = {}
        self._success_count = 0
        self._total_count = 0

    def set_context_keys(self, ctx_fine, ctx_coarse):
        self._ctx_fine = ctx_fine
        self._ctx_coarse = ctx_coarse

    def report_result(self, success):
        self._total_count += 1
        if success:
            self._success_count += 1
        oran = self._success_count / max(1, self._total_count)
        self.alpha = max(0.3, min(0.9, 0.3 + 0.6 * oran))

    def weights(self, ctx, families, ctx_coarse=None):
        base = self.weight_table.weights(ctx, families, ctx_coarse)
        cache_key = ctx
        if cache_key not in self._nn_cache:
            self._nn_cache[cache_key] = nn_predict_op_weights(
                self.nn_ana, self.stim_features, list(families)
            )
        nn_weights = self._nn_cache[cache_key]
        blended = {}
        for a in families:
            w_base = float(base.get(a, 0.5))
            w_nn = float(nn_weights.get(a, 0.5))
            blended[a] = (1.0 - self.alpha) * w_base + self.alpha * w_nn
        return blended


@dataclass
class ASMOgretimModel:
    samples: List[Tuple[List[float], str]] = field(default_factory=list)
    max_samples: int = 4096
    yol: Optional[Path] = None
    _sample_keys: Set[Tuple[Tuple[float, ...], str]] = field(
        default_factory=set, init=False, repr=False
    )

    def __post_init__(self):
        initial = list(self.samples)
        self.samples = []
        for features, family in initial:
            self.add(features, family)

    def add(self, features, family):
        vector = tuple(float(v) for v in features)
        if len(vector) != 48 or not family or not all(math.isfinite(v) for v in vector):
            return
        key = (vector, family)
        if key in self._sample_keys:
            return
        self.samples.append((list(vector), family))
        self._sample_keys.add(key)
        if len(self.samples) > self.max_samples:
            rf, rfam = self.samples.pop(0)
            self._sample_keys.discard((tuple(rf), rfam))

    def öğren(self, features, hedef, diske_yaz=False):
        """NN öğretim arayüzü: hedef vektöründen kategori çıkarır ve örneği ekler."""
        try:
            idx = max(range(len(hedef)), key=lambda i: hedef[i])
        except ValueError:
            return
        kategori = ["control", "mov", "arithmetic", "logic", "shift", "unary", "memory", "other"][
            min(idx, 7)
        ]
        self.add(list(features), kategori)
        if diske_yaz and self.yol is not None:
            self.save(self.yol)

    def kaydet(self):
        """Modeli kaydet yoluna (yol ayarlıysa)."""
        if self.yol is not None:
            self.save(self.yol)

    def tahmin_et(self, features, top_k=3):
        query = [float(v) for v in features]
        if len(query) != 48 or not all(math.isfinite(v) for v in query):
            return []
        query_norm = math.sqrt(sum(v * v for v in query))
        if query_norm == 0:
            return []
        scores = {}
        for sample, family in self.samples:
            sn = math.sqrt(sum(v * v for v in sample))
            if sn == 0:
                continue
            sim = sum(a * b for a, b in zip(query, sample)) / (query_norm * sn)
            if sim <= 0:
                continue
            scores[family] = max(scores.get(family, 0.0), sim)
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:max(0, top_k)]

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        payload = {
            "version": 1,
            "samples": [
                {"features": f, "family": fam} for f, fam in self.samples
            ],
        }
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        os.replace(temporary, path)

    @classmethod
    def load(cls, path):
        if not path.exists():
            return cls()
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or payload.get("version") != 1:
            raise ValueError(f"unsupported ASM model format: {path}")
        model = cls()
        for sample in payload.get("samples", []):
            if not isinstance(sample, dict):
                continue
            features = sample.get("features")
            family = sample.get("family")
            if isinstance(features, list) and isinstance(family, str):
                model.add(features, family)
        return model


__all__ = ["nn_predict_op_weights", "NNWeightBlender", "ASMOgretimModel"]
