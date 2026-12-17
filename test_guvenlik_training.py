import json
import random
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

import egit_guvenlik as egit
import guvenlik
import zeka


@lru_cache(maxsize=1)
def _trained_model():
    rng = random.Random(5)
    physics = egit.fizik()
    data = egit.senaryo_uret(rng, physics, 40000)
    rng.shuffle(data)
    test = data[:len(data) // 5]

    model = guvenlik.Guvenlik()
    for features, label in data[len(data) // 5:]:
        model.ogren(features, label)
    return model, physics, test


def test_training_covers_live_energy_range_and_accepts_safe_shock():
    model, physics, _ = _trained_model()

    assert physics["cap"] >= 296.8
    assert egit.mini_omur(
        296.8, 26, False, "aninda", 50, physics
    )
    decision, score = model.karar_ver(296.8, 26, 50, False)
    assert decision == "uygula"
    assert score >= guvenlik.ESIK


def test_training_still_defers_a_lethal_shock():
    model, physics, _ = _trained_model()

    assert not egit.mini_omur(
        20, 90, False, "aninda", 50, physics
    )
    decision, score = model.karar_ver(20, 90, 50, False)
    assert decision == "bekle"
    assert score < guvenlik.ESIK


def test_holdout_has_no_false_shock_approvals_at_production_threshold():
    model, _, holdout = _trained_model()
    false_approvals = sum(
        model.tahmin(features) >= guvenlik.ESIK and not label
        for features, label in holdout
    )

    assert false_approvals == 0


def test_experience_loader_excludes_old_food_semantics(tmp_path):
    experience_file = tmp_path / "guvenlik_veri.jsonl"
    records = [
        {"surum": 2},
        {
            "surum": guvenlik.SURUM,
            "E": 296.8,
            "H": 26,
            "yemek": False,
            "sarsinti": 50,
            "tip": "aninda",
            "karar": "bekle",
        },
    ]
    experience_file.write_text(
        "\n".join(json.dumps(record) for record in records),
        encoding="utf-8",
    )

    with patch.object(zeka, "yol", return_value=Path(experience_file)):
        data, counts = egit.deneyim_yukle()

    assert len(data) == 1
    assert counts["eski"] == 1
    assert counts["yeni"] == 1
    assert counts["erteleme"] == 1
