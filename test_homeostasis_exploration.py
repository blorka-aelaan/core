#!/usr/bin/env python3
"""Adaptif yeme ve güvenli keşif davranışı regresyon testleri."""

from types import SimpleNamespace
from pathlib import Path
import tempfile

from drives import Drives
from organism import Organism
from reward import OdulHesaplayici


def make_drives(energy=450.0, hunger=0.0):
    return Drives({
        "metabolism": {
            "energy_start": energy,
            "energy_cap": 450.0,
            "energy_decay_per_tick": 4.0,
            "hunger_start": hunger,
            "hunger_growth_per_tick": 4.0,
            "eat_hunger_relief": 45.0,
            "pain_threshold": 30.0,
        }
    })


def test_eating_tracks_need():
    drives = make_drives()
    assert not drives.needs_food

    drives.hunger = drives.eat_hunger_threshold
    assert drives.needs_food

    drives.hunger = 0.0
    drives.energy = drives.energy_cap * drives.eat_energy_ratio
    assert drives.needs_food

    drives.energy = drives.pain_threshold
    assert drives.needs_food

    organism = object.__new__(Organism)
    organism.root = Path(tempfile.mkdtemp())
    organism.drives = drives
    organism.bod = SimpleNamespace()
    organism.kul = SimpleNamespace(eylemler=lambda: ["cmd:ls", "help:ls"])
    assert "eat" in organism._hesapla_feasible()

    drives.energy = drives.energy_cap
    drives.hunger = 0.0
    assert "eat" not in organism._hesapla_feasible()
    organism.mind = SimpleNamespace(decide=lambda _stim, feasible: feasible[0])
    actions, selected = organism._beslenmeyi_sinirla(
        "state", ["eat", "rest"], "eat"
    )
    assert "eat" not in actions
    assert selected == "rest"


def test_safe_exploration_schedule():
    organism = object.__new__(Organism)
    organism.root = Path(tempfile.mkdtemp())
    organism.drives = make_drives()
    organism.bod = SimpleNamespace()
    organism.hedef_tip = None
    assert organism.drives.safe_to_explore
    assert organism._kesif_araligi() == 40

    organism.hedef_tip = "AG_TARA"
    assert organism._kesif_araligi() == 100

    organism.hedef_tip = None
    organism.drives.hunger = 40.0
    assert not organism.drives.safe_to_explore
    assert organism._kesif_araligi() == 100


def test_mood_tracks_body_without_state_read_side_effects():
    drives = make_drives()
    drives.sikilma = 0.5
    drives.usb_keşif_bonusu = 0.25
    drives.usb_keşif_süresi = 2
    initial = drives.state()["mood"].copy()
    epsilon = drives.epsilon

    for _ in range(3):
        drives.state()

    assert drives.epsilon == epsilon
    assert drives.usb_keşif_süresi == 2
    assert drives.usb_keşif_bonusu == 0.25

    drives.energy = 90.0
    drives.hunger = 80.0
    drives.disk_yuzde = 95.0
    drives.mood_etki()
    assert drives.mood["mutluluk"] < initial["mutluluk"]
    assert drives.mood["korku"] > initial["korku"]
    assert drives.mood_dominant == "korku"

    drives.tick()
    assert abs(drives.epsilon - 0.49) < 1e-9
    assert drives.usb_keşif_süresi == 1
    drives.tick()
    assert drives.epsilon == 0.55
    assert drives.usb_keşif_süresi == 0
    assert drives.usb_keşif_bonusu == 0.0


def test_available_food_overrides_learning_and_removes_unavailable_eat():
    organism = object.__new__(Organism)
    organism.drives = make_drives(energy=20.0, hunger=80.0)
    organism._yemek_var_ust = True
    organism.jour = SimpleNamespace(log=lambda *_args, **_kwargs: None)
    organism.mind = SimpleNamespace(
        decide=lambda _stim, feasible: feasible[0]
    )

    feasible, action = organism._beslenmeyi_sinirla(
        "state", ["rest", "asm_ogren"], "rest"
    )
    assert action == "eat"
    assert "eat" in feasible

    organism._yemek_var_ust = False
    feasible, action = organism._beslenmeyi_sinirla(
        "state", ["eat", "rest"], "eat"
    )
    assert action == "rest"
    assert "eat" not in feasible


def test_target_based_command_exploration_filter():
    organism = object.__new__(Organism)
    organism.root = Path(tempfile.mkdtemp())
    organism.drives = make_drives()
    organism.bod = SimpleNamespace()
    organism.kul = SimpleNamespace(
        kesif_eylemleri=lambda: ["cmd:ip", "cmd:ss"],
        eylemler=lambda: ["cmd:cat", "cmd:stat"],
    )

    feasible = organism._hesapla_feasible()

    assert "cmd:ip" in feasible
    assert "cmd:ss" in feasible
    assert "cmd:cat" not in feasible
    assert "cmd:stat" not in feasible


def test_eat_reward_requires_verified_target_progress():
    reward = OdulHesaplayici({})

    assert reward.sistem_odulu(
        gain=10.0,
        cost=1.0,
        veto=0.0,
        relief_done=45.0,
        res={"yasam_istegi": 1.0},
        act="eat",
    ) == -1.0
    assert reward.sistem_odulu(
        gain=10.0,
        cost=1.0,
        veto=0.0,
        relief_done=45.0,
        res={"ilerleme": True, "yasam_istegi": 1.0},
        act="eat",
    ) > 0.0


def test_eat_progress_window_is_single_tick():
    organism = object.__new__(Organism)
    organism._hedef_ilerleme_tik = 10

    assert organism._hedef_ilerleme_dogrulandi(11) is True
    assert organism._hedef_ilerleme_dogrulandi(12) is False


if __name__ == "__main__":
    test_eating_tracks_need()
    test_safe_exploration_schedule()
    test_mood_tracks_body_without_state_read_side_effects()
    test_available_food_overrides_learning_and_removes_unavailable_eat()
    print("Homeostaz, keşif ve ruh hali: 4/4 OK")
