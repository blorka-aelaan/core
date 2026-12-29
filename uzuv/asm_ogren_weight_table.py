"""asm_ogren — bağlamsal op-aile ağırlık tablosu."""

from __future__ import annotations

try:
    from .asm_ogren_emulator import AILELER
except ImportError:
    from asm_ogren_emulator import AILELER

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple


@dataclass
class WeightTable:
    records: Dict[str, Dict[str, List[int]]] = field(default_factory=dict)

    LIFT_ONSEL = 2.0
    LIFT_ALT = 0.2
    LIFT_UST = 10.0
    NOTR = 1.0

    def weights(self, ctx_fine, families, ctx_coarse=None):
        def valid_counts(raw):
            if not isinstance(raw, dict):
                return {}
            counts = {}
            for family, value in raw.items():
                if (not isinstance(family, str)
                        or not isinstance(value, (list, tuple))
                        or len(value) != 2):
                    continue
                successes, observations = value
                if (isinstance(successes, bool) or not isinstance(successes, int)
                        or isinstance(observations, bool) or not isinstance(observations, int)
                        or observations <= 0 or successes < 0):
                    continue
                counts[family] = (min(successes, observations), observations)
            return counts

        contexts = [ctx_fine]
        legacy_fine = re.fullmatch(r"v2:l[1-4]:(.+)", ctx_fine)
        if legacy_fine:
            contexts.append(f"v2:{legacy_fine.group(1)}")
        if ctx_coarse is not None:
            contexts.append(ctx_coarse)
        legacy_coarse = (
            re.fullmatch(r"v4:L[1-4]:(.*)", ctx_coarse)
            if ctx_coarse is not None else None
        )
        if legacy_coarse:
            contexts.append(f"v3:L:{legacy_coarse.group(1)}")

        def weighted_counts(candidate):
            total_successes = sum(s for s, _ in candidate.values())
            total_observations = sum(o for _, o in candidate.values())
            if not total_successes or not total_observations:
                return {}, 0.0
            return candidate, total_successes / total_observations

        def family_weight(candidate, rate, family):
            successes, observations = candidate.get(family, (0, 0))
            if observations == 0:
                return self.NOTR
            posterior = (successes + self.LIFT_ONSEL * rate) / (observations + self.LIFT_ONSEL)
            lift = max(self.LIFT_ALT, min(self.LIFT_UST, posterior / rate))
            return self.NOTR * lift

        counts = {}
        baseline = 0.0
        first_informative = None
        selection_families = tuple(dict.fromkeys((*families, *AILELER)))
        for context in dict.fromkeys(contexts):
            candidate, rate = weighted_counts(valid_counts(self.records.get(context)))
            if candidate:
                if first_informative is None:
                    first_informative = (candidate, rate)
                counts, baseline = candidate, rate
                break

        if not counts and first_informative is not None:
            counts, baseline = first_informative

        sonuc = {}
        for family in families:
            if baseline == 0.0:
                sonuc[family] = self.NOTR
            else:
                sonuc[family] = family_weight(counts, baseline, family)
        return sonuc

    def record_attempts(self, ctx, evidence):
        row = self.records.setdefault(ctx, {})
        if not isinstance(row, dict):
            raise ValueError(f"invalid weight context: {ctx!r}")
        for family, value in evidence.items():
            if isinstance(value, (tuple, list)) and len(value) == 2:
                successes, observations = value
            elif isinstance(value, (int, bool)):
                successes, observations = int(bool(value)), 1
            else:
                raise TypeError(f"invalid evidence for family {family!r}")
            if (isinstance(successes, bool) or not isinstance(successes, int)
                    or isinstance(observations, bool) or not isinstance(observations, int)
                    or successes < 0 or observations < 0):
                raise ValueError(f"evidence counts must be non-negative integers for {family!r}")
            observations = max(successes, observations)
            if observations == 0:
                continue
            previous = row.get(family, [0, 0])
            if (not isinstance(previous, (list, tuple)) or len(previous) != 2
                    or any(isinstance(c, bool) or not isinstance(c, int) or c < 0 for c in previous)):
                raise ValueError(f"invalid stored evidence for family {family!r}")
            old_successes, old_observations = previous
            if old_observations == 0:
                old_successes = 0
            else:
                old_successes = min(old_successes, old_observations)
            row[family] = [old_successes + successes, old_observations + observations]


__all__ = ["WeightTable"]
