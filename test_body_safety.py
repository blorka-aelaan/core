import json
import subprocess
from pathlib import Path

import pytest

import body
import katalog
import komut_tara
import kullan
from uzuv import asm_dogrula_beden


def _bare_body(world, real_rooms=None):
    instance = body.Body.__new__(body.Body)
    instance.world = Path(world)
    instance.real_rooms = real_rooms or {}
    return instance


def test_nonzero_command_exit_preserves_partial_output_and_never_uses_sudo(
        tmp_path, monkeypatch):
    instance = _bare_body(tmp_path)
    instance.allowed = {"find"}
    instance.quota = {"shell_timeout_sec": 1,
                      "shell_max_output_bytes": 1024}
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(argv)
        return subprocess.CompletedProcess(
            argv, 1, stdout="/tmp/partial\n", stderr="Permission denied")

    monkeypatch.setattr(body.subprocess, "run", fake_run)
    ok, stdout, stderr = instance._calistir(
        ["find", "/tmp"], ayrik=True)

    assert not ok
    assert stdout == "/tmp/partial\n"
    assert stderr == "Permission denied"
    assert calls == [["find", "/tmp"]]


def test_timeout_preserves_partial_command_output(tmp_path, monkeypatch):
    instance = _bare_body(tmp_path)
    instance.allowed = {"find"}
    instance.quota = {"shell_timeout_sec": 1,
                      "shell_max_output_bytes": 1024}

    def fake_run(argv, **kwargs):
        raise subprocess.TimeoutExpired(
            argv, 1, output=b"partial", stderr=b"still scanning")

    monkeypatch.setattr(body.subprocess, "run", fake_run)
    ok, stdout, stderr = instance._calistir(["find", "/tmp"], ayrik=True)

    assert not ok
    assert stdout == "partial"
    assert "still scanning" in stderr
    assert "zaman aşımı" in stderr


def test_output_limit_is_reported_as_partial(tmp_path, monkeypatch):
    instance = _bare_body(tmp_path)
    instance.allowed = {"find"}
    instance.quota = {"shell_timeout_sec": 1,
                      "shell_max_output_bytes": 64}
    monkeypatch.setattr(
        body.subprocess, "run",
        lambda argv, **kwargs: subprocess.CompletedProcess(
            argv, 0, stdout="123456" * 20, stderr=""))

    ok, output = instance._calistir(["find", "/tmp"])

    assert not ok
    assert "tavanı aşıldı" in output
    assert "123" in output


def test_selected_root_blocks_read_escape_but_allows_in_root_file(tmp_path):
    world = tmp_path / "world"
    host = tmp_path / "host"
    world.mkdir()
    host.mkdir()
    (host / "note.txt").write_text("host note")
    (tmp_path / "secret.txt").write_text("outside")
    instance = _bare_body(world, {"host": str(host)})

    assert instance.read("host", "note.txt")["novel"] == 1
    escaped = instance.read("kok", "../secret.txt")
    assert escaped["novel"] == 0
    assert "outside" not in escaped["obs"]


@pytest.mark.parametrize(
    "operation", ["write", "delete", "mkdir", "rmdir", "copy", "move",
                  "chmod", "chown"])
def test_mutations_are_confined_to_internal_world(tmp_path, operation):
    world = tmp_path / "world"
    host = tmp_path / "host"
    world.mkdir()
    host.mkdir()
    victim = host / "victim.txt"
    victim.write_text("unchanged")
    (host / "empty").mkdir()
    instance = _bare_body(world, {"host": str(host)})

    if operation == "write":
        result = instance.write("host", "victim.txt", "changed")
    elif operation == "delete":
        result = instance.delete("host", "victim.txt")
    elif operation == "mkdir":
        result = instance.mkdir("host", "new")
    elif operation == "rmdir":
        result = instance.rmdir("host", "empty")
    elif operation == "copy":
        result = instance.copy("host", "victim.txt", "copy.txt")
    elif operation == "move":
        result = instance.move("host", "victim.txt", "moved.txt")
    elif operation == "chmod":
        result = instance.chmod("host", "victim.txt", "000")
    else:
        result = instance.chown("host", "victim.txt", "0", "0")

    assert "engellendi" in result["obs"]
    assert victim.read_text() == "unchanged"
    assert not (host / "new").exists()
    assert not (host / "copy.txt").exists()
    assert not (host / "moved.txt").exists()
    assert (host / "empty").is_dir()


def test_mutation_rejects_traversal_and_symlink_escape(tmp_path):
    world = tmp_path / "world"
    world.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("unchanged")
    (world / "link").symlink_to(outside)
    instance = _bare_body(world)

    traversal = instance.write("kok", "../outside.txt", "changed")
    symlink = instance.write("kok", "link", "changed")

    assert "engellendi" in traversal["obs"]
    assert "engellendi" in symlink["obs"]
    assert outside.read_text() == "unchanged"


def test_old_successful_scan_records_are_scheduled_for_revalidation(tmp_path):
    db = katalog.Katalog(tmp_path / "catalog.db")
    db.klasor_yaz("/usr/bin", 10, 100, durum="ok")

    assert db.tarama_surumu_yukselt() == 1
    assert db.tamamlananlar() == set()
    assert "/usr/bin" in db.yapilanlar()
    assert db.tarama_surumu_yukselt() == 0
    db.kapat()


def test_command_inventory_records_executables_without_running_them(
        tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    marker = tmp_path / "executed"
    executable = bindir / "demo"
    executable.write_text("#!/bin/sh\ntouch %s\n" % marker)
    executable.chmod(0o755)

    commands, errors = komut_tara._komutlari_bul(str(bindir))

    assert str(executable) in commands["demo"]["paths"]
    assert not marker.exists()
    assert isinstance(errors, list)


def test_command_catalog_persists_paths_packages_and_whatis_description(
        tmp_path, monkeypatch):
    executable = str(tmp_path / "bin" / "demo")
    real_path = str(tmp_path / "bin" / "demo-real")
    commands = {
        "demo": {
            "paths": {executable},
            "real_paths": {real_path},
            "packages": set(),
            "description": None,
        }
    }
    monkeypatch.setattr(komut_tara, "_komutlari_bul",
                        lambda _path: (commands, []))
    monkeypatch.setattr(komut_tara, "_whatis_aciklamalari",
                        lambda _names, _path: ({"demo": "demo command"}, []))
    monkeypatch.setattr(komut_tara, "_paket_sahiplerini_bul",
                        lambda _commands: ({"demo": {"demo-package"}}, []))

    catalog = komut_tara.tarama_yap(root=tmp_path, path_value="/bin")
    stored = json.loads(
        (tmp_path / "zeka" / komut_tara.KATALOG_ADI).read_text())

    assert catalog["command_count"] == 1
    assert stored["commands"]["demo"] == {
        "paths": [executable],
        "packages": ["demo-package"],
        "description": "demo command",
    }


def test_command_catalog_matches_dpkg_symlink_paths(tmp_path):
    info_dir = tmp_path / "dpkg-info"
    info_dir.mkdir()
    (info_dir / "demo-package.list").write_text("/bin/demo\n")
    commands = {
        "demo": {
            "paths": {"/bin/demo"},
            "real_paths": {"/usr/bin/demo"},
        }
    }

    packages, errors = komut_tara._paket_sahiplerini_bul(
        commands, info_dir=info_dir)

    assert packages == {"demo": {"demo-package"}}
    assert not errors


def test_command_learner_uses_catalog_entries(tmp_path, monkeypatch):
    learner = kullan.Kullan.__new__(kullan.Kullan)
    learner.root = tmp_path
    learner._komut_katalogu = None
    events = []
    learner.jour = type("Journal", (), {
        "log": lambda _self, *args, **kwargs: events.append((args, kwargs))
    })()
    catalog = {
        "commands": {
            "demo": {
                "paths": ["/usr/bin/demo"],
                "packages": ["demo-package"],
                "description": "demo command",
            }
        },
        "errors": ["whatis unavailable"],
    }
    monkeypatch.setattr(
        komut_tara, "_komutlari_bul",
        lambda: ({"demo": {}}, ["scan warning"]))
    monkeypatch.setattr(
        komut_tara, "katalog_yukle_veya_tara",
        lambda **_kwargs: catalog)

    assert learner._sistem_komutlarini_tara() == ["demo"]
    learner._komut_katalogunu_arka_planda_tara()
    assert learner._komut_bilgisi("demo")["description"] == "demo command"
    assert events[0][0] == ("komut_katalog_uyari",)
    assert any(item[0] == ("komut_katalog_hazir",) for item in events)


def test_command_catalog_refresh_runs_in_background(tmp_path, monkeypatch):
    learner = kullan.Kullan.__new__(kullan.Kullan)
    learner.root = tmp_path
    learner._komut_katalogu = None
    learner._komut_katalogu_thread = None
    events = []
    learner.jour = type("Journal", (), {
        "log": lambda _self, *args, **kwargs: events.append((args, kwargs))
    })()
    catalog = {"commands": {"demo": {}}, "errors": []}
    monkeypatch.setattr(
        komut_tara, "katalog_yukle_veya_tara",
        lambda **_kwargs: catalog)

    assert learner.katalog_taramasini_baslat()
    learner._komut_katalogu_thread.join(timeout=2)

    assert not learner._komut_katalogu_thread.is_alive()
    assert learner._komut_katalogu is catalog
    assert any(item[0] == ("komut_katalog_hazir",) for item in events)


def test_asm_host_access_verification_is_disabled(monkeypatch):
    monkeypatch.setenv("ASM_DOGRULA_BEDEN_DEVRE_DISI", "1")
    result = asm_dogrula_beden.dene_beden("syscall")

    assert not result["tamam"]
    assert result["asama"] == "devre_disi"
    assert result["oracle"] is None
