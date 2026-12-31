"""Bounded subprocess scheduler for the offline suite (one module per worker)."""
from contextlib import ExitStack
import ctypes
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest


def contain_windows_worker():
    """Put this process and its future children in a kill-on-close Windows job."""
    from ctypes import wintypes as w

    class Limits(ctypes.Structure):
        _fields_ = [("process_time", w.LARGE_INTEGER), ("job_time", w.LARGE_INTEGER),
                    ("flags", w.DWORD), ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
                    ("active", w.DWORD), ("affinity", ctypes.c_size_t),
                    ("priority", w.DWORD), ("scheduling", w.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Limits), ("io_counters", ctypes.c_uint64 * 6),
                    ("memory_limits_and_peaks", ctypes.c_size_t * 4)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = w.HANDLE
    kernel.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    limits = Extended()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    job = kernel.CreateJobObjectW(None, None)
    if not (job and kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
            and kernel.AssignProcessToJobObject(job, w.HANDLE(-1))):
        raise ctypes.WinError(ctypes.get_last_error())
    # The non-inheritable raw handle lives until process exit, including a crash.


def worker(module, output):
    if os.name == "nt":
        contain_windows_worker()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from ci_tests import cases, run_suite

    sys.path.insert(0, os.getcwd())
    loader = unittest.TestLoader()
    if not module:
        started = time.perf_counter()
        suite = loader.discover("tests")
        if loader.errors:
            raise RuntimeError("\n".join(loader.errors))
        groups = {}
        for case in cases(suite):
            groups.setdefault(type(case).__module__, []).append(case.id())
        result = dict(groups=groups, discovery=time.perf_counter() - started)
    else:
        sys.path.insert(0, os.path.abspath("tests"))
        result = run_suite(loader.loadTestsFromName(module))
    output.write_text(json.dumps(result), encoding="utf-8")


def group_alive(proc):
    proc.poll()
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # macOS can deny the probe as a group exits. Retry during the grace
        # period and keep the group eligible for a real kill if still present.
        return True
    return True


def finish(proc, directory, remaining):
    try:
        if os.name == "nt":
            proc.kill()
        elif proc in remaining:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        proc.wait(timeout=5)
    finally:
        sys.stderr.write((directory / "output.log").read_text(encoding="utf-8", errors="replace"))


def retire(workers, depth):
    # All groups share one grace period. A nested controller must finish its
    # own escalation before the outer controller forcibly kills its group.
    remaining = set(workers)
    with ExitStack() as cleanup:
        for proc, directory in workers.items():
            cleanup.callback(finish, proc, directory, remaining)
        if os.name == "nt":
            return
        for proc in workers:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                remaining.discard(proc)
        deadline = time.monotonic() + 3 / (2 ** depth)
        while remaining and time.monotonic() < deadline:
            for proc in list(remaining):
                if not group_alive(proc):
                    remaining.remove(proc)
            if remaining:
                time.sleep(.025)


def schedule(root, modules, jobs, deadline, cancelled):
    depth = min(8, max(0, int(os.environ.get("AH_CI_POOL_DEPTH", "0"))))
    pending = iter(enumerate(modules))
    active = {}
    finished = {}
    try:
        while True:
            if cancelled:
                raise RuntimeError("Parallel suite cancelled")
            if time.monotonic() >= deadline:
                raise RuntimeError("Parallel suite deadline exceeded")
            while len(active) < jobs:
                item = next(pending, None)
                if item is None:
                    break
                index, module = item
                directory = root / (str(index) if module else "discovery")
                directory.mkdir()
                env = dict(os.environ, TMPDIR=str(directory), TEMP=str(directory), TMP=str(directory))
                env.pop("GITHUB_STEP_SUMMARY", None)
                env["AH_CI_POOL_DEPTH"] = str(depth + 1)
                cmd = [sys.executable, "-IB", "-X", "utf8", str(Path(__file__).resolve()),
                       module, str(directory / "report.json")]
                started = time.monotonic()
                with (directory / "output.log").open("wb") as stream:
                    proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT, env=env,
                                            start_new_session=os.name != "nt")
                active[proc] = module, directory, started
            if not active:
                return finished
            for proc in list(active):
                if proc.poll() is None:
                    continue
                module, directory, started = active.pop(proc)
                elapsed = time.monotonic() - started
                retire({proc: directory}, depth)
                if proc.returncode:
                    raise RuntimeError(f"Worker {module or 'discovery'} exited with {proc.returncode}")
                report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
                measured = (report["overhead"] + sum(row[3] for row in report["rows"])
                            if module else report["discovery"])
                report["process"] = max(0.0, elapsed - measured)
                finished[module] = report
            if active:
                time.sleep(.025)
    finally:
        retire({proc: value[1] for proc, value in active.items()}, depth)


def parallel(jobs, timeout, complete):
    deadline = time.monotonic() + timeout
    cancelled = []
    # Defer interruption until each child has been registered for cleanup.
    signals = [signal.SIGINT, signal.SIGTERM]
    if os.name == "nt":
        signals.append(signal.SIGBREAK)
    old = {sig: signal.signal(sig, lambda *_: cancelled.append(True)) for sig in signals}
    try:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inventory = schedule(root, [""], 1, deadline, cancelled)[""]
            groups = inventory["groups"]
            heavy = {"test_update": 0, "test_bootstrap": 1, "test_external_review": 2}
            modules = sorted(groups, key=lambda m: heavy.get(m, 3))
            reports = schedule(root, modules, jobs, deadline, cancelled)
    finally:
        for sig, previous in old.items():
            signal.signal(sig, previous)
    if cancelled or time.monotonic() >= deadline:
        raise RuntimeError("Parallel suite cancelled or timed out")
    expected = [name for ids in groups.values() for name in ids]
    report = dict(rows=[row for r in reports.values() for row in r["rows"]],
                  count=sum(r["count"] for r in reports.values()),
                  success=all(complete(groups[m], r) and r["success"] for m, r in reports.items()),
                  process=inventory["process"] + sum(r["process"] for r in reports.values()),
                  overhead=sum(r["overhead"] for r in reports.values()))
    return expected, report, inventory["discovery"]


if __name__ == "__main__":
    worker(sys.argv[1], Path(sys.argv[2]))
