import json
import os
import signal

from resource_guard import ResourceGuard


def _write_process(proc_root, pid, name, uid, ppid, cpu_ticks, rss_pages, start=1):
    directory = proc_root / str(pid)
    directory.mkdir(exist_ok=True)
    (directory / "comm").write_text(name, encoding="utf-8")
    fields = ["S", str(ppid)] + ["0"] * 18
    fields[11] = str(cpu_ticks)
    fields[12] = "0"
    fields[19] = str(start)
    (directory / "stat").write_text(
        "%d (%s) %s" % (pid, name, " ".join(fields)), encoding="ascii"
    )
    (directory / "statm").write_text(
        "1 %d 0 0 0 0 0" % rss_pages, encoding="ascii"
    )
    (directory / "status").write_text(
        "Name:\t%s\nUid:\t%d\t%d\t%d\t%d\n" % (name, uid, uid, uid, uid),
        encoding="ascii",
    )


def _write_host(proc_root, cpu_total=100, cpu_idle=50, available=500):
    (proc_root / "stat").write_text(
        "cpu %d 0 0 %d 0 0 0 0 0 0\n"
        % (cpu_total - cpu_idle, cpu_idle),
        encoding="ascii",
    )
    (proc_root / "meminfo").write_text(
        "MemTotal: 1000 kB\nMemAvailable: %d kB\n" % available,
        encoding="ascii",
    )


def _configure(root, enabled=True, allow_stop=None):
    policy_path = root / "zeka" / "process_guard.json"
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    policy_path.write_text(json.dumps({
        "enabled": enabled,
        "allow_stop": allow_stop or [],
    }), encoding="utf-8")
    return policy_path


def test_memory_pressure_signals_only_allowed_same_user_non_child(tmp_path):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    uid = os.getuid()
    _write_host(proc_root, available=100)
    _write_process(proc_root, 10, "core", uid, 1, 0, 10)
    _write_process(proc_root, 11, "editor", uid, 10, 0, 900)
    _write_process(proc_root, 12, "editor", uid, 1, 0, 300)
    _write_process(proc_root, 13, "editor", uid + 1, 1, 0, 999)
    _configure(tmp_path, allow_stop=["editor"])
    sent = []

    guard = ResourceGuard(
        tmp_path, proc_root, signal_fn=lambda pid, sig: sent.append((pid, sig)),
        pid=10, uid=uid,
    )
    result = guard.tick()

    assert result["action"] == "sigterm_sent"
    assert result["trigger"] == "memory"
    assert result["process"] == "editor"
    assert result["pid"] == 12
    assert sent == [(12, signal.SIGTERM)]


def test_cpu_pressure_must_be_sustained_before_signaling(tmp_path):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    uid = os.getuid()
    ticks_per_second = os.sysconf("SC_CLK_TCK")
    _configure(tmp_path, allow_stop=["worker"])
    now = [0.0]
    sent = []
    guard = ResourceGuard(
        tmp_path,
        proc_root,
        clock=lambda: now[0],
        signal_fn=lambda pid, sig: sent.append((pid, sig)),
        pid=10,
        uid=uid,
        check_interval=1,
        cpu_duration=2,
    )

    for second in range(5):
        now[0] = float(second)
        _write_host(
            proc_root,
            cpu_total=100 + second * 100,
            cpu_idle=50,
            available=500,
        )
        _write_process(
            proc_root, 10, "core", uid, 1, 0, 10,
        )
        _write_process(
            proc_root, 20, "worker", uid, 1,
            second * ticks_per_second, 20,
        )
        result = guard.tick()
        if second < 4:
            assert result is None

    assert result["action"] == "sigterm_sent"
    assert result["trigger"] == "cpu"
    assert sent == [(20, signal.SIGTERM)]


def test_missing_policy_is_disabled_by_default(tmp_path):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    sent = []
    guard = ResourceGuard(
        tmp_path, proc_root, signal_fn=lambda pid, sig: sent.append((pid, sig))
    )

    assert guard.tick() is None
    assert sent == []


def test_policy_changes_are_reported_before_new_observation_window(tmp_path):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    _write_host(proc_root)
    _write_process(proc_root, 20, "worker", os.getuid(), 1, 0, 20)
    policy_path = _configure(tmp_path, enabled=False, allow_stop=["worker"])
    now = [0.0]
    guard = ResourceGuard(
        tmp_path, proc_root, clock=lambda: now[0], check_interval=1
    )
    assert guard.tick() is None

    policy_path.write_text(json.dumps({
        "enabled": True,
        "allow_stop": ["worker"],
    }), encoding="utf-8")
    now[0] = 1.0
    result = guard.tick()

    assert result == {
        "action": "policy_updated",
        "enabled": True,
        "allow_stop": ["worker"],
    }


def test_invalid_shell_policy_fails_closed(tmp_path):
    proc_root = tmp_path / "proc"
    proc_root.mkdir()
    _write_host(proc_root, available=100)
    _configure(tmp_path, allow_stop=["bash"])
    sent = []
    guard = ResourceGuard(
        tmp_path, proc_root, signal_fn=lambda pid, sig: sent.append((pid, sig))
    )

    result = guard.tick()

    assert result["action"] == "policy_error"
    assert sent == []
