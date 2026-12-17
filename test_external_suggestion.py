import json
import queue
import threading
from collections import deque
from types import SimpleNamespace
from typing import Any

from door import Door
from organism import GOREV_ONERI_SINIRI, Organism


class _Journal:
    def __init__(self):
        self.events = []

    def log(self, name, **data):
        self.events.append((name, data))


class _DoorUnderTest(Door):
    def __init__(self):
        self.queue: queue.Queue[Any] = queue.Queue()
        self.journal = _Journal()
        self.responses: list[tuple[Any, dict[str, Any]]] = []

    def _send_line(self, conn, text):
        self.responses.append((conn, json.loads(text)))


def _door():
    return _DoorUnderTest()


def test_door_gorev_message_becomes_validated_suggestion_event():
    door = _door()
    door._dispatch(
        json.dumps({"type": "gorev", "payload": "  Belgeleri incele  "}),
        object(),
    )

    assert door.queue.get_nowait() == {
        "type": "gorev_onerisi",
        "text": "Belgeleri incele",
    }
    assert door.responses[-1][1]["kabul"] == "oneri"
    assert door.journal.events[-1][0] == "door_gorev_onerisi"


def test_door_rejects_empty_nontext_and_oversized_suggestions():
    door = _door()
    for payload in ("  ", {"command": "run"}, "x" * 501):
        door._dispatch(
            json.dumps({"type": "gorev", "payload": payload}), object()
        )
        assert door.responses[-1][1]["type"] == "error"
        assert door.queue.empty()


def test_door_shock_message_queues_bounded_numeric_amount():
    door = _door()
    door._dispatch(
        json.dumps({"type": "shock", "payload": 25}), object()
    )

    assert door.queue.get_nowait() == "shock:25"
    assert door.responses[-1][1]["ack"] == "shock"


def test_door_rejects_invalid_shock_payloads():
    door = _door()
    for payload in (True, "25", float("nan"), -1, 201):
        door._dispatch(
            json.dumps({"type": "shock", "payload": payload}), object()
        )
        assert door.responses[-1][1]["error"] == "invalid_shock"
        assert door.queue.empty()


def test_organism_keeps_external_suggestions_in_bounded_inert_inbox():
    door_queue = queue.Queue()
    organism = Organism.__new__(Organism)
    organism.door = SimpleNamespace(queue=door_queue)
    organism.jour = _Journal()
    organism._gorev_onerileri = deque(maxlen=GOREV_ONERI_SINIRI)
    organism._gorev_onerileri_kilidi = threading.Lock()
    organism._gorev_oneri_sayaci = 0
    organism._sok_kuyrugu = deque()
    organism.guv = None
    organism._yemek_var_ust = False
    organism.hedef_tip = "self-chosen"
    organism.state = {"ticks": 12}
    organism.drives = SimpleNamespace(
        energy=50.0,
        hunger=20.0,
        alive=True,
        hayatta_kalma_modu=False,
        homeostaz_puani=lambda: 0.8,
    )
    organism.mind = SimpleNamespace(w={})
    organism.ust = SimpleNamespace(samples=4)
    organism._agir_is_future = None

    for number in range(GOREV_ONERI_SINIRI + 2):
        door_queue.put({
            "type": "gorev_onerisi",
            "text": "Öneri %d" % number,
        })
    organism._door_kuyrugunu_isle(13)

    status = organism._status()
    pending = status["gorev_onerileri"]
    assert len(pending) == GOREV_ONERI_SINIRI
    assert pending[0]["metin"] == "Öneri 2"
    assert pending[-1]["durum"] == "bekliyor"
    assert organism.hedef_tip == "self-chosen"
    assert organism._gorev_onerisi_var()
    tokens = organism._gorev_onerisi_tokenlari()
    assert "oneri:var" in tokens
    assert "oneri_kelime:öneri" in tokens
    assert sum(
        1 for event, _ in organism.jour.events
        if event == "door_oneri_kuyruk_tasti"
    ) == 2


def test_organism_defers_shock_until_safety_model_approves():
    class _SafetyModel:
        def __init__(self):
            self.decisions = [("bekle", 0.4), ("uygula", 0.9)]
            self.food_values = []

        def karar_ver(self, energy, hunger, amount, food):
            self.food_values.append(food)
            return self.decisions.pop(0)

    organism = Organism.__new__(Organism)
    organism.door = SimpleNamespace(queue=queue.Queue())
    organism.bod = SimpleNamespace(find_food=lambda: ["meal.bite"])
    organism.jour = _Journal()
    organism.drives = SimpleNamespace(energy=120.0, hunger=20.0)
    organism.guv = _SafetyModel()
    organism._yemek_var_ust = False
    organism._sok_kuyrugu = deque()
    organism.door.queue.put("shock:50")

    organism._door_kuyrugunu_isle(10)
    assert organism.drives.energy == 120.0
    assert len(organism._sok_kuyrugu) == 1
    assert any(event == "sok_ertelendi" for event, _ in organism.jour.events)

    organism._door_kuyrugunu_isle(11)
    assert organism.drives.energy == 70.0
    assert not organism._sok_kuyrugu
    assert organism.guv.food_values == [True, True]
    assert any(event == "sok_uygulandi" for event, _ in organism.jour.events)


def test_organism_turns_box_open_message_into_one_shot_request():
    organism = Organism.__new__(Organism)
    organism.door = SimpleNamespace(queue=queue.Queue())
    organism.jour = _Journal()
    organism.drives = SimpleNamespace(energy=100.0, hunger=20.0)
    organism.guv = None
    organism._yemek_var_ust = False
    organism._sok_kuyrugu = deque()
    organism._door_ac_talebi = False
    organism.door.queue.put("ac")

    organism._door_kuyrugunu_isle(10)

    assert organism._door_ac_talebi
    assert any(event == "door_ac_alindi" for event, _ in organism.jour.events)
    assert not any(
        event == "door_mesaj_yoksayildi" for event, _ in organism.jour.events
    )
