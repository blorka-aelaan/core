from argparse import Namespace
import hashlib

import gunluk_olcum
from gunluk_olcum import (
    _tohumlari_ayristir,
    cache_context_presence,
    deneme_ozeti,
    deneme_say,
    program_context_presence,
)


def test_cozulmeyen_gorevin_deneme_sayisi_sansurlu():
    assert deneme_say({"solved": False, "attempts": 500}, 500) is None
    assert deneme_say({"solved": True, "attempts": 23}, 500) == 23


def test_program_tanisi_kaba_baglam_anahtarini_sayar():
    training = [
        {"rax": 1, "cikti": {"rax": 2}},
        {"rax": 3, "cikti": {"rax": 4}},
    ]
    _fine, coarse = gunluk_olcum.D.context_key(training, 1)
    presence = program_context_presence(training, 1, {coarse: [["add rax, 1"]]})
    assert presence == {"fine": False, "coarse": True, "legacy_fine": False}
    assert program_context_presence(training, 1, {coarse: []}) == {
        "fine": False, "coarse": False, "legacy_fine": False
    }


def test_onbellek_tanisi_primitive_eslesmelerini_de_sayar():
    training = [
        {"rax": 1, "cikti": {"rax": 2}},
        {"rax": 3, "cikti": {"rax": 4}},
    ]
    _fine, coarse = gunluk_olcum.D.context_key(training, 1)
    presence = cache_context_presence(
        training,
        1,
        programs={},
        primitives={coarse: ["add rax, 1"]},
    )
    assert presence["programs"] == {
        "fine": False, "coarse": False, "legacy_fine": False
    }
    assert presence["primitives"] == {
        "fine": False, "coarse": True, "legacy_fine": False
    }
    assert presence["cache"] == {
        "fine": False, "coarse": True, "legacy_fine": False
    }


def test_deneme_ozeti_sansurlu_ciftleri_wilcoxondan_cikarir():
    summary = deneme_ozeti(
        [10, None, 7],
        [5, 8, None],
        [True, False, True],
        [True, True, False],
    )
    assert summary["iki_taraf_cozuldu"] == 1
    assert summary["sansurlu_taban"] == 1
    assert summary["sansurlu_diger"] == 1
    assert summary["ort_taban"] == 10
    assert summary["ort_diger"] == 5
    assert summary["daha_hizli"] == 1


def test_taze_tohumlari_virgulle_ayristirir():
    assert _tohumlari_ayristir("7,8,9") == [7, 8, 9]
    assert _tohumlari_ayristir(None) == [None]

    try:
        _tohumlari_ayristir("7,,9")
    except ValueError:
        pass
    else:
        raise AssertionError("empty seed was accepted")


def test_ol_kosullarini_tum_taze_tohumlarda_calistirir(monkeypatch):
    calls = []
    monkeypatch.setattr(
        gunluk_olcum,
        "ol_bir",
        lambda _args, _state, budget, _label, seed, _snapshot_id:
            calls.append((seed, budget)),
    )
    gunluk_olcum.ol(
        Namespace(butce="100,200", state=None, taze="7,8")
    )
    assert calls == [(7, 100), (7, 200), (8, 100), (8, 200)]


def test_ol_tum_kosullarda_tek_state_snapshot_kullanir(monkeypatch, tmp_path):
    source = tmp_path / "live.json"
    source.write_text("initial", encoding="utf-8")
    snapshots = []

    monkeypatch.setattr(gunluk_olcum, "canli_state_yolu", lambda _arg: source)

    def fake_run(_args, snapshot, budget, _label, seed, snapshot_id):
        snapshots.append((snapshot, budget, seed, snapshot_id, open(snapshot).read()))
        if len(snapshots) == 1:
            source.write_text("changed by live learner", encoding="utf-8")

    monkeypatch.setattr(gunluk_olcum, "ol_bir", fake_run)
    gunluk_olcum.ol(
        Namespace(butce="100,200", state=None, taze="7,8")
    )

    expected_hash = hashlib.sha256(b"initial").hexdigest()
    assert len(snapshots) == 4
    assert {row[0] for row in snapshots} == {snapshots[0][0]}
    assert {row[3] for row in snapshots} == {expected_hash}
    assert all(row[4] == "initial" for row in snapshots)
