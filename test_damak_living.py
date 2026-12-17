from types import SimpleNamespace
from unittest.mock import patch

import damak
import kutu_uretici
from damak import Damak
from organism import Organism


def _organism_with_damak(model, cfg):
    organism = object.__new__(Organism)
    organism.cfg = {"kurallar": cfg}
    organism.dam = model
    events = []
    organism.jour = SimpleNamespace(
        log=lambda event, **data: events.append((event, data))
    )
    return organism, events


def test_live_food_outcomes_train_damak_and_exploration_avoids_penalties():
    cfg = kutu_uretici.load_cfg(None)
    dam = Damak(lr=0.5)
    organism, events = _organism_with_damak(dam, cfg)
    penalty = "kutular/a/a1b2c3d4_emr"
    good = "kutular/a/a1b2c3d_emr"
    penalty_result = {"kutu": True, "gain": -50}
    good_result = {"kutu": True, "gain": 60}

    assert not dam.ok
    assert not organism._damak_yemek_sonucunu_ogren(
        penalty, {"kutu": False, "gain": -50}, None
    )
    assert dam.samples == 0

    for _ in range(20):
        assert organism._damak_yemek_sonucunu_ogren(
            penalty, penalty_result, None
        )
        assert organism._damak_yemek_sonucunu_ogren(good, good_result, None)

    assert dam.ok
    assert dam.sec(
        [penalty, good], cfg, epsilon=1.0, energy_room=100.0
    ) == good
    assert len([event for event, _ in events if event == "damak_ogren"]) == 40


def test_food_choice_caps_expected_gain_at_remaining_energy():
    cfg = kutu_uretici.load_cfg(None)
    less = "kutular/a/a1b2c3d_emr"
    more = "kutular/a/a1b2c3d4e_emr"

    class FixedFoodModel:
        def tahmin(self, feats):
            return 60.0 if "c=karisik|9" in feats else 20.0

    model = FixedFoodModel()
    with patch("damak.random.choice", side_effect=lambda values: values[0]) as choose:
        selected = Damak.sec(
            model, [less, more], cfg, epsilon=0.0, energy_room=10.0
        )

    assert selected == less
    assert choose.call_args.args[0] == [less, more]
    assert Damak.sec(model, [less, more], cfg, epsilon=0.0) == more
