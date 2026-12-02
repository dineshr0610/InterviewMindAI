"""Sandbox child program for MongoDB-style query problems (kind ``mongo``).

The candidate submits a JSON document describing a query against fixture collections:

    {"collection": "orders", "find": {...filter...}, "projection": {...}, "sort": {"field": 1}, "skip": 0, "limit": 10}
    {"collection": "orders", "aggregate": [ {"$match": ...}, {"$group": ...}, ... ]}

It is evaluated by a small, self-contained MongoDB query engine (a documented subset) running inside the same
sandbox as other submissions. No MongoDB server exists in the sandbox, so candidate queries can never reach a
real database. Supported: comparison/logical/element operators ($eq $ne $gt $gte $lt $lte $in $nin $and $or
$nor $not $exists $size $all $elemMatch $regex), dotted paths, projection (inclusion/exclusion), sort/skip/limit,
and the aggregation stages $match $project $addFields/$set $group ($sum $avg $min $max $first $last $push
$addToSet $count) $sort $skip $limit $unwind $count with field references ("$field") and the expressions
$add $subtract $multiply $divide $concat $toUpper $toLower $size $cond $ifNull $round.
"""

MONGO_CHILD = r'''
import sys, json, re, time, copy
_payload = json.loads(sys.stdin.read())
_nonce = _payload.pop("nonce")
_write = sys.stdout.write

def _emit(line):
    _write("\n" + _nonce + " " + line + "\n")
    sys.stdout.flush()

class QueryError(Exception):
    pass

MISSING = object()

def get_path(doc, path):
    cur = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return MISSING
    return cur

def _type_rank(v):
    if v is None or v is MISSING: return 0
    if isinstance(v, bool): return 4
    if isinstance(v, (int, float)): return 1
    if isinstance(v, str): return 2
    if isinstance(v, dict): return 3
    if isinstance(v, list): return 5
    return 6

def cmp(a, b):
    ra, rb = _type_rank(a), _type_rank(b)
    if ra != rb:
        return -1 if ra < rb else 1
    if ra == 0: return 0
    if a == b: return 0
    try:
        return -1 if a < b else 1
    except TypeError:
        sa, sb = json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True)
        return -1 if sa < sb else (0 if sa == sb else 1)

def _candidates(value):
    if isinstance(value, list):
        return [value] + value
    return [value]

def match_op(value, op, arg):
    if op == "$eq": return any(cmp(v, arg) == 0 and _type_rank(v) == _type_rank(arg) for v in _candidates(value)) or (arg is None and value is MISSING)
    if op == "$ne": return not match_op(value, "$eq", arg)
    if op in ("$gt", "$gte", "$lt", "$lte"):
        if value is MISSING: return False
        for v in _candidates(value):
            if _type_rank(v) != _type_rank(arg): continue
            c = cmp(v, arg)
            if (op == "$gt" and c > 0) or (op == "$gte" and c >= 0) or (op == "$lt" and c < 0) or (op == "$lte" and c <= 0):
                return True
        return False
    if op == "$in":
        if not isinstance(arg, list): raise QueryError("$in needs an array")
        return any(match_op(value, "$eq", a) for a in arg)
    if op == "$nin":
        if not isinstance(arg, list): raise QueryError("$nin needs an array")
        return not any(match_op(value, "$eq", a) for a in arg)
    if op == "$exists": return (value is not MISSING) == bool(arg)
    if op == "$size": return isinstance(value, list) and len(value) == arg
    if op == "$all": return isinstance(value, list) and isinstance(arg, list) and all(a in value for a in arg)
    if op == "$elemMatch":
        return isinstance(value, list) and any(matches(v, arg) if isinstance(v, dict) else match_value(v, arg) for v in value)
    if op == "$regex":
        if not isinstance(arg, str) or len(arg) > 200: raise QueryError("$regex must be a string of at most 200 characters")
        pattern = re.compile(arg)
        return any(isinstance(v, str) and pattern.search(v) for v in _candidates(value))
    if op == "$not": return not match_value(value, arg)
    if op == "$options": return True
    raise QueryError("unsupported operator %s" % op)

def match_value(value, cond):
    if isinstance(cond, dict) and cond and all(k.startswith("$") for k in cond):
        if "$regex" in cond and "$options" in cond:
            flags = cond["$options"]
            pattern = ("(?%s)" % "".join(f for f in flags if f in "imsx")) + cond["$regex"] if flags else cond["$regex"]
            cond = {k: v for k, v in cond.items() if k != "$options"}
            cond["$regex"] = pattern
        return all(match_op(value, op, arg) for op, arg in cond.items())
    return match_op(value, "$eq", cond)

def matches(doc, flt):
    if not isinstance(flt, dict): raise QueryError("filter must be an object")
    for key, cond in flt.items():
        if key == "$and": ok = all(matches(doc, f) for f in cond)
        elif key == "$or": ok = any(matches(doc, f) for f in cond)
        elif key == "$nor": ok = not any(matches(doc, f) for f in cond)
        elif key.startswith("$"): raise QueryError("unsupported top-level operator %s" % key)
        else: ok = match_value(get_path(doc, key), cond)
        if not ok:
            return False
    return True

def expr(doc, e):
    if isinstance(e, str) and e.startswith("$"):
        v = get_path(doc, e[1:])
        return None if v is MISSING else v
    if isinstance(e, list):
        return [expr(doc, x) for x in e]
    if isinstance(e, dict) and len(e) == 1 and next(iter(e)).startswith("$"):
        op, arg = next(iter(e.items()))
        args = [expr(doc, a) for a in arg] if isinstance(arg, list) else [expr(doc, arg)]
        nums = lambda: [a for a in args]
        if op in ("$add", "$subtract", "$multiply", "$divide"):
            if any(a is None for a in args):
                return None  # MongoDB: arithmetic with null/missing yields null
            if not all(isinstance(a, (int, float)) and not isinstance(a, bool) for a in args):
                raise QueryError("%s only supports numbers" % op)
            if op == "$add": return sum(args)
            if op == "$subtract": return args[0] - args[1]
            if op == "$multiply":
                out = 1
                for a in args: out *= a
                return out
            if args[1] == 0: raise QueryError("division by zero")
            return args[0] / args[1]
        if op == "$concat":
            if any(a is None for a in args): return None
            if not all(isinstance(a, str) for a in args): raise QueryError("$concat only supports strings")
            return "".join(args)
        if op == "$toUpper": return str(args[0] or "").upper()
        if op == "$toLower": return str(args[0] or "").lower()
        if op == "$size": return len(args[0]) if isinstance(args[0], list) else 0
        if op == "$ifNull": return args[0] if args[0] is not None else args[1]
        if op == "$round":
            places = int(args[1]) if len(args) > 1 else 0
            return round(args[0], places) if args[0] is not None else None
        if op == "$cond":
            if isinstance(arg, dict):
                return expr(doc, arg["then"]) if truthy(expr(doc, arg["if"])) else expr(doc, arg["else"])
            return args[1] if truthy(args[0]) else args[2]
        if op in ("$eq", "$ne", "$gt", "$gte", "$lt", "$lte"):
            c = cmp(args[0], args[1])
            return {"$eq": c == 0, "$ne": c != 0, "$gt": c > 0, "$gte": c >= 0, "$lt": c < 0, "$lte": c <= 0}[op]
        raise QueryError("unsupported expression %s" % op)
    if isinstance(e, dict):
        return {k: expr(doc, v) for k, v in e.items()}
    return e

def truthy(v):
    return v not in (None, False, 0, MISSING)

def set_path(doc, path, value):
    parts = path.split(".")
    cur = doc
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value

def project(doc, spec):
    if not spec:
        return doc
    include = {k: v for k, v in spec.items() if k != "_id"}
    inclusion = any(v not in (0, False) for v in include.values())
    if inclusion:
        out = {}
        if spec.get("_id", 1) not in (0, False) and "_id" in doc:
            out["_id"] = doc["_id"]
        for k, v in include.items():
            if v in (0, False): raise QueryError("cannot mix inclusion and exclusion")
            value = expr(doc, v) if (isinstance(v, (str, dict, list)) and v not in (1, True)) else get_path(doc, k)
            if value is not MISSING:
                set_path(out, k, value)
        return out
    out = copy.deepcopy(doc)
    for k, v in spec.items():
        if v in (0, False):
            parts = k.split(".")
            cur = out
            for p in parts[:-1]:
                cur = cur.get(p, {}) if isinstance(cur, dict) else {}
            if isinstance(cur, dict):
                cur.pop(parts[-1], None)
    return out

def sort_docs(docs, spec):
    import functools
    keys = list(spec.items())
    def compare(a, b):
        for k, d in keys:
            c = cmp(get_path(a, k), get_path(b, k))
            if c:
                return c * (1 if d >= 0 else -1)
        return 0
    return sorted(docs, key=functools.cmp_to_key(compare))

ACC = ("$sum", "$avg", "$min", "$max", "$first", "$last", "$push", "$addToSet", "$count")

def group(docs, spec):
    groups, order = {}, []
    for d in docs:
        key = expr(d, spec["_id"]) if "_id" in spec else None
        k = json.dumps(key, sort_keys=True)
        if k not in groups:
            groups[k] = (key, [])
            order.append(k)
        groups[k][1].append(d)
    out = []
    for k in order:
        key, members = groups[k]
        row = {"_id": key}
        for field, acc in spec.items():
            if field == "_id": continue
            if not isinstance(acc, dict) or len(acc) != 1 or next(iter(acc)) not in ACC:
                raise QueryError("unsupported accumulator for %s" % field)
            op, arg = next(iter(acc.items()))
            vals = [expr(m, arg) for m in members] if op != "$count" else []
            if op == "$sum": row[field] = sum(v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool))
            elif op == "$avg":
                nums = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
                row[field] = sum(nums) / len(nums) if nums else None
            elif op == "$min": row[field] = min((v for v in vals if v is not None), default=None)
            elif op == "$max": row[field] = max((v for v in vals if v is not None), default=None)
            elif op == "$first": row[field] = vals[0] if vals else None
            elif op == "$last": row[field] = vals[-1] if vals else None
            elif op == "$push": row[field] = vals
            elif op == "$addToSet":
                seen = []
                for v in vals:
                    if v not in seen: seen.append(v)
                row[field] = seen
            elif op == "$count": row[field] = len(members)
        out.append(row)
    return out

def aggregate(docs, pipeline):
    if not isinstance(pipeline, list) or len(pipeline) > 30: raise QueryError("pipeline must be a list of at most 30 stages")
    for stage in pipeline:
        if not isinstance(stage, dict) or len(stage) != 1: raise QueryError("each stage must have exactly one operator")
        op, arg = next(iter(stage.items()))
        if op == "$match": docs = [d for d in docs if matches(d, arg)]
        elif op == "$project": docs = [project(d, arg) for d in docs]
        elif op in ("$addFields", "$set"):
            new = []
            for d in docs:
                d = copy.deepcopy(d)
                for k, v in arg.items(): set_path(d, k, expr(d, v))
                new.append(d)
            docs = new
        elif op == "$group": docs = group(docs, arg)
        elif op == "$sort": docs = sort_docs(docs, arg)
        elif op == "$skip": docs = docs[int(arg):]
        elif op == "$limit": docs = docs[:int(arg)]
        elif op == "$count": docs = [{arg: len(docs)}] if docs else []  # MongoDB emits no document for empty input
        elif op == "$unwind":
            path = arg if isinstance(arg, str) else arg.get("path")
            path = path[1:] if path.startswith("$") else path
            new = []
            for d in docs:
                v = get_path(d, path)
                if isinstance(v, list):
                    for item in v:
                        nd = copy.deepcopy(d); set_path(nd, path, item); new.append(nd)
                elif v is not MISSING and v is not None:
                    new.append(copy.deepcopy(d))  # MongoDB: a non-array value unwinds to itself
            docs = new
        else:
            raise QueryError("unsupported stage %s" % op)
        if len(docs) > 20000: raise QueryError("intermediate result too large")
    return docs

def run_query(query, collections):
    if not isinstance(query, dict): raise QueryError("the query must be a JSON object")
    name = query.get("collection")
    if name not in collections: raise QueryError("unknown collection %r" % name)
    docs = copy.deepcopy(collections[name])
    if "aggregate" in query:
        return aggregate(docs, query["aggregate"])
    docs = [d for d in docs if matches(d, query.get("find") or {})]
    if query.get("sort"): docs = sort_docs(docs, query["sort"])
    docs = docs[int(query.get("skip") or 0):]
    if query.get("limit"): docs = docs[:int(query["limit"])]
    return [project(d, query.get("projection")) for d in docs]

try:
    QUERY = json.loads(_payload["query"])
except ValueError as exc:
    _emit("LOADERR " + ("SyntaxError: the query is not valid JSON (%s)" % exc).encode().hex())
    raise SystemExit(0)

import builtins
def _hook(event, args):
    if event == "open" or event.startswith(("os.", "subprocess.", "socket.", "ctypes.", "_winapi.")):
        raise PermissionError("operation '%s' is not allowed" % event)
sys.addaudithook(_hook)

for index, case in enumerate(_payload["tests"]):
    try:
        result = run_query(QUERY, case["data"])
        _emit("%d OK %s" % (index, json.dumps(result, separators=(",", ":"), sort_keys=True)))
    except QueryError as exc:
        _emit("%d ERR QueryError %s" % (index, str(exc)[:300].encode().hex()))
    except RecursionError:
        _emit("%d ERR StackOverflow %s" % (index, b"query nested too deeply".hex()))
    except Exception as exc:
        _emit("%d ERR %s %s" % (index, type(exc).__name__[:40], str(exc)[:300].encode().hex()))
'''

# Script problems (kind "stdio"): the Python child runs the candidate program with the test's stdin.
STDIO_PY_CHILD = r'''
import sys, json, io
_payload = json.loads(sys.stdin.read())
ALLOWED = {"math", "collections", "heapq", "bisect", "itertools", "functools", "operator", "string", "re", "json",
           "statistics", "datetime", "textwrap", "sys", "typing", "dataclasses", "decimal", "fractions", "copy",
           "_strptime", "time", "calendar", "locale"}
for _m in ALLOWED:
    if _m != "sys":
        __import__(_m)
def _hook(event, args):
    if event == "import":
        if (args[0] or "").split(".")[0] not in ALLOWED:
            raise ImportError("import of '%s' is not allowed in the sandbox" % args[0])
        return
    if event == "open" or event.startswith(("os.", "subprocess.", "socket.", "ctypes.", "_winapi.", "shutil.")):
        raise PermissionError("operation '%s' is not allowed in the sandbox" % event)
sys.stdin = io.StringIO(_payload["stdin"])
sys.setrecursionlimit(20000)
sys.addaudithook(_hook)
exec(compile(_payload["code"], "<solution>", "exec"), {"__name__": "__main__"})
'''
