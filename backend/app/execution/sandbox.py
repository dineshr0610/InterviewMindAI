"""Platform launchers: run one command with OS limits and return a :class:`RunOutcome`.

* Windows  -> :mod:`app.execution.win_sandbox` (Job Object, plus AppContainer when requested)
* POSIX    -> ``setrlimit`` (address space, CPU, file size, process count), new session, and a network
              namespace via ``unshare -n`` when the kernel allows unprivileged user namespaces
* Docker   -> see :mod:`app.execution.docker_backend`

Every launcher receives an explicit, minimal environment. The API process environment (database URLs,
Supabase keys, Ollama settings ...) is never inherited.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional

from app.execution.win_sandbox import RunOutcome, SandboxSetupError

IS_WINDOWS = os.name == "nt"

# Isolation levels, strongest first. Reported per language by /api/coding/languages.
OS_ISOLATION = "os_sandbox"          # AppContainer (Windows) or container (Docker): no network, no host files
PROCESS_GUARDED = "process_guarded"  # resource limits + language-level guard (audit hook / SecurityManager / Node permissions)


def minimal_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env: Dict[str, str] = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
                           "LANG": "C.UTF-8"}
    if IS_WINDOWS:
        for key in ("SYSTEMROOT", "SystemRoot", "WINDIR", "LOCALAPPDATA"):
            if key in os.environ:
                env[key] = os.environ[key]
    else:
        env["PATH"] = "/usr/local/bin:/usr/bin:/bin"
    env.update(extra or {})
    return env


_base_lock = threading.Lock()
_base_dir: Optional[Path] = None


def runs_base_dir() -> Path:
    """Parent of every per-run workspace. On Windows it is granted (once, inherited) read/execute to the
    sandbox AppContainer so programs inside a container can read *only* their own workspace."""
    global _base_dir
    with _base_lock:
        if _base_dir is None:
            if IS_WINDOWS:
                root = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "InterviewMind" / "code-runs"
            else:
                root = Path(tempfile.gettempdir()) / "interviewmind-code-runs"
            root.mkdir(parents=True, exist_ok=True)
            if IS_WINDOWS:
                marker = root / ".appcontainer-granted"
                if not marker.exists():
                    from app.execution.win_sandbox import grant_directory

                    grant_directory(str(root), write=False)
                    marker.write_text("ok", encoding="utf-8")
            else:
                os.chmod(root, 0o700)
            _base_dir = root
        return _base_dir


def new_workspace() -> Path:
    return Path(tempfile.mkdtemp(prefix="run_", dir=str(runs_base_dir())))


def remove_workspace(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


def _posix_preexec(memory_mb: int, cpu_seconds: float, max_processes: int, file_size_mb: int):
    def apply() -> None:  # runs in the child between fork and exec
        import resource

        mem = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        cpu = max(1, int(cpu_seconds + 0.999))
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
        size = file_size_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_FSIZE, (size, size))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if hasattr(resource, "RLIMIT_NPROC"):
            resource.setrlimit(resource.RLIMIT_NPROC, (max_processes, max_processes))
        os.setsid()

    return apply


_unshare_ok: Optional[bool] = None


def _posix_can_unshare_net() -> bool:
    global _unshare_ok
    if _unshare_ok is None:
        exe = shutil.which("unshare")
        try:
            _unshare_ok = bool(exe) and subprocess.run([exe, "-rn", "true"], capture_output=True, timeout=5).returncode == 0
        except (OSError, subprocess.SubprocessError):
            _unshare_ok = False
    return _unshare_ok


def run_local(
    argv: List[str], *, cwd: Path, env: Dict[str, str], stdin: bytes, timeout_s: float, memory_mb: int,
    cpu_seconds: float, max_processes: int = 1, max_output_bytes: int = 1_000_000, os_isolation: bool = False,
) -> RunOutcome:
    """Run with the strongest isolation this host supports for the request. Raises SandboxSetupError when
    the requested isolation cannot be applied (the caller must then refuse to run the code)."""
    if IS_WINDOWS:
        from app.execution.win_sandbox import run_in_sandbox

        return run_in_sandbox(argv, cwd=str(cwd), env=env, stdin=stdin, timeout_s=timeout_s, memory_mb=memory_mb,
                              cpu_seconds=cpu_seconds, max_processes=max_processes,
                              max_output_bytes=max_output_bytes, appcontainer=os_isolation)
    if os_isolation:
        if not _posix_can_unshare_net():
            raise SandboxSetupError("network namespaces are unavailable; use the docker backend")
        argv = [shutil.which("unshare") or "unshare", "-rn"] + argv
    started = time.perf_counter()
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=str(cwd),
                            env=env, preexec_fn=_posix_preexec(memory_mb, cpu_seconds, max_processes + 1, 16))
    timed_out = False
    try:
        out, err = proc.communicate(stdin, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, 9)
        except OSError:
            proc.kill()
        out, err = proc.communicate()
    wall = (time.perf_counter() - started) * 1000
    code = None if timed_out else proc.returncode
    if code is not None and code < 0 and -code in (9, 24):  # SIGKILL / SIGXCPU from RLIMIT_CPU
        timed_out = True
    memory_hit = bool(err and (b"MemoryError" in err[-2000:] or b"std::bad_alloc" in err[-2000:]))
    return RunOutcome(code, out[:max_output_bytes], err[:max_output_bytes], timed_out, round(wall, 1), None, None,
                      memory_hit, len(out) > max_output_bytes)
