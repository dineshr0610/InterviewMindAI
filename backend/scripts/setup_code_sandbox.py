"""Prepare the Windows code sandbox so Python and SQL submissions also run inside the AppContainer.

    python scripts/setup_code_sandbox.py           # copy the runtime, grant the sandbox read access, verify
    python scripts/setup_code_sandbox.py --check   # only report the current language status

Why: the AppContainer (no network, no access to the repository, .env or the user profile) can only read
files whose ACL grants it access. The normal per-user Python install under %LOCALAPPDATA%\\Programs is not
readable from inside it, so without this step Python/SQL run with process-level guards only (Job Object +
audit hook). This script copies the interpreter and the standard library (no site-packages) to
%LOCALAPPDATA%\\InterviewMind\\sandbox-python and grants the sandbox SID read/execute on that copy only.
Nothing outside that folder and the code-run workspace folder is changed. Delete the folder to undo.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

SKIP_LIB = {"site-packages", "test", "tests", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3",
            "venv", "pydoc_data", "__pycache__"}


def copy_runtime(dest: Path) -> None:
    base = Path(sys.base_prefix)
    dest.mkdir(parents=True, exist_ok=True)
    for item in base.iterdir():
        if item.is_file() and item.suffix.lower() in (".exe", ".dll") and item.name.lower() in (
                "python.exe", "python3.dll", f"python{sys.version_info.major}{sys.version_info.minor}.dll",
                "vcruntime140.dll", "vcruntime140_1.dll"):
            shutil.copy2(item, dest / item.name)
    if (base / "DLLs").exists():
        shutil.copytree(base / "DLLs", dest / "DLLs", dirs_exist_ok=True)

    def ignore(directory, names):
        return [n for n in names if n in SKIP_LIB]

    shutil.copytree(base / "Lib", dest / "Lib", ignore=ignore, dirs_exist_ok=True)


DATA_PACKAGES = ("numpy", "numpy.libs", "pandas", "pandas.libs", "dateutil", "pytz", "tzdata", "six.py")


def copy_data_libs(dest: Path) -> None:
    import importlib.util

    site = Path(importlib.util.find_spec("numpy").origin).parent.parent
    target = dest / "Lib" / "site-packages"
    target.mkdir(parents=True, exist_ok=True)
    for name in DATA_PACKAGES:
        src = site / name
        if src.is_dir():
            shutil.copytree(src, target / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("tests"))
        elif src.is_file():
            shutil.copy2(src, target / name)
    # The sandbox runs with -B (never writes bytecode), so precompile once here; otherwise every run would
    # recompile pandas from source and exceed the time limit.
    import compileall

    compileall.compile_dir(str(target), quiet=1, workers=0)
    print(f"Copied and precompiled numpy/pandas into {target}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--with-data-libs", action="store_true",
                        help="also copy numpy and pandas (and their pure-Python dependencies) into the sandbox runtime")
    args = parser.parse_args()
    if os.name != "nt":
        print("The AppContainer sandbox is Windows-only. On Linux use the rlimit + network-namespace sandbox.")
    elif not args.check:
        from app.execution.win_sandbox import grant_directory

        dest = Path(os.environ["LOCALAPPDATA"]) / "InterviewMind" / "sandbox-python"
        print(f"Copying the Python runtime to {dest} ...")
        copy_runtime(dest)
        if args.with_data_libs:
            copy_data_libs(dest)
        grant_directory(str(dest), write=False)
        print("Granted the code sandbox read/execute access to that folder only.")
    from app.execution import engine

    status = engine.language_status(refresh=True)
    print(json.dumps(status, indent=2))
    return 0 if all(s["available"] for s in status if s["id"] in ("python", "sql")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
