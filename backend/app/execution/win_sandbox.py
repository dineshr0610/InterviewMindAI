"""Windows process isolation for untrusted code: AppContainer + Job Object.

* **AppContainer** (the sandbox used by Edge/Chromium renderers): the child runs with a token that has no
  network capabilities and is denied access to every file/registry key whose ACL does not explicitly grant
  the container SID or ``ALL APPLICATION PACKAGES``. User files (the repository, ``backend/.env``, the user
  profile) are therefore unreadable, and outbound/inbound network is blocked by the OS.
* **Job Object**: committed-memory cap, CPU-time cap, active-process cap and kill-on-close, so the whole
  process tree dies when the run ends. The process is created *suspended* and only resumed after it is
  inside the job, so it never executes an instruction outside its limits.

Only the per-run working directory is granted to the container SID. The executable must be readable by
AppContainers (a statically linked binary in that directory, or a runtime under ``Program Files``).

A per-user AppContainer profile named ``InterviewMind.CodeSandbox`` is registered on first use (Windows
requires it for process creation). Remove it with
``python -c "import ctypes; ctypes.WinDLL('userenv').DeleteAppContainerProfile('InterviewMind.CodeSandbox')"``.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from typing import Dict, List, Optional

CONTAINER_NAME = "InterviewMind.CodeSandbox"

if os.name == "nt":
    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _adv = ctypes.WinDLL("advapi32", use_last_error=True)
    _userenv = ctypes.WinDLL("userenv", use_last_error=True)
    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.CreateProcessW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
                                    wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
                                    ctypes.c_void_p, ctypes.c_void_p]
    _k32.UpdateProcThreadAttribute.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_size_t, ctypes.c_void_p,
                                               ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p]
    _k32.InitializeProcThreadAttributeList.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
                                                       ctypes.POINTER(ctypes.c_size_t)]
    _k32.DeleteProcThreadAttributeList.argtypes = [ctypes.c_void_p]
    _k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                              ctypes.c_void_p]
    _k32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_char_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                               ctypes.c_void_p]
    _k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _k32.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                               ctypes.c_void_p]
    _k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    _k32.WaitForSingleObject.restype = wintypes.DWORD
    _k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    _k32.ResumeThread.argtypes = [wintypes.HANDLE]
    _k32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k32.SetHandleInformation.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD]
    _userenv.DeriveAppContainerSidFromAppContainerName.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    _userenv.DeriveAppContainerSidFromAppContainerName.restype = ctypes.c_long
    _adv.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
    _userenv.CreateAppContainerProfile.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                                   ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p)]
    _userenv.CreateAppContainerProfile.restype = ctypes.c_long

_HRESULT_ALREADY_EXISTS = ctypes.c_long(0x800700B7).value


class _SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", wintypes.LPVOID),
                ("bInheritHandle", wintypes.BOOL)]


class _STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD), ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE),
    ]


class _STARTUPINFOEXW(ctypes.Structure):
    _fields_ = [("StartupInfo", _STARTUPINFOW), ("lpAttributeList", ctypes.c_void_p)]


class _PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE), ("dwProcessId", wintypes.DWORD),
                ("dwThreadId", wintypes.DWORD)]


class _SECURITY_CAPABILITIES(ctypes.Structure):
    _fields_ = [("AppContainerSid", ctypes.c_void_p), ("Capabilities", ctypes.c_void_p),
                ("CapabilityCount", wintypes.DWORD), ("Reserved", wintypes.DWORD)]


class _IO_COUNTERS(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class _BASIC_LIMITS(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD),
    ]


class _EXTENDED_LIMITS(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _BASIC_LIMITS), ("IoInfo", _IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class _BASIC_ACCOUNTING(ctypes.Structure):
    _fields_ = [
        ("TotalUserTime", ctypes.c_longlong), ("TotalKernelTime", ctypes.c_longlong),
        ("ThisPeriodTotalUserTime", ctypes.c_longlong), ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
        ("TotalPageFaultCount", wintypes.DWORD), ("TotalProcesses", wintypes.DWORD),
        ("ActiveProcesses", wintypes.DWORD), ("TotalTerminatedProcesses", wintypes.DWORD),
    ]


_JOB_LIMIT_JOB_TIME = 0x4
_JOB_LIMIT_ACTIVE_PROCESS = 0x8
_JOB_LIMIT_JOB_MEMORY = 0x200
_JOB_LIMIT_DIE_ON_UNHANDLED_EXCEPTION = 0x400
_JOB_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
_EXTENDED_STARTUPINFO_PRESENT = 0x00080000
_CREATE_SUSPENDED = 0x4
_CREATE_NO_WINDOW = 0x08000000
_CREATE_UNICODE_ENVIRONMENT = 0x400
_STARTF_USESTDHANDLES = 0x100
_PROC_THREAD_ATTRIBUTE_HANDLE_LIST = 0x20002
_PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES = 0x20009
_HANDLE_FLAG_INHERIT = 0x1
_WAIT_TIMEOUT = 0x102
_KILLED_EXIT_CODE = 137
# Exit codes Windows uses when a commit fails because of the job memory limit.
_MEMORY_EXIT_CODES = {0xC0000017, 0xC0000044, 0xC000012D, 1816}


class SandboxSetupError(OSError):
    """The OS sandbox could not be applied; the code must not be executed."""


class Job:
    """Job Object with memory, CPU-time and process-count limits; everything in it dies on close."""

    def __init__(self, memory_mb: int, cpu_seconds: float, max_processes: int) -> None:
        self.handle = _k32.CreateJobObjectW(None, None)
        if not self.handle:
            raise SandboxSetupError("CreateJobObject failed")
        info = _EXTENDED_LIMITS()
        info.BasicLimitInformation.LimitFlags = (
            _JOB_LIMIT_ACTIVE_PROCESS | _JOB_LIMIT_JOB_MEMORY | _JOB_LIMIT_JOB_TIME
            | _JOB_LIMIT_DIE_ON_UNHANDLED_EXCEPTION | _JOB_LIMIT_KILL_ON_JOB_CLOSE
        )
        info.BasicLimitInformation.ActiveProcessLimit = max_processes
        info.BasicLimitInformation.PerJobUserTimeLimit = int(cpu_seconds * 10_000_000)  # 100 ns units
        info.JobMemoryLimit = memory_mb * 1024 * 1024
        if not _k32.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            self.close()
            raise SandboxSetupError("SetInformationJobObject failed")

    def assign(self, process_handle) -> None:
        if not _k32.AssignProcessToJobObject(self.handle, process_handle):
            raise SandboxSetupError("AssignProcessToJobObject failed")

    def peak_memory_bytes(self) -> Optional[int]:
        info = _EXTENDED_LIMITS()
        if _k32.QueryInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info), None):
            return int(info.PeakJobMemoryUsed)
        return None

    def cpu_seconds(self) -> Optional[float]:
        info = _BASIC_ACCOUNTING()
        if _k32.QueryInformationJobObject(self.handle, 1, ctypes.byref(info), ctypes.sizeof(info), None):
            return round((info.TotalUserTime + info.TotalKernelTime) / 10_000_000, 3)
        return None

    def terminate(self) -> None:
        if self.handle:
            _k32.TerminateJobObject(self.handle, _KILLED_EXIT_CODE)

    def close(self) -> None:
        if self.handle:
            _k32.CloseHandle(self.handle)
            self.handle = None


_sid_lock = threading.Lock()
_sid_cache: Optional[tuple] = None  # (PSID pointer, string SID)


def container_sid() -> tuple:
    """(PSID, 'S-1-15-2-...') of the sandbox container.

    The per-user AppContainer profile is registered on first use (``CreateAppContainerProfile``; no admin
    rights needed, removable with ``DeleteAppContainerProfile``) because process creation requires it.
    """
    global _sid_cache
    with _sid_lock:
        if _sid_cache is None:
            psid = ctypes.c_void_p()
            hr = _userenv.CreateAppContainerProfile(CONTAINER_NAME, "InterviewMind code sandbox",
                                                    "Runs untrusted interview code without network or file access",
                                                    None, 0, ctypes.byref(psid))
            if hr == _HRESULT_ALREADY_EXISTS:
                hr = _userenv.DeriveAppContainerSidFromAppContainerName(CONTAINER_NAME, ctypes.byref(psid))
            if hr != 0:
                raise SandboxSetupError(f"DeriveAppContainerSidFromAppContainerName failed (0x{hr & 0xFFFFFFFF:08x})")
            sid_str = wintypes.LPWSTR()
            if not _adv.ConvertSidToStringSidW(psid, ctypes.byref(sid_str)):
                raise SandboxSetupError("ConvertSidToStringSid failed")
            _sid_cache = (psid, sid_str.value)
        return _sid_cache


def grant_directory(path: str, write: bool = False) -> None:
    """Grant the container SID access to one directory tree that this process created."""
    _, sid = container_sid()
    rights = "(OI)(CI)M" if write else "(OI)(CI)RX"
    result = subprocess.run(["icacls", path, "/grant", f"*{sid}:{rights}", "/Q"], capture_output=True,
                            creationflags=_CREATE_NO_WINDOW, timeout=30)
    if result.returncode != 0:
        raise SandboxSetupError("Could not grant the sandbox access to its working directory")


def _env_block(env: Dict[str, str]):
    text = "".join(f"{k}={v}\0" for k, v in sorted(env.items())) + "\0"
    return ctypes.create_unicode_buffer(text, len(text))


def _pipe():
    r, w = wintypes.HANDLE(), wintypes.HANDLE()
    sa = _SECURITY_ATTRIBUTES(ctypes.sizeof(_SECURITY_ATTRIBUTES), None, True)
    if not _k32.CreatePipe(ctypes.byref(r), ctypes.byref(w), ctypes.byref(sa), 0):
        raise SandboxSetupError("CreatePipe failed")
    return r, w


@dataclass
class RunOutcome:
    exit_code: Optional[int]
    stdout: bytes
    stderr: bytes
    timed_out: bool
    wall_ms: float
    cpu_seconds: Optional[float]
    peak_memory_bytes: Optional[int]
    memory_limit_hit: bool
    output_truncated: bool


def run_in_sandbox(
    argv: List[str], *, cwd: str, env: Dict[str, str], stdin: bytes, timeout_s: float, memory_mb: int,
    cpu_seconds: float, max_processes: int, max_output_bytes: int, appcontainer: bool,
) -> RunOutcome:
    """Run ``argv`` (created suspended) inside a Job and, optionally, an AppContainer; then resume it."""
    job = Job(memory_mb, cpu_seconds, max_processes)
    handles: list = []
    attr_buf = None
    pi = _PROCESS_INFORMATION()
    try:
        in_r, in_w = _pipe()
        out_r, out_w = _pipe()
        err_r, err_w = _pipe()
        handles += [in_r, in_w, out_r, out_w, err_r, err_w]
        for parent_end in (in_w, out_r, err_r):
            _k32.SetHandleInformation(parent_end, _HANDLE_FLAG_INHERIT, 0)

        siex = _STARTUPINFOEXW()
        siex.StartupInfo.cb = ctypes.sizeof(_STARTUPINFOEXW)
        siex.StartupInfo.dwFlags = _STARTF_USESTDHANDLES
        siex.StartupInfo.hStdInput, siex.StartupInfo.hStdOutput, siex.StartupInfo.hStdError = in_r, out_w, err_w

        n_attrs = 2 if appcontainer else 1
        size = ctypes.c_size_t()
        _k32.InitializeProcThreadAttributeList(None, n_attrs, 0, ctypes.byref(size))
        attr_buf = ctypes.create_string_buffer(size.value)
        if not _k32.InitializeProcThreadAttributeList(attr_buf, n_attrs, 0, ctypes.byref(size)):
            raise SandboxSetupError("InitializeProcThreadAttributeList failed")
        inherit = (wintypes.HANDLE * 3)(in_r, out_w, err_w)  # only the three std handles are inherited
        if not _k32.UpdateProcThreadAttribute(attr_buf, 0, _PROC_THREAD_ATTRIBUTE_HANDLE_LIST, inherit,
                                              ctypes.sizeof(inherit), None, None):
            raise SandboxSetupError("UpdateProcThreadAttribute(handle list) failed")
        caps = None
        if appcontainer:
            psid, _ = container_sid()
            caps = _SECURITY_CAPABILITIES(psid, None, 0, 0)  # zero capabilities: no network access at all
            if not _k32.UpdateProcThreadAttribute(attr_buf, 0, _PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES,
                                                  ctypes.byref(caps), ctypes.sizeof(caps), None, None):
                raise SandboxSetupError("UpdateProcThreadAttribute(security capabilities) failed")
        siex.lpAttributeList = ctypes.cast(attr_buf, ctypes.c_void_p)

        cmdline = ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
        env_block = _env_block(env)
        flags = _EXTENDED_STARTUPINFO_PRESENT | _CREATE_SUSPENDED | _CREATE_NO_WINDOW | _CREATE_UNICODE_ENVIRONMENT
        if not _k32.CreateProcessW(argv[0], cmdline, None, None, True, flags, env_block, cwd,
                                   ctypes.byref(siex), ctypes.byref(pi)):
            raise SandboxSetupError(f"CreateProcess failed (error {ctypes.get_last_error()})")
        try:
            job.assign(pi.hProcess)
        except SandboxSetupError:
            _k32.TerminateProcess(pi.hProcess, 1)
            raise
        for child_end in (in_r, out_w, err_w):  # close our copies so EOF propagates
            _k32.CloseHandle(child_end)
            handles.remove(child_end)

        out_chunks: List[bytes] = []
        err_chunks: List[bytes] = []
        truncated = {"flag": False}

        def reader(handle, sink: List[bytes]) -> None:
            buf = ctypes.create_string_buffer(65536)
            n = wintypes.DWORD()
            total = 0
            while _k32.ReadFile(handle, buf, 65536, ctypes.byref(n), None) and n.value:
                if total < max_output_bytes:
                    sink.append(buf.raw[: min(n.value, max_output_bytes - total)])
                if total + n.value > max_output_bytes:
                    truncated["flag"] = True
                total += n.value

        def writer() -> None:
            n = wintypes.DWORD()
            offset = 0
            while offset < len(stdin):
                chunk = stdin[offset: offset + 65536]
                if not _k32.WriteFile(in_w, chunk, len(chunk), ctypes.byref(n), None):
                    break
                offset += n.value
            _k32.CloseHandle(in_w)

        handles.remove(in_w)  # the writer thread owns and closes it
        threads = [threading.Thread(target=reader, args=(out_r, out_chunks), daemon=True),
                   threading.Thread(target=reader, args=(err_r, err_chunks), daemon=True),
                   threading.Thread(target=writer, daemon=True)]
        started = time.perf_counter()
        _k32.ResumeThread(pi.hThread)
        for t in threads:
            t.start()
        wait = _k32.WaitForSingleObject(pi.hProcess, int(timeout_s * 1000))
        timed_out = wait == _WAIT_TIMEOUT
        wall_ms = (time.perf_counter() - started) * 1000
        job.terminate()  # kill the process (if still running) and any surviving descendants
        _k32.WaitForSingleObject(pi.hProcess, 5000)
        for t in threads:
            t.join(timeout=5)
        code = wintypes.DWORD()
        _k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(code))
        exit_code = None if timed_out else int(code.value)
        peak = job.peak_memory_bytes()
        cpu = job.cpu_seconds()
        if not timed_out and exit_code == _KILLED_EXIT_CODE and cpu is not None and cpu >= cpu_seconds * 0.95:
            timed_out = True  # the job CPU-time limit fired
        memory_hit = exit_code in _MEMORY_EXIT_CODES or bool(peak and peak >= memory_mb * 1024 * 1024 * 0.98)
        return RunOutcome(exit_code, b"".join(out_chunks), b"".join(err_chunks), timed_out, round(wall_ms, 1),
                          cpu, peak, memory_hit, truncated["flag"])
    finally:
        for h in handles:
            _k32.CloseHandle(h)
        if pi.hThread:
            _k32.CloseHandle(pi.hThread)
        if pi.hProcess:
            _k32.CloseHandle(pi.hProcess)
        if attr_buf is not None:
            _k32.DeleteProcThreadAttributeList(attr_buf)
        job.close()
