"""Single-file programs for remote execution providers (Judge0 and compatible APIs).

A remote provider receives exactly one source file and one stdin per test. The program is the same harness
used locally, assembled into one file per language:

* Python / SQL : the Python child program; the candidate code (or query) travels inside the stdin payload
* JavaScript   : prelude + candidate + runner (Node)
* TypeScript   : ambient declarations for Node globals + the JavaScript program (compiled by tsc)
* Java         : candidate imports hoisted, ``public final class Main`` harness + the candidate ``Solution``
* C / C++      : the generated harness with the candidate code included

What leaves the backend: the program text and the test *inputs*. Expected outputs, reference solutions,
candidate identity and any credentials are never sent.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Tuple

from app.execution import harness
from app.execution.types import encode_args_lines

_JAVA_IMPORT = re.compile(r"^\s*import\s+(static\s+)?[\w.]+(\.\*)?\s*;\s*$", re.M)
_JAVA_PACKAGE = re.compile(r"^\s*package\s+[\w.]+\s*;\s*$", re.M)
_TS_AMBIENT = "declare var require: any;\ndeclare var process: any;\ndeclare var Buffer: any;\n"


def java_single_file(source: str, sig: Dict[str, Any], driver: str = "") -> str:
    imports = [m.group(0).strip() for m in _JAVA_IMPORT.finditer(source)]
    body = _JAVA_IMPORT.sub("", _JAVA_PACKAGE.sub("", source))
    # Only Main may be public in a single-file program.
    body = re.sub(r"\bpublic\s+(final\s+|abstract\s+)?class\s+Solution\b", r"\1class Solution", body)
    main = harness.java_main(sig, driver)
    main_imports = [ln for ln in main.splitlines() if ln.startswith("import ")]
    main_body = "\n".join(ln for ln in main.splitlines() if not ln.startswith("import "))
    header = "\n".join(dict.fromkeys(main_imports + imports))
    return f"{header}\n{main_body}\n\n{body}\n"


def build(language: str, problem: Dict[str, Any], source: str) -> str:
    kind = problem.get("kind", "function")
    if kind == "stdio":
        from app.execution.mongo_child import STDIO_PY_CHILD

        return STDIO_PY_CHILD if language == "python" else source
    if language in ("python", "sql", "mongodb"):
        if kind == "sql":
            return "import sys, json, sqlite3, time\n" + harness.SQL_GUARD + harness.SQL_CHILD
        if kind == "mongo":
            from app.execution.mongo_child import MONGO_CHILD

            return MONGO_CHILD
        return harness.PYTHON_FUNCTION_CHILD
    sig = problem["signature"]
    drivers = problem.get("drivers") or {}
    if language == "javascript":
        return harness.js_program(source, sig, drivers.get("javascript") or "")
    if language == "typescript":
        # Type errors are not compile errors (same as the local Node type-stripping runtime); syntax errors are.
        program = harness.js_program(source, sig, drivers.get("typescript") or "")
        return "// @ts-nocheck\n" + program.replace('"use strict";\n', '"use strict";\n' + _TS_AMBIENT, 1)
    if language == "java":
        return java_single_file(source, sig, drivers.get("java") or "")
    if language == "cpp":
        return harness.cpp_program(source, sig)
    if language == "c":
        return harness.c_program(source, sig)
    raise ValueError(f"no single-file program for {language}")


COMPILER_OPTIONS = {"typescript": "--target ES2020 --lib ES2020", "cpp": "-std=c++17 -O2", "c": "-O2"}


def stdin_for(language: str, problem: Dict[str, Any], source: str, test_payloads: List[Any], nonce: str,
              per_query_seconds: float = 2.0) -> bytes:
    kind = problem.get("kind", "function")
    if language in ("python", "sql", "mongodb"):
        if kind == "sql":
            payload = {"nonce": nonce, "query": source, "schema": problem["sql"]["schema"], "tests": test_payloads,
                       "per_query_seconds": per_query_seconds}
        elif kind == "mongo":
            payload = {"nonce": nonce, "query": source, "tests": test_payloads}
        else:
            # Remote providers (Judge0 isolate) run without network, i.e. an OS-level sandbox.
            payload = {"nonce": nonce, "code": source, "function": problem["signature"]["function"], "tests": test_payloads,
                       "os_sandboxed": True}
            if (problem.get("drivers") or {}).get("python"):
                payload["driver"] = problem["drivers"]["python"]
        return json.dumps(payload).encode("utf-8")
    if language in ("javascript", "typescript"):
        return json.dumps({"nonce": nonce, "tests": test_payloads}).encode("utf-8")
    return encode_args_lines(problem["signature"], test_payloads, nonce)


def line_offset(language: str, problem: Dict[str, Any], source: str) -> Tuple[int, str]:
    """Lines of harness before the candidate code (to map compiler line numbers back), and a label."""
    program = build(language, problem, source)
    if language in ("python", "sql", "mongodb", "bash") or source not in program:
        return 0, "solution"
    return program.split(source, 1)[0].count("\n"), "solution"
