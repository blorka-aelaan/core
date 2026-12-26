#!/usr/bin/env python3
"""Integration tests for ``uzuv/sensor_kesif.py`` with ``uzuv/asm_ogren.py``.

Covers:
    * ``SensorKesifMotoru`` initialization.
    * ``kesfet(adim_no=1)`` discovery step (deterministic; no real /sys or
      assembler dependency).
    * Integration of sensor discovery into ``AssemblyLearner.run()`` with a
      mocked sensor motoru (works when /sys/class/thermal is unavailable).
    * Capacity bonus application (beam_width / budget).
    * Completed steps are not re-discovered.
    * ``SENSOR_KEŞIF_ON_ASAMA=False`` disables the integration.

Tests are deterministic (fixed seeds), use ``tempfile`` for isolation and do
not write to the real repository (``uzuv/kaslar/`` and the real journal are
left untouched).
"""

from __future__ import annotations

import json
import os
import random
import tempfile
import time
from pathlib import Path

import pytest

try:
    from uzuv.asm_ogren import (  # type: ignore[no-redef]
        AssemblyLearner,
        CURRICULUM,
        Emulator,
        LearningState,
        OPS,
    )
    import uzuv.sensor_kesif as sensor_kesif_mod  # type: ignore[no-redef]
    from uzuv.sensor_kesif import SensorKesifMotoru  # type: ignore[no-redef]
except ImportError:  # pragma: no cover - direkt betik olarak calistirildiginda
    import sensor_kesif as sensor_kesif_mod  # type: ignore[no-redef,import-not-found]
    from asm_ogren import (  # type: ignore[no-redef,import-not-found]
        AssemblyLearner,
        CURRICULUM,
        Emulator,
        LearningState,
        OPS,
    )
    from sensor_kesif import SensorKesifMotoru  # type: ignore[no-redef,import-not-found]

try:  # journal (istege bagli; yoksa gunluk kaydi atlanir)
    from journal import Journal  # type: ignore[no-redef,import-not-found]
except ImportError:  # pragma: no cover
    Journal = None  # type: ignore[assignment]

SYS_THERMAL = Path("/sys/class/thermal")


# --------------------------------------------------------------------------- Test doubles


class _FakeAsm:
    """Stand-in for ``AsmUzuv`` that always verifies (no real codegen)."""

    def __init__(self) -> None:
        self.uzuv_dir = Path(tempfile.mkdtemp(prefix="asm_kesif_test_"))
        self.hata_dersleri = {}

    def tahmin_dene(self, kod, tahmin, baslangic=None, baslangic_bellek=None):
        return {"dogru": True, "fark": {}, "surpriz": 0.0, "sonuc": {}}

    def _calistir(
        self, kod, baslangic=None, baslangic_bellek=None, bellek_adresleri=None
    ):
        return {"tamam": True}

    def program_kaydet(self, *args, **kwargs):
        return None

    def log(self, *args, **kwargs):
        return None


class _FakeSensorMotor:
    """Deterministik SensorKesifMotoru kopyasi; /sys ve derleyiciye ihtiyac duymaz."""

    def __init__(self) -> None:
        self.kefedilen_sensorler = {}
        self.kapasite_bonusu = {"beam_width": 0, "budget": 0}
        self.calls = []

    def _asm_kodu_yukle(self, adim_no):
        return f"mov rax, {adim_no}\nret\n"

    def kesfet(self, adim_no, sensor_yolu=None, dogrula=True):
        self.calls.append(adim_no)
        self.kefedilen_sensorler[f"adim{adim_no}"] = {
            "ad": f"adim{adim_no}",
            "sensor_yolu": sensor_yolu,
        }
        self.kapasite_bonusu["beam_width"] += {1: 32, 2: 64, 3: 128}[adim_no]
        self.kapasite_bonusu["budget"] += {1: 1000, 2: 2000, 3: 5000}[adim_no]
        return {
            "basarili": True,
            "adim": adim_no,
            "ad": f"adim{adim_no}",
            "odul": 0.1,
            "mesaj": f"sensor {adim_no} kesfedildi",
            "kapasite_artis": {
                "beam_width": {1: 32, 2: 64, 3: 128}[adim_no],
                "budget": {1: 1000, 2: 2000, 3: 5000}[adim_no],
            },
            "stdout": "sensor_cikti",
            "oracle": None,
            "toplam_odul": 0.1,
        }


def _make_learner(seed=1, tmp_path=None):
    tmp_path = tmp_path or Path(tempfile.mkdtemp(prefix="sensor_entegre_"))
    state = LearningState(tmp_path / "state.json")
    state.load()
    return AssemblyLearner(
        _FakeAsm(), state, CURRICULUM, OPS, Emulator(), random.Random(seed)
    )


# --------------------------------------------------------------------------- SensorKesifMotoru


def test_sensor_motoru_initializes_correctly():
    motor = SensorKesifMotoru()
    assert motor.kefedilen_sensorler == {}
    assert motor.kapasite_bonusu == {"beam_width": 0, "budget": 0}
    assert motor.toplam_odul == 0.0
    assert hasattr(motor, "rapor")
    assert hasattr(motor, "kesfet")


def test_kesfet_adim1_basarili(monkeypatch):
    """Adim 1 keşfi basarili olmali (derleme/calisma sahte lese de akis dogrulanir)."""
    motor = SensorKesifMotoru()

    monkeypatch.setattr(
        sensor_kesif_mod,
        "_derle_ve_calistir",
        lambda asm_kodu, zaman_asimi=5.0: {
            "basarili": True,
            "stdout": "sensor_turu_bulundu\n",
            "hata": None,
            "asama": "bitti",
        },
    )
    monkeypatch.setattr(
        sensor_kesif_mod,
        "_kaydet_kasaya",
        lambda adim_no, ad, asm_kodu, stdout: Path("fake/adim1_sensor_turunu_bul.bin"),
    )

    sonuc = motor.kesfet(adim_no=1, sensor_yolu="/sys/class/thermal/", dogrula=True)

    assert sonuc["basarili"] is True
    assert sonuc["adim"] == 1
    assert sonuc["ad"] == "sensor_turunu_bul"
    assert sonuc["odul"] == 0.10
    assert sonuc["kapasite_artis"] == {"beam_width": 32, "budget": 1000}
    assert "adim1" in motor.kefedilen_sensorler
    assert motor.kapasite_bonusu == {"beam_width": 32, "budget": 1000}


@pytest.mark.skipif(
    not SYS_THERMAL.exists(), reason="/sys/class/thermal yok; gercek kesif atlaniyor"
)
def test_kesfet_adim1_gercek_when_sys_mevcut(monkeypatch):
    """Gercek derleme/calisma yolu; /sys/class/thermal varsa calistirilir.

    ``_kaydet_kasaya`` sahte lesen uzuv/kaslar/ yazilmaz (repo kirlenmemesi icin).
    """
    motor = SensorKesifMotoru()
    monkeypatch.setattr(
        sensor_kesif_mod,
        "_kaydet_kasaya",
        lambda adim_no, ad, asm_kodu, stdout: Path("fake/adim1_sensor_turunu_bul.bin"),
    )

    sonuc = motor.kesfet(adim_no=1, sensor_yolu="/sys/class/thermal/", dogrula=True)
    assert sonuc["basarili"] is True, sonuc.get("hata")
    assert sonuc["adim"] == 1


# --------------------------------------------------------------------------- AssemblyLearner entegrasyonu


def test_sensor_kesif_entegre_ogrenme_dongusu(monkeypatch, tmp_path):
    """Sahte sensor motoru ile ogrenme dongusu: adimlar sirali kesfedilir."""
    learner = _make_learner(seed=7, tmp_path=tmp_path)
    motor = _FakeSensorMotor()
    learner.sensor_motoru = motor
    learner._sensor_adim_no = 1
    learner._sensor_tamamlanan_adimlar = set()
    learner._sensor_budget_bonusu = 0
    # Gercek journal dosyasina yazilmasi icin gecici bir journal bagla.
    if Journal is not None:
        journal_yolu = tmp_path / "journal.jsonl"
        learner._sensor_journal = Journal(journal_yolu)

    before = learner.state.max_length
    learner.run(minutes=0.01)

    assert motor.calls == [1, 2, 3], motor.calls
    assert learner._sensor_budget_bonusu == 1000 + 2000 + 5000
    assert learner.state.max_length > before
    assert "sensor_kesif_adim1" in learner.state.programs
    assert "sensor_kesif_adim2" in learner.state.programs
    assert "sensor_kesif_adim3" in learner.state.programs
    assert learner._sensor_tamamlanan_adimlar == {1, 2, 3}

    if Journal is not None:
        kayitlar = [
            json.loads(satir)
            for satir in (tmp_path / "journal.jsonl").read_text(encoding="utf-8").splitlines()
            if satir.strip()
        ]
        assert any(k.get("kind") == "sensor_kesif" for k in kayitlar), kayitlar


def test_kapasite_bonusu_uygulanir(tmp_path):
    """Basarili keisf beam_width'i max_length'e, budget'i bursuna ekler."""
    learner = _make_learner(seed=3, tmp_path=tmp_path)
    motor = _FakeSensorMotor()
    learner.sensor_motoru = motor
    learner._sensor_adim_no = 1
    learner._sensor_tamamlanan_adimlar = set()
    learner._sensor_budget_bonusu = 0

    before = learner.state.max_length
    sonuc = {
        "basarili": True,
        "adim": 1,
        "mesaj": "ok",
        "odul": 0.1,
        "kapasite_artis": {"beam_width": 32, "budget": 1000},
    }
    learner._sensor_keisf_basarili_uygula(1, sonuc, "/sys/class/thermal/")

    assert learner.state.max_length == before + 32
    assert learner._sensor_budget_bonusu == 1000
    assert "sensor_kesif_adim1" in learner.state.programs


def test_tamamlanan_adimlar_kefedilmez(tmp_path):
    """Zaten kesfedilen adim tekrar kesfetilmez (kesfet cagrisi atlanir)."""
    learner = _make_learner(seed=5, tmp_path=tmp_path)
    motor = _FakeSensorMotor()
    learner.sensor_motoru = motor
    learner._sensor_adim_no = 1
    learner._sensor_tamamlanan_adimlar = set()
    learner._sensor_budget_bonusu = 0

    # Adim 1 zaten kefedilmis gibi goster.
    motor.kefedilen_sensorler["adim1"] = {"ad": "adim1"}
    learner._sensor_tamamlanan_adimlar.add(1)

    learner._sensor_kesif_adim_calistir()
    # Adim 1 atlanir, siradaki (2) kesfetmeye calisilir.
    assert motor.calls == [2], motor.calls

    # Tekrar cagirildiginda adim 2 zaten kefedilmis degil ama bu sefer
    # _sensor_tamamlanan_adimlar'e eklenmemis; kesfet(2) cagriliyor ve
    # sonrasi tamamlanir. Ucuncu cagirma adim 3'e gecer.
    learner._sensor_kesif_adim_calistir()
    assert motor.calls == [2, 3], motor.calls

    learner._sensor_kesif_adim_calistir()
    assert motor.calls == [2, 3], "tum adimlar bittiysa yeni cagri olmamali"


def test_sensor_keisf_on_asama_false_devre_disi(monkeypatch, tmp_path):
    """SENSOR_KEŞIF_ON_ASAMA=False sensor motorunu baslatmaz ve entegrasyonu kapatir.

    ``AssemblyLearner.__init__`` bayragi calisma aninda okuduktan
    ``uzuv.asm_ogren.SENSOR_KEŞIF_ON_ASAMA`` uzerinden monkeypatch ile
    kapatilabilir (modul yeniden yuklenmesine gerek yok).
    """
    import uzuv.asm_ogren as ao  # type: ignore[no-redef]

    monkeypatch.setattr(ao, "SENSOR_KEŞIF_ON_ASAMA", False)

    learner = AssemblyLearner(
        _FakeAsm(),
        LearningState(tmp_path / "state.json"),
        CURRICULUM,
        OPS,
        Emulator(),
        random.Random(1),
    )
    assert learner.sensor_motoru is None
    assert learner._sensor_tamamlanan_adimlar == set()

    # Dongu calistirilirken keisf cagrilmamali (sensor_motoru None).
    learner.run(minutes=0.01)
    assert learner._sensor_budget_bonusu == 0
