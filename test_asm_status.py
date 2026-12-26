from pathlib import Path
from threading import Lock

from noral_beyn import NöralUstBeyn
import oz_hedef as oh
from uzuv.asm_uzuv import AsmUzuv
from uzuv.asm_ogren import (
    ASMOgretimModel,
    AssemblyLearner,
    LearningState,
    ZOR_ESIK,
)


class _SilentAsm(AsmUzuv):
    def log(self, kind, **data):
        pass


def _learner_with_history():
    state = LearningState(Path("unused"))
    state.total_tasks = 3
    state.max_level = 2
    state.max_length = 5
    state.history = [
        {
            "cozuldu": True,
            "uzunluk": ZOR_ESIK,
            "cozum_uzunluk": ZOR_ESIK,
        },
        {"cozuldu": False, "uzunluk": ZOR_ESIK},
        {"cozuldu": True, "uzunluk": 1, "cozum_uzunluk": 1},
    ]
    state.primitives = {"ctx-a": ["mov", "add"], "ctx-b": ["xor"]}
    state.failures = {"ctx-a": {("bad",)}}
    state.weights.records = {"ctx-a": {}}
    learner = AssemblyLearner.__new__(AssemblyLearner)
    learner.state = state
    learner.ogretim_modeli = ASMOgretimModel()
    learner.ogretim_modeli.add([1.0] + [0.0] * 47, "mov")
    learner.ogretim_modeli.add([0.0, 1.0] + [0.0] * 46, "arithmetic")
    learner._durum_kilidi = Lock()
    learner._durum_cache = {}
    learner._durum_raporu_guncelle()
    return learner


def test_asm_status_report_uses_observed_history_without_health_labels():
    learner = _learner_with_history()
    report = learner.durum_raporu()

    assert report["toplam_gorev"] == 3
    assert report["son_ornek_sayisi"] == 3
    assert report["son_cozulen"] == 2
    assert report["son_basari_orani"] == 2 / 3
    assert report["bilgilendirici_ornek_sayisi"] == 2
    assert report["bilgilendirici_cozulen"] == 1
    assert report["bilgilendirici_basari_orani"] == 0.5
    assert report["primtik"] == 3
    assert report["basarisiz_kumbara"] == 1
    assert report["ogretim_model_ornek"] == 2
    assert "sinif" not in report
    report["toplam_gorev"] = -1
    assert learner.durum_raporu()["toplam_gorev"] == 3


def test_upper_brain_returns_asm_status_in_results_and_statistics():
    existing = _learner_with_history()
    state = existing.state
    status = existing.durum_raporu()

    class _UpperFacingLearner:
        def __init__(self):
            self.state = state

        def run(self, minutes, solution_path=None, nn_ana=None, nn_asm=None, stim_features=None):
            return None

        def durum_raporu(self):
            return status

    learner = _UpperFacingLearner()
    upper = NöralUstBeyn.__new__(NöralUstBeyn)
    upper._asm_öğrenici = learner

    result = upper.asm_öğren(0)
    stats = upper.asm_istatistik()

    assert result["durum"] == stats["durum"]
    assert result["durum"]["son_basari_orani"] == 2 / 3


def test_asm_snapshot_reaches_autonomous_strength_goal(tmp_path):
    learner = _learner_with_history()
    learner.state.max_level = 3
    learner._durum_raporu_guncelle()
    upper = NöralUstBeyn.__new__(NöralUstBeyn)
    upper._asm_öğrenici = learner
    asm_stats = upper.asm_istatistik()
    goals = oh.OzHedef(None, None, kalici_yol=tmp_path / "oz_hedef.json")

    goals.guncelle(0.0, 100, {"asm": asm_stats})

    strength_goal = next(
        goal for goal in goals.kalici_hedefler()
        if goal["baslik"] == oh.GUCLENME_BASLIGI
    )
    steps = {step["id"]: step for step in strength_goal["plan"]}
    assert steps["guc_komut_kesfi"]["target"] == 15
    assert steps["guc_asm_seviye"]["target"] == 3


def test_run_publishes_a_fresh_snapshot_after_completion(tmp_path):
    learner = _learner_with_history()
    asm = _SilentAsm.__new__(_SilentAsm)
    asm.hata_dersleri = {}
    learner.asm = asm
    learner.state.path = tmp_path / "asm_state.json"
    learner.state.total_tasks = 4

    learner.run(0, solution_path=tmp_path / "unused.jsonl")

    assert learner.durum_raporu()["toplam_gorev"] == 4
    assert learner.state.path.exists()
