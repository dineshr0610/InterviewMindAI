# Stage 3 coding dataset (format v2)

Every coding problem lives in its own directory. Adding a problem never requires a code change:

```
data/sources/coding/
  taxonomy.json          coding topics (ids used below), each linked to a Stage 1 skill
  role_blueprints.json   per-role topic weights used by problem selection
  sources.json           dataset sources, licences, redistribution terms
  problems/<id>/problem.json
  problems/<id>/solutions/python.py | javascript.js | typescript.ts | java.java | cpp.cpp | c.c | sql.sql
  verification.json      written by `scripts/coding_dataset.py verify` (do not edit by hand)
  quality_report.json/.md
```

Workflow:

```
python scripts/coding_dataset.py check --only <id> [<id> ...]   # authors: validate + run references, writes nothing
python scripts/coding_dataset.py all                             # maintainers: validate + verify all + report
python scripts/import_datasets.py [--apply]                      # dry run / import into the database
```

Only problems that pass validation and whose current content hash has a passing verification record are
imported. Invalid or unverified problems are listed in the quality report, never imported silently.

## problem.json

| field | required | notes |
|---|---|---|
| `id` | yes | snake_case, equal to the directory name, unique |
| `title` | yes | |
| `kind` | yes | `function` (implement a function) or `sql` (write one SELECT query, SQLite dialect) |
| `statement` | yes | Markdown. Language-neutral: say "return", "list", "string"; never Python-only wording |
| `description` | no | longer Markdown explanation / background |
| `input_format`, `output_format`, `constraints` | yes | constraints must bound input sizes |
| `difficulty` | yes | `easy` / `medium` / `hard` |
| `interview_level` | yes | `beginner` / `intermediate` / `advanced` / `expert` |
| `estimated_minutes` | yes | easy 5-25, medium 10-45, hard 20-75 |
| `time_limit_ms` | yes | per test, 100-10000 (use 2000 unless the problem needs more) |
| `memory_limit_mb` | yes | 32-512 (use 256) |
| `primary_topic` | yes | a topic id from taxonomy.json; also listed in `topics` |
| `topics` | yes | topic ids (2-4 typical) |
| `roles` | no | explicit role ids; omit to derive roles from topics + role_blueprints.json |
| `signature` | function | see below |
| `sql` | sql | `{"schema": "CREATE TABLE ...;"}` |
| `languages` | no | allow-list; omit to offer every language that can express the signature |
| `comparison` | yes | `{"mode": "exact" \| "unordered" \| "unordered_nested" \| "float" \| "sql_rows", ...}` (`abs_tol`, `order_matters`, `check_column_names`) |
| `examples` | yes | >= 1 (2 preferred), shown to the candidate: `{"args": [...], "expected": ..., "explanation": "..."}`; SQL: `{"data": "INSERT ...;", "expected": {"columns": [...], "rows": [[...]]}, "explanation": "..."}` |
| `tests` | yes | >= 3 hidden tests, same shape without `explanation`. Cover edge cases (empty, single element, duplicates, negatives, large values, ties). Never reveal them in the statement. No duplicate inputs. |
| `reference_time_complexity`, `reference_space_complexity` | yes | e.g. `O(n log n)` |
| `optimal_approach` | yes | 2-5 sentences explaining the optimal solution |
| `common_mistakes` | yes | list of concrete mistakes |
| `hints` | no | list, revealed progressively |
| `source` | yes | `{"id": <sources.json id>, "url": ..., "attribution": ..., "original_id": ...}` |
| `version` | yes | semantic version of this problem |

### Signatures (function problems)

```json
"signature": {"function": "two_sum", "params": [{"name": "nums", "type": "int[]"}, {"name": "target", "type": "int"}], "returns": "int[]"}
```

Names are snake_case; JavaScript/TypeScript/Java use the camelCase form (`twoSum`, inside `class Solution` for Java).
Types: `int` (32-bit), `long` (64-bit), `float`, `bool`, `string`, `int[]`, `long[]`, `float[]`, `bool[]`,
`string[]`, `int[][]`, `float[][]`, `string[][]`, `json` (any JSON value; restricts the problem to
Python/JavaScript/TypeScript). C supports only `int`, `long`, `float`, `bool`, `string`, `int[]`, `long[]`,
`float[]`. Every argument and expected value is type-checked by the validator.

Language mapping used by harnesses and starters: `int[]` -> Python `list[int]`, JS `number[]`, Java `int[]`,
C++ `std::vector<int>`, C `int* nums, int nums_size` (array returns: `int* f(..., int* return_size)`, malloc'ed).
`float` -> Java/C/C++ `double`. `string` -> Java `String`, C++ `std::string`, C `const char*` (return a malloc'ed string).

### Reference solutions

`solutions/<language>.<ext>` contains exactly what a candidate would submit (the function, or `class Solution`
for Java). At least one is required; two or more languages are cross-checked against each other through the
tests. Python solutions may only import standard modules (math, collections, heapq, bisect, itertools,
functools, re, json, statistics, ...). Solutions run in the same sandbox as candidates.

### SQL problems

The schema and per-test `data` (INSERT statements) are created in a fresh in-memory SQLite database per test.
The candidate (and `solutions/sql.sql`) submit one SELECT/WITH statement. Results are compared as row
multisets unless `"order_matters": true`. Expected float values are compared with `abs_tol` (default 1e-4).

## Format 2.1 (required for every problem since 2026-12-01)

| field | required | notes |
|---|---|---|
| `skills` | yes | EXACT Stage 1 skill names (skills catalogue / `role_skills`) this problem **directly** assesses. Roles are derived from these: a role gets the problem only if one of its required/preferred skills is listed. Be strict: a language-neutral array problem is `Algorithms`/`Data Structures`, not `Python`; a plain-JS reducer is not `React`. |
| `exercise_type` | yes | `dsa`, `language_specific`, `sql`, `mongodb`, `framework`, `scripting`, `debugging`, `practical` |
| `content_type` | yes | `original` (source.id `interviewmind_curated`) or `external` (needs `source.url`, `source.original_id`, licence in sources.json) |
| `collected_on` | yes | `YYYY-MM-DD` |
| `source.license_url` | external | URL of the licence text |
| `starter_overrides` | no | `{language: starter code}`; required for `debugging` (the buggy code to fix) and for driver problems |
| `drivers` | no | `{language: hidden driver code}` for `python`, `javascript`, `typescript`, `java`. The driver defines the signature function (Java: `class Driver` with a `static` method named in camelCase) and exercises the candidate's classes / decorators / generators / closures, returning JSON-typed observations. Requires `languages` == driver languages and `starter_overrides` for each. Drivers are never shown to candidates. |
| `runtime_requirements` | no | `["numpy"]`, `["pandas"]` or both. Requires `languages: ["python"]`. Offered only where the sandbox probe confirms the libraries (local sandbox set up with `scripts/setup_code_sandbox.py --with-data-libs`; Judge0 CE has no pandas). |
| `roles` | discouraged | explicit override; prefer deriving roles from `skills` |

Python sandbox modules: math, collections, heapq, bisect, itertools, functools, operator, string, re, json, typing,
dataclasses, decimal, fractions, statistics, random, copy, enum, array, abc, numbers, datetime, textwrap, unicodedata,
calendar, time, csv, hashlib, hmac, base64, binascii, struct, contextlib, weakref, types, graphlib, threading, queue,
concurrent.futures, zlib, secrets, uuid, and asyncio (OS-sandboxed runs only; local AppContainer and Judge0).
No file, process or network access. JavaScript: Node built-ins without fs/child_process/network. Java 17 standard
library (threads, CompletableFuture, daemon pools and ForkJoinPool.commonPool() work; ExecutorService.shutdown()/shutdownNow() and new ForkJoinPool(n) are denied because the policy does not grant RuntimePermission "modifyThread" - drivers must not need them; files/network/processes are denied by the SecurityManager).
SQL: SQLite 3.43 (window functions, CTEs, recursive CTEs, JSON1; no triggers/procedures, read-only queries).
MongoDB: the documented subset in app/execution/mongo_child.py (not a real MongoDB server).
