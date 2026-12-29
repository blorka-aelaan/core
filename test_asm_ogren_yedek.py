"""Tests for the ``asm_ogren_8mb_yedek.json`` backup mechanism in ``LearningState``.

Covers ``yedekle()``, ``yedekten_yukle()`` and the ``load()`` fallback to the
backup file when the main file is missing or corrupt, plus periodic backup
behavior (every ``YEDEK_ARALIGI`` saves) and main/backup sync after save.

Tests are deterministic and isolated with ``tempfile.TemporaryDirectory()``.
"""

import json
import tempfile
from pathlib import Path

import pytest

try:
    from uzuv.asm_ogren import LearningState
except ImportError:  # pragma: no cover - doğrudan betik olarak çalıştırıldığında
    from asm_ogren import LearningState  # type: ignore[no-redef,import-not-found]


def _dolu_state(path: Path) -> LearningState:
    """Test durumunu doldurup döndürür (henüz kaydetmez)."""
    state = LearningState(path)
    state.max_level = 3
    state.max_length = 5
    state.level_start_idx = 2
    state.total_tasks = 42
    state.level_max_length = {1: 2, 2: 4, 3: 8, 4: 16}
    state.failures = {"ctx_a": {("mov rax, 1",), ("add rbx, rcx",)}}
    state.primitives = {"ctx_a": ["mov rax, 1"]}
    state.programs = {"ctx_a": [["mov rax, 1", "add rbx, rcx"]]}
    state.weights.record_attempts("ctx_a", {"add:rr": (3, 5)})
    state.history = [
        {"cozuldu": True, "seviye": 1, "uzunluk": 3, "deneme": 1, "pc": 0, "op": "nop"},
        {"cozuldu": False, "seviye": 2, "uzunluk": 5, "deneme": 4, "pc": 1, "op": "mov rax, 1"},
    ]
    return state


def _assert_yedek_yuklendi(state: LearningState) -> None:
    assert state.max_level == 3
    assert state.max_length == 5
    assert state.level_start_idx == 2
    assert state.total_tasks == 42
    assert state.level_max_length == {1: 2, 2: 4, 3: 8, 4: 16}
    assert ("mov rax, 1",) in state.failures.get("ctx_a", set())
    assert ("add rbx, rcx",) in state.failures.get("ctx_a", set())
    assert state.primitives.get("ctx_a") == ["mov rax, 1"]
    assert state.programs.get("ctx_a") == [["mov rax, 1", "add rbx, rcx"]]
    assert state.weights.records.get("ctx_a", {}).get("add:rr") == [3, 5]
    assert state.history == [
        {"cozuldu": True, "seviye": 1, "uzunluk": 3, "deneme": 1, "pc": 0, "op": "nop"},
        {"cozuldu": False, "seviye": 2, "uzunluk": 5, "deneme": 4, "pc": 1, "op": "mov rax, 1"},
    ]


# --------------------------------------------------------------------------- yedekle()


def test_yedekle_creates_backup_file():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        state = _dolu_state(path)
        state.yedekle()
        assert state.yedek_dosya.exists()
        assert state.yedek_dosya.name == "asm_ogren_8mb_yedek.json"
        assert state.yedek_dosya.parent == path.parent
        data = json.loads(state.yedek_dosya.read_text(encoding="utf-8"))
        assert set(data) == {
            "bagil", "gecmis", "max_length", "level_max_length",
            "level_start_idx", "max_level", "total_tasks",
            "failures", "primitives", "programs",
        }


# --------------------------------------------------------------------------- yedekten_yukle()


def test_yedekten_yukle_restores_state():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        state = _dolu_state(path)
        state.yedekle()

        restored = LearningState(path)
        assert restored.yedekten_yukle() is True
        _assert_yedek_yuklendi(restored)


def test_yedekten_yukle_returns_false_when_backup_missing():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        state = LearningState(path)
        assert state.yedekten_yukle() is False


# --------------------------------------------------------------------------- load() fallback


def test_load_falls_back_to_backup_when_main_missing():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        state = _dolu_state(path)
        state.yedekle()
        assert not path.exists()  # ana dosya asla yazılmadı

        loaded = LearningState(path)
        loaded.load()
        _assert_yedek_yuklendi(loaded)


def test_load_falls_back_to_backup_when_main_corrupt():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        path.write_text("{not valid json", encoding="utf-8")
        state = _dolu_state(path)
        state.yedekle()

        loaded = LearningState(path)
        loaded.load()
        _assert_yedek_yuklendi(loaded)


def test_load_main_file_takes_precedence_over_backup():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        main_state = _dolu_state(path)
        main_state.max_level = 9
        main_state.save()

        backup_state = _dolu_state(path)
        backup_state.max_level = 4
        backup_state.yedekle()

        loaded = LearningState(path)
        loaded.load()
        assert loaded.max_level == 9  # ana dosya kazanıyor


# --------------------------------------------------------------------------- periodic backup


def test_periodic_backup_every_n_saves(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(LearningState, "YEDEK_ARALIGI", 3)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        state = LearningState(path)

        state.save()
        state.save()
        assert not state.yedek_dosya.exists()  # 1. ve 2. save'de yedek yok

        state.save()  # 3. save -> yedek yazılır
        assert state.yedek_dosya.exists()

        state.save()
        state.save()
        assert state.yedek_dosya.exists()  # hala mevcut (4., 5. save)

        state.save()  # 6. save -> yedek yeniden yazılır
        assert state.yedek_dosya.exists()


# --------------------------------------------------------------------------- sync


def test_backup_and_main_in_sync_after_save(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(LearningState, "YEDEK_ARALIGI", 1)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "asm_ogren.json"
        state = _dolu_state(path)
        state.save()

        assert state.yedek_dosya.exists()
        main = json.loads(path.read_text(encoding="utf-8"))
        backup = json.loads(state.yedek_dosya.read_text(encoding="utf-8"))

        assert backup["bagil"] == main["bagil"]
        assert backup["max_length"] == main["max_length"]
        assert backup["level_max_length"] == main["level_max_length"]
        assert backup["level_start_idx"] == main["level_start_idx"]
        assert backup["max_level"] == main["max_level"]
        assert backup["total_tasks"] == main["total_tasks"]
        assert backup["failures"] == main["failures"]
        assert backup["primitives"] == main["primitives"]
        assert backup["programs"] == main["programs"]
        assert backup["gecmis"] == main["gecmis"]
