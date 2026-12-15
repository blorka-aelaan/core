"""Bounded host resource guard for explicitly approved local processes."""

import json
import os
import re
import signal
import time
from pathlib import Path


MEMORY_LIMIT_PERCENT = 90.0
CPU_LIMIT_PERCENT = 100.0
CPU_SUSTAINED_SECONDS = 300.0
ACTION_COOLDOWN_SECONDS = 300.0
CHECK_INTERVAL_SECONDS = 30.0
MAX_ALLOWLIST_SIZE = 20
PROCESS_NAME = re.compile(r"^[A-Za-z0-9._-]{1,15}$")
PROTECTED_NAMES = frozenset({
    "bash", "sh", "dash", "zsh", "fish", "ksh", "csh", "tcsh",
    "python", "python2", "python3", "pypy", "node", "nodejs", "npm",
    "init", "systemd", "sshd", "dbus-daemon", "systemd-journald",
    "kthreadd", "udevd", "networkmanager",
})


class ResourceGuard:
    """Observe resource pressure and send one graceful signal when authorized."""

    def __init__(
        self,
        root,
        proc_root="/proc",
        *,
        clock=None,
        signal_fn=None,
        pid=None,
        uid=None,
        check_interval=CHECK_INTERVAL_SECONDS,
        cpu_duration=CPU_SUSTAINED_SECONDS,
        action_cooldown=ACTION_COOLDOWN_SECONDS,
    ):
        self.policy_path = Path(root) / "zeka" / "process_guard.json"
        self.proc_root = Path(proc_root)
        self.clock = clock or time.monotonic
        self.signal_fn = signal_fn
        self.pid = os.getpid() if pid is None else int(pid)
        self.uid = os.getuid() if uid is None else int(uid)
        self.check_interval = max(0.0, float(check_interval))
        self.cpu_duration = max(0.0, float(cpu_duration))
        self.action_cooldown = max(0.0, float(action_cooldown))
        self._next_check = 0.0
        self._previous_host = None
        self._previous_processes = {}
        self._previous_process_time = None
        self._high_cpu_since = None
        self._last_action = None
        self._last_error = None
        self._last_policy = None

    def tick(self):
        now = float(self.clock())
        if now < self._next_check:
            return None
        self._next_check = now + self.check_interval

        policy, error = self._load_policy()
        if error:
            self._reset_observation()
            if error == self._last_error:
                return None
            self._last_error = error
            return {"action": "policy_error", "error": error}
        self._last_error = None
        signature = (policy["enabled"], tuple(policy["allow_stop"]))
        policy_changed = self._last_policy is not None and signature != self._last_policy
        self._last_policy = signature
        if policy_changed:
            self._reset_observation()
            return {
                "action": "policy_updated",
                "enabled": policy["enabled"],
                "allow_stop": policy["allow_stop"],
            }
        if not policy["enabled"] or not policy["allow_stop"]:
            self._reset_observation()
            return None

        try:
            snapshot = self._snapshot()
        except (OSError, ValueError, IndexError) as error:
            self._reset_observation()
            message = "%s: %s" % (type(error).__name__, str(error)[:160])
            if message == self._last_error:
                return None
            self._last_error = message
            return {"action": "telemetry_error", "error": message}
        self._last_error = None

        cpu_percent = self._system_cpu_percent(snapshot, now)
        memory_percent = self._memory_percent(snapshot)
        process_cpu = self._process_cpu_percent(snapshot, now)

        if cpu_percent is not None and cpu_percent >= CPU_LIMIT_PERCENT:
            if self._high_cpu_since is None:
                self._high_cpu_since = now
        else:
            self._high_cpu_since = None

        cpu_triggered = (
            self._high_cpu_since is not None
            and now - self._high_cpu_since > self.cpu_duration
        )
        memory_triggered = (
            memory_percent is not None
            and memory_percent >= MEMORY_LIMIT_PERCENT
        )
        if not memory_triggered and not cpu_triggered:
            return None
        if (self._last_action is not None
                and now - self._last_action < self.action_cooldown):
            return None

        triggers = []
        if memory_triggered:
            triggers.append("memory")
        if cpu_triggered:
            triggers.append("cpu")
        for trigger in triggers:
            candidate = self._select_candidate(
                snapshot["processes"],
                policy["allow_stop"],
                trigger,
                process_cpu,
            )
            if candidate is None:
                continue
            return self._signal_candidate(
                candidate,
                trigger,
                cpu_percent,
                memory_percent,
                now,
            )
        return None

    def _load_policy(self):
        try:
            with self.policy_path.open("r", encoding="utf-8") as stream:
                policy = json.load(stream)
        except FileNotFoundError:
            return {"enabled": False, "allow_stop": []}, None
        except (OSError, ValueError) as error:
            return None, "%s: %s" % (type(error).__name__, str(error)[:160])

        if not isinstance(policy, dict) or not isinstance(policy.get("enabled"), bool):
            return None, "geçersiz politika: enabled boolean olmalı"
        if set(policy) - {"enabled", "allow_stop"}:
            return None, "geçersiz politika: desteklenmeyen alan"
        names = policy.get("allow_stop")
        if not isinstance(names, list) or len(names) > MAX_ALLOWLIST_SIZE:
            return None, "geçersiz politika: allow_stop en fazla 20 ad olmalı"
        clean_names = []
        for name in names:
            if (not isinstance(name, str) or not PROCESS_NAME.fullmatch(name)
                    or name.lower() in PROTECTED_NAMES):
                return None, "geçersiz politika: korumasız, tam süreç adları gerekli"
            if name not in clean_names:
                clean_names.append(name)
        return {"enabled": policy["enabled"], "allow_stop": clean_names}, None

    def _snapshot(self):
        pids = os.listdir(self.proc_root)
        processes = {}
        for entry in pids:
            if not entry.isdigit():
                continue
            process = self._read_process(int(entry))
            if process is not None:
                processes[process["pid"]] = process

        with (self.proc_root / "stat").open("r", encoding="ascii") as stream:
            fields = stream.readline().split()
        if not fields or fields[0] != "cpu" or len(fields) < 5:
            raise ValueError("geçersiz /proc/stat")
        cpu_values = [int(value) for value in fields[1:]]
        cpu_total = sum(cpu_values)
        cpu_idle = cpu_values[3] + (cpu_values[4] if len(cpu_values) > 4 else 0)

        memory = {}
        with (self.proc_root / "meminfo").open("r", encoding="ascii") as stream:
            for line in stream:
                key, _, value = line.partition(":")
                if key in ("MemTotal", "MemAvailable"):
                    memory[key] = int(value.strip().split()[0])
        total = memory.get("MemTotal")
        available = memory.get("MemAvailable")
        if not total or available is None or available > total:
            raise ValueError("geçersiz /proc/meminfo")
        return {
            "processes": processes,
            "cpu_total": cpu_total,
            "cpu_idle": cpu_idle,
            "memory_total_kb": total,
            "memory_available_kb": available,
        }

    def _read_process(self, pid):
        directory = self.proc_root / str(pid)
        try:
            name = (directory / "comm").read_text(encoding="utf-8").strip()
            stat = (directory / "stat").read_text(encoding="ascii")
            statm = (directory / "statm").read_text(encoding="ascii").split()
            status = (directory / "status").read_text(encoding="ascii")
            _, separator, suffix = stat.rpartition(")")
            fields = suffix.split() if separator else []
            if not name or len(fields) <= 19 or len(statm) <= 1:
                return None
            uid = None
            for line in status.splitlines():
                if line.startswith("Uid:"):
                    uid = int(line.split()[1])
                    break
            if uid is None:
                return None
            return {
                "pid": pid,
                "name": name[:15],
                "uid": uid,
                "ppid": int(fields[1]),
                "cpu_ticks": int(fields[11]) + int(fields[12]),
                "starttime": int(fields[19]),
                "rss_kb": int(statm[1]) * (os.sysconf("SC_PAGE_SIZE") // 1024),
            }
        except (OSError, ValueError, IndexError):
            return None

    def _system_cpu_percent(self, snapshot, now):
        current = (snapshot["cpu_total"], snapshot["cpu_idle"], now)
        previous = self._previous_host
        self._previous_host = current
        if previous is None:
            return None
        total_delta = current[0] - previous[0]
        idle_delta = current[1] - previous[1]
        if total_delta <= 0 or idle_delta < 0 or idle_delta > total_delta:
            return None
        return 100.0 * (total_delta - idle_delta) / total_delta

    @staticmethod
    def _memory_percent(snapshot):
        total = snapshot["memory_total_kb"]
        available = snapshot["memory_available_kb"]
        return 100.0 * (total - available) / total if total > 0 else None

    def _process_cpu_percent(self, snapshot, now):
        elapsed = (
            now - self._previous_process_time
            if self._previous_process_time is not None else None
        )
        previous = self._previous_processes
        current = snapshot["processes"]
        rates = {}
        ticks_per_second = max(1, int(os.sysconf("SC_CLK_TCK")))
        if elapsed is not None and elapsed > 0:
            for pid, process in current.items():
                old = previous.get(pid)
                if old is None or old[0] != process["starttime"]:
                    continue
                ticks = process["cpu_ticks"] - old[1]
                if ticks >= 0:
                    rates[pid] = 100.0 * ticks / (ticks_per_second * elapsed)
        self._previous_processes = {
            pid: (process["starttime"], process["cpu_ticks"])
            for pid, process in current.items()
        }
        self._previous_process_time = now
        return rates

    def _select_candidate(self, processes, allowlist, trigger, process_cpu):
        protected = {1, self.pid}
        children = {}
        by_pid = {}
        for process in processes.values():
            by_pid[process["pid"]] = process
            children.setdefault(process["ppid"], []).append(process["pid"])
        ancestor = self.pid
        ancestors = set()
        while ancestor in by_pid and ancestor not in ancestors:
            ancestors.add(ancestor)
            ancestor = by_pid[ancestor]["ppid"]
            if ancestor in protected:
                break
            protected.add(ancestor)
        pending = [self.pid]
        while pending:
            parent = pending.pop()
            for child in children.get(parent, ()):
                if child not in protected:
                    protected.add(child)
                    pending.append(child)

        eligible = [
            process for process in processes.values()
            if process["name"] in allowlist
            and process["name"].lower() not in PROTECTED_NAMES
            and process["uid"] == self.uid
            and process["pid"] not in protected
        ]
        if trigger == "memory":
            eligible = [process for process in eligible if process["rss_kb"] > 0]
            eligible.sort(key=lambda process: process["rss_kb"], reverse=True)
        else:
            eligible = [
                process for process in eligible
                if process_cpu.get(process["pid"], 0.0) > 0
            ]
            eligible.sort(
                key=lambda process: process_cpu.get(process["pid"], 0.0),
                reverse=True,
            )
        return eligible[0] if eligible else None

    def _signal_candidate(
        self, candidate, trigger, cpu_percent, memory_percent, now
    ):
        def is_same_process():
            current = self._read_process(candidate["pid"])
            return (
                current is not None
                and current["name"] == candidate["name"]
                and current["uid"] == self.uid
                and current["starttime"] == candidate["starttime"]
            )

        try:
            if self.signal_fn is not None:
                if not is_same_process():
                    self._last_action = now
                    return self._changed_process_result(candidate, trigger)
                self.signal_fn(candidate["pid"], signal.SIGTERM)
            elif hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal"):
                pidfd = os.pidfd_open(candidate["pid"])
                try:
                    if not is_same_process():
                        self._last_action = now
                        return self._changed_process_result(candidate, trigger)
                    signal.pidfd_send_signal(pidfd, signal.SIGTERM)
                finally:
                    os.close(pidfd)
            else:
                if not is_same_process():
                    self._last_action = now
                    return self._changed_process_result(candidate, trigger)
                os.kill(candidate["pid"], signal.SIGTERM)
        except OSError as error:
            self._last_action = now
            return {
                "action": "signal_error",
                "process": candidate["name"],
                "pid": candidate["pid"],
                "trigger": trigger,
                "error": "%s: %s" % (type(error).__name__, str(error)[:160]),
            }

        self._last_action = now
        return {
            "action": "sigterm_sent",
            "process": candidate["name"],
            "pid": candidate["pid"],
            "trigger": trigger,
            "cpu_percent": (
                round(cpu_percent, 2) if cpu_percent is not None else None
            ),
            "memory_percent": (
                round(memory_percent, 2) if memory_percent is not None else None
            ),
        }

    @staticmethod
    def _changed_process_result(candidate, trigger):
        return {
            "action": "process_changed",
            "process": candidate["name"],
            "pid": candidate["pid"],
            "trigger": trigger,
        }

    def _reset_observation(self):
        self._previous_host = None
        self._previous_processes = {}
        self._previous_process_time = None
        self._high_cpu_since = None
