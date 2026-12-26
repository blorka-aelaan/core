#!/usr/bin/env python3
"""ASM command integration tests for the organism loop."""

import sys
import queue
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from beyin_kanali import UzuvKomutu
from organism import Organism


class _Journal:
    def __init__(self):
        self.events = []

    def log(self, name, **data):
        self.events.append((name, data))


class _Drives:
    def __init__(self, energy, in_danger=False):
        self.energy = energy
        self.in_danger = in_danger


class _ImmediateExecutor(ThreadPoolExecutor):
    def __init__(self):
        super().__init__(max_workers=1)

    def submit(self, function, /, *args, **kwargs):
        future = Future()
        try:
            future.set_result(function(*args, **kwargs))
        except Exception as exc:
            future.set_exception(exc)
        return future


class _Ust:
    def __init__(self):
        self.run_calls = []
        self.save_calls = 0
        self.uzuv_sonuclari = []

    def asm_öğren(self, dakika, nn_asm=None):
        self.run_calls.append(dakika)
        return {
            "oturum_gorev": 10,
            "oturum_cozulen": 8,
            "yeni_primtik": 1,
        }

    def uzuv_sonucu_al(self, sonuc):
        self.uzuv_sonuclari.append(sonuc)
        return True

    def save(self):
        self.save_calls += 1


def _organism(energy, in_danger=False):
    organism = Organism.__new__(Organism)
    organism.drives = _Drives(energy, in_danger)
    organism.ust = _Ust()
    organism.jour = _Journal()
    organism._uzuv_istek_sayaci = 0
    organism._uzuv_sonuc_kuyrugu = queue.SimpleQueue()
    organism._agir_is_kilidi = threading.Lock()
    organism._agir_is_future = None
    return organism


organism = _organism(energy=50)
result = organism._asm_ogren_komutunu_calistir()
assert result["oturum_gorev"] == 10
assert organism.ust.run_calls == [2.0]
assert organism.ust.save_calls == 0
assert organism.ust.uzuv_sonuclari[-1].uzuv == "asm"
assert organism.ust.uzuv_sonuclari[-1].durum == "tamam"
assert organism.jour.events[-1][0] == "asm_ogren_dongu"

for organism in (_organism(energy=30), _organism(energy=50, in_danger=True)):
    assert organism._asm_ogren_komutunu_calistir() is None
    assert organism.ust.run_calls == []
    assert organism.ust.save_calls == 0
    assert organism.jour.events[-1] == (
        "asm_ogren_atlandi", {"neden": "kaynak_az"}
    )

organism = _organism(energy=50)
komut = UzuvKomutu(1, "asm", "ogren", {"dakika": 2.0})
future = Future()
organism._agir_is_future = future
future.set_result({"oturum_gorev": 10, "oturum_cozulen": 8})
organism._agir_is_durumunu_topla(future, komut)
assert organism.jour.events == []
assert organism._agir_is_future is None
organism._uzuv_sonuclarini_isle(12)
assert organism.ust.uzuv_sonuclari[-1].istek_id == 1
assert organism.jour.events[-1] == (
    "asm_ogren_dongu",
    {"istek_id": 1, "oturum_gorev": 10, "oturum_cozulen": 8},
)

organism = _organism(energy=50)
organism._agir_is_kuyrugu = _ImmediateExecutor()
try:
    assert organism._asm_ogren_komutunu_baslat() == {"durum": "basladi"}
    assert organism.ust.run_calls == [2.0]
    assert organism.ust.uzuv_sonuclari == []
    organism._uzuv_sonuclarini_isle(14)
    assert organism.ust.uzuv_sonuclari[-1].uzuv == "asm"
    assert organism.jour.events[-1][0] == "asm_ogren_dongu"
finally:
    organism._agir_is_kuyrugu.shutdown(wait=True)

organism = _organism(energy=50)
komut = UzuvKomutu(2, "asm", "ogren", {"dakika": 2.0})
future = Future()
organism._agir_is_future = future
future.set_exception(RuntimeError("limb failed"))
organism._agir_is_durumunu_topla(future, komut)
organism._uzuv_sonuclarini_isle(13)
assert organism.ust.uzuv_sonuclari[-1].durum == "hata"
assert organism.jour.events[-1][0] == "asm_ogren_hata"

# Guvenli sistem DSL denetimi duman testi
from sistem_hafiza import GuvenliDegisim, GuvenliDegisimDSL
organism = Organism.__new__(Organism)
organism.jour = _Journal()
organism.guvenli_degisim = GuvenliDegisim("/tmp/core_organism_denetim.jsonl")
organism.guvenli_dsl = GuvenliDegisimDSL()
dogrulama = organism._guvenli_dsl_denetle(200)
assert dogrulama is not None
assert dogrulama["basarili"] is True
assert organism.jour.events[-1][0] == "guvenli_sistem_denetim"

degisim = GuvenliDegisim("/tmp/core_organism_security_test.jsonl")
dsl = GuvenliDegisimDSL()
yol1, _ = degisim.snapshot()
yol2, _ = degisim.snapshot()
assert yol1 != yol2
assert degisim.planla("apt install testpkg")["uygulama_izinli"] is False
try:
    dsl.islem("servis_durumu", "core; apt install testpkg")
    raise AssertionError("güvenli olmayan hedef kabul edildi")
except ValueError:
    pass

import tempfile
from benlik import BenlikSnapshot
with tempfile.TemporaryDirectory() as benlik_dir:
    benlik = BenlikSnapshot(Path(benlik_dir))
    benlik.karar_kaydet({"tik": 300, "komut": "asm_ogren", "guven": 0.75, "kaynak": "model", "eylem": "rest", "basarili": True})
    for i in range(205):
        benlik.gelisim_ekle({"olay": "test", "n": i})
    yeniden = BenlikSnapshot(Path(benlik_dir))
    assert yeniden.veri["son_karar"]["komut"] == "asm_ogren"
    assert yeniden.veri["son_karar"]["tik"] == 300
    assert len(yeniden.veri["gelisim"]) == 200

with tempfile.TemporaryDirectory() as benlik_dir:
    organism = Organism.__new__(Organism)
    organism.journal = _Journal()
    organism.oz = SimpleNamespace()
    organism._benlik_yukle(Path(benlik_dir))
    assert organism.benlik is not None
    assert organism.journal.events[0][0] == "benlik_recall"

print("organism ASM integration tests: ALL PASSED")
