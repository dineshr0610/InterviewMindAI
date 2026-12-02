"""Language adapters.

Each adapter turns (problem, candidate source, test arguments) into a workspace with files, an optional
compile step and a run step, and says which isolation it needs. Adapters never see expected outputs.

A language is offered to candidates only if its toolchain is installed **and** a probe program compiled and
ran through the real sandbox on this host (see :mod:`app.execution.engine`). Nothing is advertised on the
basis of configuration alone.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from app.execution import harness
from app.execution.sandbox import IS_WINDOWS, minimal_env
from app.execution.types import camel, encode_args_lines, uses_json


class SourceRejected(ValueError):
    """The source was refused before compilation (size, forbidden preprocessor directives ...)."""


@dataclass
class Step:
    argv: List[str]
    stdin: bytes = b""
    env: Dict[str, str] = field(default_factory=dict)
    timeout_s: float = 10.0
    memory_mb: int = 256
    cpu_seconds: float = 10.0
    max_processes: int = 1
    os_isolation: bool = False


@dataclass
class Prepared:
    compile: Optional[Step]
    run: Callable[[List[Any], str], Step]   # (test args, nonce) -> run step
    workspace: str                         # run directory (also stripped from compiler messages)
    script_name: Optional[str] = None      # interpreted languages: file whose syntax errors are reported
    line_offset: int = 0                   # lines of harness code before the candidate's first line


# ----------------------------------------------------------------------------- toolchains

def _which(*names: str) -> Optional[str]:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def _java_home_tool(tool: str) -> Optional[str]:
    home = os.environ.get("JAVA_HOME")
    if home:
        exe = Path(home) / "bin" / (tool + (".exe" if IS_WINDOWS else ""))
        if exe.exists():
            return str(exe)
    found = _which(tool)
    if found and IS_WINDOWS and "Oracle\\Java\\javapath" in found:
        # The javapath shim re-launches the real JVM as a child process; resolve the real binary instead.
        real = _which(tool)
        return real
    return found


def sandbox_python() -> tuple[str, bool]:
    """(python executable, can it run inside the OS sandbox?).

    ``CODE_SANDBOX_PYTHON`` may point to a Python runtime that the AppContainer can read (created by
    ``scripts/setup_code_sandbox.py``); the default per-user install under AppData cannot be read from
    inside an AppContainer, so it runs with process-level guards only.
    """
    configured = os.environ.get("CODE_SANDBOX_PYTHON", "").strip()
    if configured and Path(configured).exists():
        return configured, True
    if IS_WINDOWS:
        default = Path(os.environ.get("LOCALAPPDATA", "")) / "InterviewMind" / "sandbox-python" / "python.exe"
        if default.exists():
            return str(default), True
    return sys.executable, not IS_WINDOWS and False


DATA_LIBRARIES = ("numpy", "pandas")


def data_libs_path(python: str) -> Optional[str]:
    """site-packages that hold numpy/pandas for the given sandbox interpreter (None if absent)."""
    if python == sys.executable:
        import importlib.util

        spec = importlib.util.find_spec("numpy")
        return str(Path(spec.origin).parent.parent) if spec and spec.origin else None
    candidate = Path(python).parent / "Lib" / "site-packages"
    return str(candidate) if (candidate / "numpy").exists() and (candidate / "pandas").exists() else None


def toolchains() -> Dict[str, Optional[str]]:
    gcc = _which("gcc")
    gpp = _which("g++")
    return {
        "python": sys.executable,
        "node": _which("node"),
        "java": _java_home_tool("java"),
        "javac": _java_home_tool("javac"),
        "gcc": gcc,
        "g++": gpp,
    }


# ----------------------------------------------------------------------------- source checks

MAX_SOURCE_CHARS = int(os.environ.get("CODE_EXECUTION_MAX_SOURCE_CHARS", "30000"))

C_HEADERS = {
    "assert.h", "ctype.h", "float.h", "inttypes.h", "limits.h", "math.h", "stdbool.h", "stddef.h", "stdint.h",
    "stdio.h", "stdlib.h", "string.h", "time.h", "errno.h",
}
CPP_HEADERS = C_HEADERS | {
    "algorithm", "array", "bitset", "cassert", "cctype", "cfloat", "climits", "cmath", "cstdint", "cstdio",
    "cstdlib", "cstring", "deque", "functional", "iomanip", "iostream", "iterator", "limits", "list", "map",
    "memory", "numeric", "queue", "set", "sstream", "stack", "string", "tuple", "unordered_map",
    "unordered_set", "utility", "vector", "bits/stdc++.h", "initializer_list", "random", "chrono", "regex",
    "optional", "type_traits",
}
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_LINE_COMMENT = re.compile(r"//[^\n]*")
_DIRECTIVE = re.compile(r"^\s*(?:#|%:|\?\?=)\s*([A-Za-z_]+)(.*)$")
_ANGLE = re.compile(r"^\s*<([A-Za-z0-9_./+]+)>\s*$")


def check_c_family_source(source: str, allowed_headers: set) -> None:
    """Refuse preprocessor directives that could read host files at compile time (``#include "/x/.env"``,
    computed includes, ``#import``, ``#include_next``, ``#embed``) or change the toolchain."""
    text = source.replace("\\\r\n", "").replace("\\\n", "")  # line continuations
    text = _BLOCK_COMMENT.sub(" ", text)
    text = _LINE_COMMENT.sub("", text)
    for raw in text.splitlines():
        m = _DIRECTIVE.match(raw)
        if not m:
            continue
        name, rest = m.group(1), m.group(2)
        if name in ("include", "include_next", "import", "embed", "line"):
            if name != "include":
                raise SourceRejected(f"#{name} is not allowed")
            angle = _ANGLE.match(rest)
            if not angle or angle.group(1) not in allowed_headers:
                raise SourceRejected(f"#include{rest.strip() and ' ' + rest.strip()} is not allowed; "
                                     "use standard library headers in angle brackets only")
        elif name == "pragma":
            if not re.match(r"^\s*(once|GCC\s+optimize|GCC\s+target)\b", rest):
                raise SourceRejected("only '#pragma once', '#pragma GCC optimize' and '#pragma GCC target' are allowed")


def check_source(language: str, source: str) -> None:
    if not isinstance(source, str) or not source.strip():
        raise SourceRejected("The source code is empty.")
    if len(source) > MAX_SOURCE_CHARS:
        raise SourceRejected(f"The source code exceeds {MAX_SOURCE_CHARS} characters.")
    if "\x00" in source:
        raise SourceRejected("The source code contains a NUL byte.")
    if language == "c":
        check_c_family_source(source, C_HEADERS)
    elif language == "cpp":
        check_c_family_source(source, CPP_HEADERS)


# ----------------------------------------------------------------------------- adapters

@dataclass(frozen=True)
class LanguageSpec:
    id: str
    name: str
    monaco: str
    version_label: str
    kinds: tuple  # problem kinds supported: "function", "sql"
    startup_seconds: float
    prepare: Callable[..., Prepared]
    supports_signature: Callable[[Dict[str, Any]], bool]

    def supports(self, problem: Dict[str, Any]) -> bool:
        if problem.get("kind", "function") not in self.kinds:
            return False
        if problem.get("kind", "function") in ("sql", "mongo", "stdio"):
            return True
        return self.supports_signature(problem["signature"])


def _limits(problem: Dict[str, Any], n_tests: int, startup: float, cap: float) -> tuple[float, int]:
    per_test = max(0.05, int(problem.get("time_limit_ms") or 2000) / 1000)
    timeout = min(cap, startup + per_test * max(1, n_tests))
    memory = int(problem.get("memory_limit_mb") or 256)
    return timeout, memory


RUN_CAP_SECONDS = float(os.environ.get("CODE_EXECUTION_TIMEOUT_SECONDS", "20"))


def _prepare_python(ws: Path, source: str, problem: Dict[str, Any], tools: Dict[str, Any]) -> Prepared:
    python, in_container = sandbox_python()
    kind = problem.get("kind")
    if kind == "sql":
        child = "import sys, json, sqlite3, time\n" + harness.SQL_GUARD + harness.SQL_CHILD
    elif kind == "mongo":
        from app.execution.mongo_child import MONGO_CHILD

        child = MONGO_CHILD
    else:
        child = harness.PYTHON_FUNCTION_CHILD
    (ws / "child.py").write_text(child, encoding="utf-8")

    def run(tests: List[Any], nonce: str) -> Step:
        # numpy/pandas imports take a few seconds inside the sandbox: budget them as start-up time.
        startup = 6.0 if problem.get("runtime_requirements") else 1.0
        timeout, memory = _limits(problem, len(tests), startup, RUN_CAP_SECONDS + (6.0 if startup > 1 else 0))
        if problem.get("runtime_requirements"):
            memory = max(memory, 512)
        if kind == "sql":
            payload = {"nonce": nonce, "query": source, "schema": problem["sql"]["schema"], "tests": tests,
                       "per_query_seconds": max(0.2, int(problem.get("time_limit_ms") or 2000) / 1000)}
        elif kind == "mongo":
            payload = {"nonce": nonce, "query": source, "tests": tests}
        else:
            payload = {"nonce": nonce, "code": source, "function": problem["signature"]["function"], "tests": tests,
                       "os_sandboxed": bool(in_container)}
            driver = (problem.get("drivers") or {}).get("python")
            if driver:
                payload["driver"] = driver
            requirements = list(problem.get("runtime_requirements") or [])
            if requirements:
                payload["extra_modules"] = requirements
                payload["extra_path"] = data_libs_path(python)
        return Step([python, "-I", "-S", "-B", str(ws / "child.py")], stdin=json.dumps(payload).encode("utf-8"),
                    env=minimal_env(), timeout_s=timeout, memory_mb=memory + 64, cpu_seconds=timeout,
                    max_processes=1, os_isolation=in_container)

    return Prepared(None, run, str(ws))


def _node_flags(ws: Path) -> List[str]:
    flags = ["--preserve-symlinks-main", "--disable-proto=throw", "--no-warnings", "--stack-size=8000",
             "--experimental-permission", f"--allow-fs-read={ws}{os.sep}*"]
    return flags


def _prepare_js(ws: Path, source: str, problem: Dict[str, Any], tools: Dict[str, Any], typescript: bool = False) -> Prepared:
    name = "main.ts" if typescript else "main.js"
    driver = (problem.get("drivers") or {}).get("typescript" if typescript else "javascript") or ""
    program = harness.js_program(source, problem["signature"], driver)
    (ws / name).write_text(program, encoding="utf-8")
    offset = program.split(source, 1)[0].count("\n") if source in program else 0

    def run(tests: List[Any], nonce: str) -> Step:
        timeout, memory = _limits(problem, len(tests), 1.0, RUN_CAP_SECONDS)
        flags = _node_flags(ws) + (["--experimental-strip-types"] if typescript else [])
        return Step([tools["node"], f"--max-old-space-size={memory}", *flags, str(ws / name)],
                    stdin=json.dumps({"nonce": nonce, "tests": tests}).encode("utf-8"), env=minimal_env(),
                    timeout_s=timeout, memory_mb=memory + 192, cpu_seconds=timeout, max_processes=1,
                    os_isolation=True)

    return Prepared(None, run, str(ws), script_name=name, line_offset=offset)


def _prepare_java(ws: Path, source: str, problem: Dict[str, Any], tools: Dict[str, Any]) -> Prepared:
    sig = problem["signature"]
    (ws / "Solution.java").write_text(source, encoding="utf-8")
    (ws / "Main.java").write_text(harness.java_main(sig, (problem.get("drivers") or {}).get("java") or ""),
                                  encoding="utf-8")
    (ws / "sandbox.policy").write_text(harness.JAVA_POLICY, encoding="utf-8")
    classes = ws / "classes"
    classes.mkdir()
    compile_step = Step([tools["javac"], "-encoding", "UTF-8", "-proc:none", "-nowarn", "-J-Xmx512m", "-d", str(classes),
                         str(ws / "Main.java"), str(ws / "Solution.java")],
                        env=minimal_env({"TEMP": str(ws), "TMP": str(ws)}), timeout_s=40, memory_mb=1400,
                        cpu_seconds=60, max_processes=4, os_isolation=False)

    def run(tests: List[Any], nonce: str) -> Step:
        timeout, memory = _limits(problem, len(tests), 2.0, RUN_CAP_SECONDS)
        argv = [tools["java"], f"-Xmx{memory}m", "-Xss64m", "-XX:+UseSerialGC", "-XX:TieredStopAtLevel=1",
                "-XX:-UsePerfData", "-Xshare:auto", "-Djava.security.manager",
                f"-Djava.security.policy=={ws / 'sandbox.policy'}", "-Dfile.encoding=UTF-8", "-cp", str(classes), "Main"]
        return Step(argv, stdin=encode_args_lines(sig, tests, nonce), env=minimal_env(), timeout_s=timeout,
                    memory_mb=memory + 384, cpu_seconds=timeout * 2, max_processes=1, os_isolation=True)

    return Prepared(compile_step, run, str(ws))


def _native_env(compiler: str, ws: Path) -> Dict[str, str]:
    bin_dir = str(Path(compiler).parent)
    extra = {"TEMP": str(ws), "TMP": str(ws)}
    if IS_WINDOWS:
        extra["PATH"] = bin_dir + ";" + os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32")
    else:
        extra["PATH"] = bin_dir + ":/usr/bin:/bin"
    return minimal_env(extra)


def _prepare_native(ws: Path, source: str, problem: Dict[str, Any], tools: Dict[str, Any], cpp: bool) -> Prepared:
    sig = problem["signature"]
    check_source("cpp" if cpp else "c", source)
    main = ws / ("main.cpp" if cpp else "main.c")
    main.write_text((harness.cpp_program if cpp else harness.c_program)(source, sig), encoding="utf-8")
    exe = ws / ("prog.exe" if IS_WINDOWS else "prog")
    compiler = tools["g++"] if cpp else tools["gcc"]
    argv = [compiler, "-std=gnu++1z" if cpp else "-std=gnu11", "-O2", "-pipe", "-fmax-errors=20", "-o", str(exe), str(main)]
    if IS_WINDOWS:
        # Static, relocatable image: the AppContainer loader enforces ASLR and cannot read MinGW's DLLs.
        argv[1:1] = ["-static", "-Wl,--dynamicbase,--nxcompat,--export-all-symbols"]
    if not cpp:
        argv.append("-lm")
    compile_step = Step(argv, env=_native_env(compiler, ws), timeout_s=40, memory_mb=1024, cpu_seconds=60,
                        max_processes=8, os_isolation=False)

    def run(tests: List[Any], nonce: str) -> Step:
        timeout, memory = _limits(problem, len(tests), 0.5, RUN_CAP_SECONDS)
        return Step([str(exe)], stdin=encode_args_lines(sig, tests, nonce), env=minimal_env(), timeout_s=timeout,
                    memory_mb=memory, cpu_seconds=timeout, max_processes=1, os_isolation=True)

    return Prepared(compile_step, run, str(ws))


def _no_json(sig: Dict[str, Any]) -> bool:
    return not uses_json(sig)


LANGUAGES: Dict[str, LanguageSpec] = {
    "python": LanguageSpec("python", "Python", "python", "Python 3", ("function", "stdio"), 1.0, _prepare_python,
                           lambda sig: True),
    "javascript": LanguageSpec("javascript", "JavaScript", "javascript", "Node.js", ("function",), 1.0,
                               lambda ws, s, p, t: _prepare_js(ws, s, p, t, False), lambda sig: True),
    "typescript": LanguageSpec("typescript", "TypeScript", "typescript", "Node.js (type stripping)", ("function",), 1.0,
                               lambda ws, s, p, t: _prepare_js(ws, s, p, t, True), lambda sig: True),
    "java": LanguageSpec("java", "Java", "java", "Java 17", ("function",), 2.0, _prepare_java, _no_json),
    "cpp": LanguageSpec("cpp", "C++", "cpp", "C++17 (GCC; partial on GCC < 7)", ("function",), 0.5,
                        lambda ws, s, p, t: _prepare_native(ws, s, p, t, True), _no_json),
    "c": LanguageSpec("c", "C", "c", "C11 (GCC)", ("function",), 0.5,
                      lambda ws, s, p, t: _prepare_native(ws, s, p, t, False), harness.c_signature_supported),
    # SQL problems are executed by the Python child against an in-memory SQLite database.
    "sql": LanguageSpec("sql", "SQL (SQLite)", "sql", "SQLite 3", ("sql",), 1.0, _prepare_python, lambda sig: False),
    # MongoDB query problems: JSON find/aggregate documents evaluated by the sandboxed query engine.
    "mongodb": LanguageSpec("mongodb", "MongoDB query (JSON)", "json", "MongoDB query subset", ("mongo",), 1.0,
                            _prepare_python, lambda sig: False),
    # Bash scripts (stdio problems). No OS sandbox for Bash exists on Windows hosts, so it is offered only
    # through a remote provider (CODE_EXECUTION_ROUTES=bash=judge0).
    "bash": LanguageSpec("bash", "Bash", "shell", "Bash 5", ("stdio",), 0.5, None, lambda sig: False),
}

REQUIRED_TOOLS = {
    "python": ["python"], "sql": ["python"], "mongodb": ["python"], "bash": ["bash_os_sandbox"], "javascript": ["node"], "typescript": ["node"],
    "java": ["java", "javac"], "cpp": ["g++"], "c": ["gcc"],
}


def function_name_for(language: str, sig: Dict[str, Any]) -> str:
    return camel(sig["function"]) if language in ("javascript", "typescript", "java") else sig["function"]


def starter_for(language: str, problem: Dict[str, Any]) -> str:
    override = (problem.get("starter_overrides") or {}).get(language)
    if override:  # e.g. debugging exercises ship the buggy code to fix
        return override
    if problem.get("kind") == "sql":
        return harness.sql_starter(problem)
    if problem.get("kind") == "mongo":
        return ('{\n  "collection": "COLLECTION_NAME",\n  "find": {},\n  "sort": {}\n}\n'
                if not problem.get("starter_hint") else problem["starter_hint"])
    if problem.get("kind") == "stdio":
        if language == "bash":
            return "#!/usr/bin/env bash\n# Read from standard input and print the result to standard output.\nwhile IFS= read -r line; do\n  :\ndone\n"
        return "import sys\n\n\ndef main() -> None:\n    data = sys.stdin.read()\n    # Print the result to standard output\n\n\nmain()\n"
    return harness.starter_code(language, problem["signature"])
