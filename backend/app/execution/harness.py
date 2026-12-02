"""Per-language test harnesses and starter code, generated from a problem signature.

Every harness follows the same contract so the parent can judge all languages identically:

* It receives the test *arguments* on stdin (never expected outputs).
* For every test it prints one line ``\\n<nonce> <index> OK <json>`` or ``\\n<nonce> <index> ERR <kind> <hex>``.
  The leading newline keeps the frame at the start of a line even if candidate code printed a partial line.
* It never decides pass/fail. The parent compares against expected outputs it never sends anywhere.

Candidate code is placed *before* the harness code (or in its own compilation unit for Java), so the harness
can call the candidate function by name.
"""

from __future__ import annotations

from typing import Any, Dict, List

from app.execution.types import camel, element_type

# ============================================================================ Python

PYTHON_FUNCTION_CHILD = r'''
import sys, json, time, io
_payload = json.loads(sys.stdin.read())
_nonce = _payload.pop("nonce")
_write = sys.stdout.write
_flush = sys.stdout.flush

ALLOWED_MODULES = {
    "math", "cmath", "collections", "collections.abc", "heapq", "bisect", "itertools", "functools",
    "operator", "string", "re", "json", "typing", "dataclasses", "decimal", "fractions",
    "statistics", "random", "copy", "enum", "array", "abc", "numbers", "sys", "datetime", "textwrap",
    "unicodedata", "_strptime", "time", "calendar", "locale", "csv",
    "hashlib", "hmac", "base64", "binascii", "struct", "contextlib", "weakref", "types", "graphlib",
    "threading", "queue", "concurrent", "concurrent.futures", "concurrent.futures.thread", "zlib", "secrets", "uuid",
}
# The OS sandbox (Windows AppContainer, Judge0 isolate) blocks network by itself; only then are the socket-based
# event loop and asyncio allowed. In process-only isolation sockets stay blocked by the audit hook.
_OS_SANDBOXED = bool(_payload.pop("os_sandboxed", False))
if _OS_SANDBOXED:
    ALLOWED_MODULES |= {"asyncio", "socket", "selectors", "select", "_socket", "_overlapped", "_asyncio"}
# Deterministic order; a package before its C accelerator (importing _asyncio before asyncio leaves asyncio with
# a mismatched pure-Python current_task, which breaks asyncio.timeout/wait_for).
for _m in sorted(ALLOWED_MODULES, key=lambda m: (m.lstrip("_"), m.startswith("_"))):
    if _m != "sys":
        try:
            __import__(_m)
        except Exception:
            pass
_ROOTS = {m.split(".")[0] for m in ALLOWED_MODULES}
# Opt-in data libraries (problem.runtime_requirements, e.g. numpy/pandas). They are imported BEFORE the audit hook
# is installed, so their own file access at import time is not blocked; everything they load at import time is
# then importable again. Files, processes and network stay blocked for the candidate code.
_extra = _payload.pop("extra_modules", None) or []
if _extra:
    if _payload.get("extra_path"):
        sys.path.insert(0, _payload.pop("extra_path"))
    if "pandas" in _extra and "numpy" not in _extra:
        _extra = ["numpy"] + _extra  # pandas reaches numpy submodules lazily
    # Everything the libraries would otherwise import lazily (= read files after the hook is installed).
    for _m in _extra + ["pandas.core.groupby", "pandas.core.reshape.pivot", "pandas.core.reshape.reshape",
                        "pandas.io.formats.format", "pandas.core.window", "numpy.linalg", "numpy.random",
                        "numpy.rec", "numpy.ma"]:
        if _m.split(".")[0] in _extra:
            __import__(_m)
    if "pandas" in _extra:
        _pd = sys.modules["pandas"]
        # The SettingWithCopy check walks gc referents (blocked) - disable only that warning (default pandas
        # semantics are unchanged); warning stack levels are computed from frames (blocked) - use a fixed level.
        _pd.set_option("mode.chained_assignment", None)
        import pandas.util._exceptions as _pde
        _pde.find_stack_level = lambda *a, **k: 1
        for _mod in list(sys.modules.values()):
            if getattr(_mod, "__name__", "").startswith("pandas") and getattr(_mod, "find_stack_level", None) is not None:
                try:
                    _mod.find_stack_level = _pde.find_stack_level
                except Exception:
                    pass
    _ROOTS |= {name.split(".")[0] for name in list(sys.modules)}

BLOCKED_PREFIXES = (
    "open", "os.", "subprocess.", "socket.", "ctypes.", "shutil.", "winreg.", "msvcrt.",
    "sys._getframe", "sys._current_frames", "sys.setprofile", "sys.settrace", "sys.addaudithook",
    "gc.get_objects", "gc.get_referrers", "gc.get_referents", "object.__getattr__", "code.__new__",
    "urllib.", "http.", "ftplib.", "smtplib.", "webbrowser.", "pty.", "fcntl.", "resource.",
    "_winapi.", "signal.", "cpython.", "function.__new__", "marshal.", "pickle.", "import_module",
    "glob.", "pathlib.", "tempfile.", "mmap.", "sqlite3.",
)

if _OS_SANDBOXED:
    BLOCKED_PREFIXES = tuple(p for p in BLOCKED_PREFIXES if p not in ("socket.", "_winapi.", "signal."))

# Read-only introspection of plain functions (dataclasses, inspect.signature, functools need it). Frames,
# tracebacks-to-frames, generator frames and code construction stay blocked.
_FUNC_READ_OK = frozenset(("__code__", "__defaults__", "__kwdefaults__"))
_FunctionType = type(lambda: None)

def _hook(event, args):
    if event == "import":
        name = args[0] or ""
        if name.split(".")[0] not in _ROOTS:
            raise ImportError("import of '%s' is not allowed in the coding sandbox" % name)
        return
    if event in ("exec", "compile") or event.startswith("builtins."):
        return
    if event == "object.__getattr__" and type(args[0]) is _FunctionType and args[1] in _FUNC_READ_OK:
        return
    if event == "sys._getframemodulename":  # returns a module name string only (namedtuple, TypedDict, Protocol)
        return
    for prefix in BLOCKED_PREFIXES:
        if event == prefix or event.startswith(prefix):
            raise PermissionError("operation '%s' is not allowed in the coding sandbox" % event)

def _to_json(value, depth=0):
    if depth > 100:
        raise ValueError("result nested too deeply")
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("result contains NaN or infinity")
        return value
    if isinstance(value, (list, tuple)):
        return [_to_json(v, depth + 1) for v in value]
    if isinstance(value, dict):
        return {str(k): _to_json(v, depth + 1) for k, v in value.items()}
    raise TypeError("return value of type %s is not JSON-compatible" % type(value).__name__)

def _emit(line):
    _write("\n" + _nonce + " " + line + "\n")
    _flush()

sys.stdout = io.StringIO()   # candidate prints are captured, never mixed with results
sys.stderr = io.StringIO()
sys.setrecursionlimit(20000)
# The harness module (nonce, payload with hidden driver source and test arguments) must not be reachable from
# candidate code through sys.modules["__main__"]; frames are blocked by the audit hook.
sys.modules.pop("__main__", None)
sys.addaudithook(_hook)

ns = {"__name__": "candidate"}
try:
    exec(compile(_payload["code"], "<candidate>", "exec"), ns, ns)
    if _payload.get("driver"):
        # Hidden, author-written test driver: exercises the candidate's classes/decorators/generators and returns
        # JSON observations. It runs in the same sandbox and is never sent to the client.
        exec(compile(_payload["driver"], "<driver>", "exec"), ns, ns)
except BaseException as exc:
    _emit("LOADERR " + ("%s: %s" % (type(exc).__name__, exc)).encode("utf-8", "replace").hex())
    raise SystemExit(0)

fn = ns.get(_payload["function"])
if not callable(fn):
    _emit("LOADERR " + ("NameError: function '%s' is not defined" % _payload["function"]).encode().hex())
    raise SystemExit(0)

for index, args in enumerate(_payload["tests"]):
    try:
        result = json.dumps(_to_json(fn(*args)), separators=(",", ":"))
        _emit("%d OK %s" % (index, result))
    except BaseException as exc:
        kind = type(exc).__name__
        if isinstance(exc, RecursionError):
            kind = "StackOverflow"
        elif isinstance(exc, MemoryError):
            kind = "MemoryError"
        _emit("%d ERR %s %s" % (index, kind[:40], str(exc)[:500].encode("utf-8", "replace").hex()))
_captured = sys.stdout.getvalue()[:4000]
_emit("STDOUT " + _captured.encode("utf-8", "replace").hex())
'''

# ============================================================================ SQL (runs in the Python child)

SQL_CHILD = r'''
import sys, json, sqlite3, time
_payload = json.loads(sys.stdin.read())
_nonce = _payload.pop("nonce")
_write = sys.stdout.write

def _emit(line):
    _write("\n" + _nonce + " " + line + "\n")
    sys.stdout.flush()

ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}

def _authorizer(action, arg1, arg2, dbname, source):
    return sqlite3.SQLITE_OK if action in ALLOWED_ACTIONS else sqlite3.SQLITE_DENY

query = _payload["query"]
for index, case in enumerate(_payload["tests"]):
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(_payload["schema"] + "\n" + case["data"])   # trusted, from the problem definition
        conn.commit()
        deadline = time.perf_counter() + _payload["per_query_seconds"]
        conn.set_progress_handler(lambda: 1 if time.perf_counter() > deadline else 0, 2000)
        conn.set_authorizer(_authorizer)
        if hasattr(conn, "setlimit"):
            conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
            conn.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        cur = conn.execute(query)
        columns = [d[0] for d in (cur.description or [])]
        rows = cur.fetchmany(5001)
        if len(rows) > 5000:
            raise ValueError("query returned more than 5000 rows")
        payload = {"columns": columns, "rows": [[v if not isinstance(v, bytes) else v.hex() for v in r] for r in rows]}
        _emit("%d OK %s" % (index, json.dumps(payload, separators=(",", ":"))))
    except sqlite3.DatabaseError as exc:
        msg = str(exc)
        kind = "Interrupted" if "interrupted" in msg else ("NotAuthorized" if "authoriz" in msg or "prohibited" in msg else "SQLError")
        _emit("%d ERR %s %s" % (index, kind, msg[:300].encode().hex()))
    except Exception as exc:
        _emit("%d ERR %s %s" % (index, type(exc).__name__[:40], str(exc)[:300].encode().hex()))
    finally:
        conn.close()
'''

# The SQL child imports sqlite3 *before* installing the same audit hook as the function child, so the
# candidate query (data only, executed through an authorizer) still cannot reach files or the network.
SQL_GUARD = r'''
import sys as _sys
def _sql_hook(event, args):
    if event in ("open",) or event.startswith(("os.", "subprocess.", "socket.", "ctypes.", "_winapi.")):
        raise PermissionError("operation '%s' is not allowed in the SQL sandbox" % event)
    if event == "sqlite3.connect" and args and args[0] != ":memory:":
        raise PermissionError("only in-memory databases are allowed")
_sys.addaudithook(_sql_hook)
'''

# ============================================================================ JavaScript / TypeScript

_JS_PRELUDE = r'''
const __imH = (function () {
  const fs = require("fs");
  const data = JSON.parse(fs.readFileSync(0, "utf8"));
  const out = (s) => { try { fs.writeSync(1, "\n" + data.nonce + " " + s + "\n"); } catch (e) { /* closed */ } };
  const captured = [];
  const keep = (...a) => { if (captured.length < 200) captured.push(a.map(String).join(" ")); };
  console.log = console.info = console.debug = console.warn = console.error = keep;
  // A stray unhandled rejection in candidate code must fail only its own test, not kill the whole run.
  process.on("unhandledRejection", () => {});
  return { tests: data.tests, out, captured };
})();
'''

_JS_RUNNER = r'''
;(async function (h, fn) {
  const hex = (s) => Buffer.from(String(s), "utf8").toString("hex");
  if (typeof fn !== "function") { h.out("LOADERR " + hex("ReferenceError: function '__NAME__' is not defined")); return; }
  for (let i = 0; i < h.tests.length; i++) {
    try {
      let r = fn(...h.tests[i]);
      if (r && typeof r.then === "function") r = await r;
      if (r === undefined) r = null;
      h.out(i + " OK " + JSON.stringify(r, (k, v) => {
        if (typeof v === "number" && !Number.isFinite(v)) throw new RangeError("result contains NaN or Infinity");
        if (typeof v === "bigint") throw new TypeError("BigInt results are not supported");
        if (v instanceof Set || v instanceof Map) throw new TypeError("return arrays or plain objects, not Set/Map");
        return v;
      }));
    } catch (e) {
      const kind = e instanceof RangeError && /call stack/i.test(String(e.message)) ? "StackOverflow" : ((e && e.constructor && e.constructor.name) || "Error");
      h.out(i + " ERR " + String(kind).slice(0, 40) + " " + hex(String(e && e.message !== undefined ? e.message : e).slice(0, 500)));
    }
  }
  h.out("STDOUT " + hex(h.captured.join("\n").slice(0, 4000)));
})(__imH, (typeof __FN__ !== "undefined") ? __FN__ : undefined);
'''


def js_program(candidate_code: str, sig: Dict[str, Any], driver: str = "") -> str:
    fn = camel(sig["function"])
    runner = _JS_RUNNER.replace("__FN__", fn).replace("__NAME__", fn)
    driver_block = ("\n;// ---- hidden test driver\n" + driver + "\n") if driver else ""
    return '"use strict";\n' + _JS_PRELUDE + "\n" + candidate_code + "\n" + driver_block + runner


# ============================================================================ Java

_JAVA_TYPES = {
    "int": "int", "long": "long", "float": "double", "bool": "boolean", "string": "String",
    "int[]": "int[]", "long[]": "long[]", "float[]": "double[]", "bool[]": "boolean[]", "string[]": "String[]",
    "int[][]": "int[][]", "float[][]": "double[][]", "string[][]": "String[][]",
}
_JAVA_READ = {
    "int": "readInt()", "long": "readLong()", "float": "readDouble()", "bool": "readBool()", "string": "readString()",
    "int[]": "readIntArr(line())", "long[]": "readLongArr(line())", "float[]": "readDoubleArr(line())",
    "bool[]": "readBoolArr(line())", "string[]": "readStringArr(line())",
    "int[][]": "readIntMat()", "float[][]": "readDoubleMat()", "string[][]": "readStringMat()",
}

_JAVA_MAIN = r'''
import java.io.*;
import java.nio.charset.StandardCharsets;

public final class Main {
  private static BufferedReader in;
  private static String line() throws IOException { String s = in.readLine(); if (s == null) throw new EOFException("input ended"); return s.trim(); }
  private static String[] tok(String s) { return s.isEmpty() ? new String[0] : s.split(" "); }
  private static int readInt() throws IOException { return Integer.parseInt(line()); }
  private static long readLong() throws IOException { return Long.parseLong(line()); }
  private static double readDouble() throws IOException { return Double.parseDouble(line()); }
  private static boolean readBool() throws IOException { return line().equals("1"); }
  private static String unhex(String h) {
    if (h.equals("-")) return "";
    byte[] b = new byte[h.length() / 2];
    for (int i = 0; i < b.length; i++) b[i] = (byte) Integer.parseInt(h.substring(2 * i, 2 * i + 2), 16);
    return new String(b, StandardCharsets.UTF_8);
  }
  private static String readString() throws IOException { return unhex(line()); }
  private static int[] readIntArr(String s) { String[] t = tok(s); int[] a = new int[Integer.parseInt(t[0])]; for (int i = 0; i < a.length; i++) a[i] = Integer.parseInt(t[i + 1]); return a; }
  private static long[] readLongArr(String s) { String[] t = tok(s); long[] a = new long[Integer.parseInt(t[0])]; for (int i = 0; i < a.length; i++) a[i] = Long.parseLong(t[i + 1]); return a; }
  private static double[] readDoubleArr(String s) { String[] t = tok(s); double[] a = new double[Integer.parseInt(t[0])]; for (int i = 0; i < a.length; i++) a[i] = Double.parseDouble(t[i + 1]); return a; }
  private static boolean[] readBoolArr(String s) { String[] t = tok(s); boolean[] a = new boolean[Integer.parseInt(t[0])]; for (int i = 0; i < a.length; i++) a[i] = t[i + 1].equals("1"); return a; }
  private static String[] readStringArr(String s) { String[] t = tok(s); String[] a = new String[Integer.parseInt(t[0])]; for (int i = 0; i < a.length; i++) a[i] = unhex(t[i + 1]); return a; }
  private static int[][] readIntMat() throws IOException { int m = readInt(); int[][] r = new int[m][]; for (int i = 0; i < m; i++) r[i] = readIntArr(line()); return r; }
  private static double[][] readDoubleMat() throws IOException { int m = readInt(); double[][] r = new double[m][]; for (int i = 0; i < m; i++) r[i] = readDoubleArr(line()); return r; }
  private static String[][] readStringMat() throws IOException { int m = readInt(); String[][] r = new String[m][]; for (int i = 0; i < m; i++) r[i] = readStringArr(line()); return r; }

  private static void j(StringBuilder sb, int v) { sb.append(v); }
  private static void j(StringBuilder sb, long v) { sb.append(v); }
  private static void j(StringBuilder sb, double v) { if (Double.isNaN(v) || Double.isInfinite(v)) throw new ArithmeticException("result contains NaN or Infinity"); sb.append(Double.toString(v)); }
  private static void j(StringBuilder sb, boolean v) { sb.append(v ? "true" : "false"); }
  private static void j(StringBuilder sb, String v) {
    if (v == null) { sb.append("null"); return; }
    sb.append('"');
    for (int i = 0; i < v.length(); i++) {
      char c = v.charAt(i);
      if (c == '"' || c == '\\') sb.append('\\').append(c);
      else if (c == '\n') sb.append("\\n"); else if (c == '\r') sb.append("\\r"); else if (c == '\t') sb.append("\\t");
      else if (c < 0x20) sb.append(String.format("\\u%04x", (int) c));
      else sb.append(c);
    }
    sb.append('"');
  }
  private static void j(StringBuilder sb, int[] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }
  private static void j(StringBuilder sb, long[] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }
  private static void j(StringBuilder sb, double[] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }
  private static void j(StringBuilder sb, boolean[] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }
  private static void j(StringBuilder sb, String[] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }
  private static void j(StringBuilder sb, int[][] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }
  private static void j(StringBuilder sb, double[][] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }
  private static void j(StringBuilder sb, String[][] a) { if (a == null) { sb.append("null"); return; } sb.append('['); for (int i = 0; i < a.length; i++) { if (i > 0) sb.append(','); j(sb, a[i]); } sb.append(']'); }

  private static String hex(String s) {
    byte[] b = String.valueOf(s).getBytes(StandardCharsets.UTF_8);
    StringBuilder sb = new StringBuilder();
    for (int i = 0; i < Math.min(b.length, 500); i++) sb.append(String.format("%02x", b[i] & 0xff));
    return sb.toString();
  }

  public static void main(String[] args) throws Exception {
    in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
    final PrintStream out = new PrintStream(new FileOutputStream(FileDescriptor.out), true, "UTF-8");
    final ByteArrayOutputStream captured = new ByteArrayOutputStream();
    System.setOut(new PrintStream(captured, true, "UTF-8"));
    System.setErr(new PrintStream(OutputStream.nullOutputStream()));
    final String nonce = line();
    final int t = readInt();
    for (int i = 0; i < t; i++) {
__READ_ARGS__
      try {
        StringBuilder sb = new StringBuilder();
        j(sb, new Solution().__FN__(__ARGS__));
        out.print("\n" + nonce + " " + i + " OK " + sb + "\n");
      } catch (StackOverflowError e) {
        out.print("\n" + nonce + " " + i + " ERR StackOverflow " + hex("stack overflow (recursion too deep)") + "\n");
      } catch (OutOfMemoryError e) {
        out.print("\n" + nonce + " " + i + " ERR MemoryError " + hex("out of memory") + "\n");
      } catch (Throwable e) {
        out.print("\n" + nonce + " " + i + " ERR " + e.getClass().getSimpleName() + " " + hex(String.valueOf(e.getMessage())) + "\n");
      }
    }
    String cap = captured.toString("UTF-8");
    out.print("\n" + nonce + " STDOUT " + hex(cap.length() > 4000 ? cap.substring(0, 4000) : cap) + "\n");
    out.flush();
  }
}
'''


def java_main(sig: Dict[str, Any], driver: str = "") -> str:
    """Main harness. With a hidden ``driver`` (a non-public ``class Driver`` with a static method named like
    the signature function), Main calls ``Driver.<fn>(...)`` instead of ``new Solution().<fn>(...)``."""
    reads = "\n".join(
        f"      final {_JAVA_TYPES[p['type']]} a{i} = {_JAVA_READ[p['type']]};" for i, p in enumerate(sig["params"])
    )
    args = ", ".join(f"a{i}" for i in range(len(sig["params"])))
    program = _JAVA_MAIN.replace("__READ_ARGS__", reads).replace("__FN__", camel(sig["function"])).replace("__ARGS__", args)
    if driver:
        program = program.replace("new Solution().", "Driver.") + "\n// ---- hidden test driver\n" + driver + "\n"
    return program


JAVA_POLICY = 'grant { permission java.lang.RuntimePermission "setIO"; permission java.lang.RuntimePermission "writeFileDescriptor"; };\n'

# ============================================================================ C++

_CPP_TYPES = {
    "int": "int", "long": "long long", "float": "double", "bool": "bool", "string": "std::string",
    "int[]": "std::vector<int>", "long[]": "std::vector<long long>", "float[]": "std::vector<double>",
    "bool[]": "std::vector<bool>", "string[]": "std::vector<std::string>",
    "int[][]": "std::vector<std::vector<int>>", "float[][]": "std::vector<std::vector<double>>",
    "string[][]": "std::vector<std::vector<std::string>>",
}

_CPP_HARNESS = r'''
namespace im_harness {
static std::string line() { std::string s; if (!std::getline(std::cin, s)) throw std::runtime_error("input ended"); while (!s.empty() && (s.back() == '\r' || s.back() == ' ')) s.pop_back(); return s; }
static std::vector<std::string> tok(const std::string& s) { std::vector<std::string> r; std::istringstream is(s); std::string w; while (is >> w) r.push_back(w); return r; }
static std::string unhex(const std::string& h) { if (h == "-") return std::string(); std::string r; for (size_t i = 0; i + 1 < h.size(); i += 2) r.push_back((char) std::stoi(h.substr(i, 2), nullptr, 16)); return r; }
template <typename T> T one(const std::string& s);
template <> int one<int>(const std::string& s) { return std::stoi(s); }
template <> long long one<long long>(const std::string& s) { return std::stoll(s); }
template <> double one<double>(const std::string& s) { return std::stod(s); }
template <> bool one<bool>(const std::string& s) { return s == "1"; }
template <> std::string one<std::string>(const std::string& s) { return unhex(s); }
template <typename T> T read_scalar() { return one<T>(line()); }
template <typename T> std::vector<T> read_vec(const std::string& l) { std::vector<std::string> t = tok(l); std::vector<T> v; int n = std::stoi(t.at(0)); for (int i = 0; i < n; i++) v.push_back(one<T>(t.at(i + 1))); return v; }
template <typename T> std::vector<T> read_vec_line() { return read_vec<T>(line()); }
template <typename T> std::vector<std::vector<T>> read_mat() { int m = std::stoi(line()); std::vector<std::vector<T>> r; for (int i = 0; i < m; i++) r.push_back(read_vec<T>(line())); return r; }

static void j(std::string& o, int v) { o += std::to_string(v); }
static void j(std::string& o, long long v) { o += std::to_string(v); }
static void j(std::string& o, double v) { if (std::isnan(v) || std::isinf(v)) throw std::domain_error("result contains NaN or Infinity"); char b[64]; std::snprintf(b, sizeof b, "%.17g", v); o += b; }
static void j(std::string& o, bool v) { o += v ? "true" : "false"; }
static void j(std::string& o, const std::string& v) {
  o += '"';
  for (unsigned char c : v) {
    if (c == '"' || c == '\\') { o += '\\'; o += (char) c; }
    else if (c == '\n') o += "\\n"; else if (c == '\r') o += "\\r"; else if (c == '\t') o += "\\t";
    else if (c < 0x20) { char b[8]; std::snprintf(b, sizeof b, "\\u%04x", c); o += b; }
    else o += (char) c;
  }
  o += '"';
}
template <typename T> static void j(std::string& o, const std::vector<T>& v) { o += '['; for (size_t i = 0; i < v.size(); i++) { if (i) o += ','; T x = v[i]; j(o, x); } o += ']'; }
static std::string hex(const std::string& s) { static const char* d = "0123456789abcdef"; std::string r; for (size_t i = 0; i < s.size() && i < 500; i++) { unsigned char c = s[i]; r += d[c >> 4]; r += d[c & 15]; } return r; }
}  // namespace im_harness

int main() {
  using namespace im_harness;
  std::ios::sync_with_stdio(true);
  const std::string nonce = line();
  const int t = std::stoi(line());
  for (int i = 0; i < t; i++) {
__READ_ARGS__
    std::string out;
    try {
      j(out, __FN__(__ARGS__));
      std::fflush(stdout); std::cout.flush();
      std::printf("\n%s %d OK %s\n", nonce.c_str(), i, out.c_str());
    } catch (const std::exception& e) {
      std::cout.flush();
      std::printf("\n%s %d ERR Exception %s\n", nonce.c_str(), i, hex(e.what()).c_str());
    } catch (...) {
      std::cout.flush();
      std::printf("\n%s %d ERR Exception %s\n", nonce.c_str(), i, hex("unknown exception").c_str());
    }
    std::fflush(stdout);
  }
  return 0;
}
'''

CPP_PRELUDE = """#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <iostream>
#include <map>
#include <numeric>
#include <queue>
#include <set>
#include <sstream>
#include <stack>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>
"""


def cpp_program(candidate_code: str, sig: Dict[str, Any]) -> str:
    reads = []
    for i, p in enumerate(sig["params"]):
        t = p["type"]
        ct = _CPP_TYPES[t]
        if t.endswith("[][]"):
            expr = f"read_mat<{_CPP_TYPES[element_type(element_type(t))]}>()"
        elif t.endswith("[]"):
            expr = f"read_vec_line<{_CPP_TYPES[element_type(t)]}>()"
        else:
            expr = f"read_scalar<{ct}>()"
        reads.append(f"    {ct} a{i} = {expr};")
    args = ", ".join(f"a{i}" for i in range(len(sig["params"])))
    harness = _CPP_HARNESS.replace("__READ_ARGS__", "\n".join(reads)).replace("__FN__", sig["function"]).replace("__ARGS__", args)
    return CPP_PRELUDE + "\n#line 1 \"solution.cpp\"\n" + candidate_code + "\n#line 1 \"harness\"\n" + harness


# ============================================================================ C

C_SUPPORTED_TYPES = {"int", "long", "float", "bool", "string", "int[]", "long[]", "float[]"}
_C_SCALAR = {"int": "int", "long": "long long", "float": "double", "bool": "bool", "string": "char*"}
_C_ELEM = {"int[]": "int", "long[]": "long long", "float[]": "double"}

_C_HARNESS = r'''
static char im_buf[1 << 20];
static char* im_line(void) {
  if (!fgets(im_buf, sizeof im_buf, stdin)) { fprintf(stdout, "\n%s FATAL input\n", "?"); exit(3); }
  size_t n = strlen(im_buf); while (n && (im_buf[n - 1] == '\n' || im_buf[n - 1] == '\r' || im_buf[n - 1] == ' ')) im_buf[--n] = 0;
  return im_buf;
}
static char* im_unhex(const char* h) {
  if (strcmp(h, "-") == 0) { char* e = (char*) malloc(1); e[0] = 0; return e; }
  size_t n = strlen(h) / 2; char* r = (char*) malloc(n + 1);
  for (size_t i = 0; i < n; i++) { unsigned v; sscanf(h + 2 * i, "%2x", &v); r[i] = (char) v; }
  r[n] = 0; return r;
}
static int im_read_int(void) { return (int) strtol(im_line(), NULL, 10); }
static long long im_read_long(void) { return strtoll(im_line(), NULL, 10); }
static double im_read_double(void) { return strtod(im_line(), NULL); }
static bool im_read_bool(void) { return strcmp(im_line(), "1") == 0; }
static char* im_read_string(void) { return im_unhex(im_line()); }
#define IM_READ_ARR(NAME, T, CONV) static T* NAME(int* size) { char* p = im_line(); char* end = NULL; int n = (int) strtol(p, &end, 10); p = end; T* a = (T*) malloc(sizeof(T) * (n > 0 ? n : 1)); for (int i = 0; i < n; i++) { a[i] = (T) CONV(p, &end); p = end; } *size = n; return a; }
static long im_strtol10(const char* p, char** e) { return strtol(p, e, 10); }
static long long im_strtoll10(const char* p, char** e) { return strtoll(p, e, 10); }
IM_READ_ARR(im_read_int_arr, int, im_strtol10)
IM_READ_ARR(im_read_long_arr, long long, im_strtoll10)
IM_READ_ARR(im_read_double_arr, double, strtod)

static char* im_out; static size_t im_len, im_cap;
static void im_put(const char* s) { size_t n = strlen(s); if (im_len + n + 1 > im_cap) { im_cap = (im_len + n + 1) * 2; im_out = (char*) realloc(im_out, im_cap); } memcpy(im_out + im_len, s, n + 1); im_len += n; }
static int im_bad;
static void im_j_int(long long v) { char b[32]; snprintf(b, sizeof b, "%lld", v); im_put(b); }
static void im_j_double(double v) { char b[64]; if (isnan(v) || isinf(v)) { im_bad = 1; return; } snprintf(b, sizeof b, "%.17g", v); im_put(b); }
static void im_j_bool(bool v) { im_put(v ? "true" : "false"); }
static void im_j_string(const char* s) {
  if (!s) { im_put("null"); return; }
  im_put("\"");
  for (const unsigned char* c = (const unsigned char*) s; *c; c++) {
    char b[8];
    if (*c == '"' || *c == '\\') { b[0] = '\\'; b[1] = (char) *c; b[2] = 0; }
    else if (*c == '\n') strcpy(b, "\\n"); else if (*c == '\r') strcpy(b, "\\r"); else if (*c == '\t') strcpy(b, "\\t");
    else if (*c < 0x20) snprintf(b, sizeof b, "\\u%04x", *c);
    else { b[0] = (char) *c; b[1] = 0; }
    im_put(b);
  }
  im_put("\"");
}

int main(void) {
  char nonce[80]; strncpy(nonce, im_line(), sizeof nonce - 1); nonce[sizeof nonce - 1] = 0;
  int t = im_read_int();
  for (int i = 0; i < t; i++) {
__READ_ARGS__
    im_len = 0; im_bad = 0; im_put("");
__CALL_AND_WRITE__
    fflush(stdout);
    if (im_bad) printf("\n%s %d ERR ArithmeticError 726573756c7420636f6e7461696e73204e614e206f7220496e66696e697479\n", nonce, i);
    else printf("\n%s %d OK %s\n", nonce, i, im_out);
    fflush(stdout);
  }
  return 0;
}
'''

C_PRELUDE = """#define _CRT_SECURE_NO_WARNINGS
#include <ctype.h>
#include <limits.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
"""


def c_signature_supported(sig: Dict[str, Any]) -> bool:
    types = [p["type"] for p in sig["params"]] + [sig["returns"]]
    return all(t in C_SUPPORTED_TYPES for t in types)


def c_param_decl(p: Dict[str, Any]) -> str:
    t = p["type"]
    if t in _C_ELEM:
        return f"{_C_ELEM[t]}* {p['name']}, int {p['name']}_size"
    if t == "string":
        return f"const char* {p['name']}"
    return f"{_C_SCALAR[t]} {p['name']}"


def c_return_decl(sig: Dict[str, Any]) -> str:
    t = sig["returns"]
    if t in _C_ELEM:
        return f"{_C_ELEM[t]}*"
    return _C_SCALAR[t]


def c_program(candidate_code: str, sig: Dict[str, Any]) -> str:
    reads, args = [], []
    for i, p in enumerate(sig["params"]):
        t = p["type"]
        if t in _C_ELEM:
            fn = {"int[]": "im_read_int_arr", "long[]": "im_read_long_arr", "float[]": "im_read_double_arr"}[t]
            reads.append(f"    int a{i}_size = 0; {_C_ELEM[t]}* a{i} = {fn}(&a{i}_size);")
            args += [f"a{i}", f"a{i}_size"]
        else:
            fn = {"int": "im_read_int", "long": "im_read_long", "float": "im_read_double", "bool": "im_read_bool",
                  "string": "im_read_string"}[t]
            reads.append(f"    {_C_SCALAR[t]} a{i} = {fn}();")
            args.append(f"a{i}")
    r = sig["returns"]
    call = f"{sig['function']}({', '.join(args)}"
    if r in _C_ELEM:
        writer = {"int[]": "im_j_int", "long[]": "im_j_int", "float[]": "im_j_double"}[r]
        body = (f"    int rs = 0; {_C_ELEM[r]}* rv = {call}{', ' if args else ''}&rs);\n"
                f"    if (!rv && rs) im_put(\"null\"); else {{ im_put(\"[\"); for (int k = 0; k < rs; k++) {{ if (k) im_put(\",\"); {writer}(rv[k]); }} im_put(\"]\"); }}")
    else:
        writer = {"int": "im_j_int", "long": "im_j_int", "float": "im_j_double", "bool": "im_j_bool", "string": "im_j_string"}[r]
        body = f"    {writer}({call}));"
    harness = _C_HARNESS.replace("__READ_ARGS__", "\n".join(reads)).replace("__CALL_AND_WRITE__", body)
    return C_PRELUDE + "\n#line 1 \"solution.c\"\n" + candidate_code + "\n#line 1 \"harness\"\n" + harness


# ============================================================================ starter code

_PY_HINT = {"int": "int", "long": "int", "float": "float", "bool": "bool", "string": "str", "json": "Any"}
_TS_TYPE = {"int": "number", "long": "number", "float": "number", "bool": "boolean", "string": "string", "json": "any"}


def _py_hint(t: str) -> str:
    if t.endswith("[]"):
        return f"list[{_py_hint(element_type(t))}]"
    return _PY_HINT[t]


def _ts_type(t: str) -> str:
    if t.endswith("[]"):
        return f"{_ts_type(element_type(t))}[]"
    return _TS_TYPE[t]


def starter_code(language: str, sig: Dict[str, Any]) -> str:
    fn = sig["function"]
    params: List[Dict[str, Any]] = sig["params"]
    if language == "python":
        uses_any = any(p["type"] == "json" for p in params) or sig["returns"] == "json"
        head = "from typing import Any\n\n\n" if uses_any else ""
        args = ", ".join(f"{p['name']}: {_py_hint(p['type'])}" for p in params)
        return f"{head}def {fn}({args}) -> {_py_hint(sig['returns'])}:\n    # Write your solution here\n    pass\n"
    if language == "javascript":
        doc = "\n".join(f" * @param {{{_ts_type(p['type'])}}} {camel(p['name'])}" for p in params)
        args = ", ".join(camel(p["name"]) for p in params)
        return f"/**\n{doc}\n * @returns {{{_ts_type(sig['returns'])}}}\n */\nfunction {camel(fn)}({args}) {{\n  // Write your solution here\n}}\n"
    if language == "typescript":
        args = ", ".join(f"{camel(p['name'])}: {_ts_type(p['type'])}" for p in params)
        return f"function {camel(fn)}({args}): {_ts_type(sig['returns'])} {{\n  // Write your solution here\n}}\n"
    if language == "java":
        args = ", ".join(f"{_JAVA_TYPES[p['type']]} {camel(p['name'])}" for p in params)
        return ("import java.util.*;\n\nclass Solution {\n"
                f"    public {_JAVA_TYPES[sig['returns']]} {camel(fn)}({args}) {{\n        // Write your solution here\n"
                f"        {_java_default(sig['returns'])}\n    }}\n}}\n")
    if language == "cpp":
        args = ", ".join(f"{_cpp_param(p['type'])} {p['name']}" for p in params)
        return (f"{_CPP_TYPES[sig['returns']]} {fn}({args}) {{\n    // Write your solution here\n"
                f"    return {{}};\n}}\n")
    if language == "c":
        args = [c_param_decl(p) for p in params]
        if sig["returns"] in _C_ELEM:
            args.append("int* return_size")
            note = "    // Return a malloc'ed array and set *return_size to its length.\n    *return_size = 0;\n    return NULL;\n"
        elif sig["returns"] == "string":
            note = "    // Return a malloc'ed, NUL-terminated string.\n    return NULL;\n"
        else:
            note = "    // Write your solution here\n    return 0;\n"
        return f"{c_return_decl(sig)} {fn}({', '.join(args)}) {{\n{note}}}\n"
    raise ValueError(f"no starter template for {language}")


def _cpp_param(t: str) -> str:
    base = _CPP_TYPES[t]
    return f"const {base}&" if (t.endswith("[]") or t == "string") else base


def _java_default(t: str) -> str:
    if t in ("int", "long"):
        return "return 0;"
    if t == "float":
        return "return 0.0;"
    if t == "bool":
        return "return false;"
    return "return null;"


def sql_starter(problem: Dict[str, Any]) -> str:
    return "-- Write a single SELECT statement (SQLite dialect)\nSELECT 1;\n"
