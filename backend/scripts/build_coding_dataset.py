"""Source of truth for the curated coding-problem dataset (Stage 3).

Run from backend/ to regenerate ``data/sources/coding/coding_problems.json`` (an import source;
the application reads the imported database tables)::

    python scripts/build_coding_dataset.py

Expected outputs below were computed by hand. ``tests/test_coding_dataset.py``
checks every reference solution in ``data/sources/coding/solutions/`` against every
example and hidden test, so an incorrect expectation fails the test suite.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "sources" / "coding" / "coding_problems.json"

FE, BE, FS, PY, JV = "frontend_developer", "backend_developer", "full_stack_developer", "python_developer", "java_developer"
DA, ML, AI, DB, DO = "data_analyst", "machine_learning_engineer", "ai_engineer", "database_developer", "devops_cloud_engineer"
T, F, N = True, False, None


def p(pid, title, roles, topic, diff, fn, sig, statement, inp, out, constraints, tc, sc, examples, hidden, solution=None):
    return {
        "id": pid, "title": title, "roles": roles, "coding_topic": topic, "problem_type": "algorithms",
        "difficulty": diff, "language": "python", "function_name": fn,
        "starter": f"def {fn}({sig}):\n    pass\n",
        "statement": statement, "input": inp, "output": out, "constraints": constraints,
        "reference_time_complexity": tc, "reference_space_complexity": sc,
        "reference_solution": f"solutions/{solution or pid}.py",
        "examples": [{"args": a, "expected": e} for a, e in examples],
        "hidden_tests": [{"args": a, "expected": e} for a, e in hidden],
        "provenance": "InterviewMind curated: classic interview pattern; statement and tests written for this project",
        "license": "project-internal",
    }


PROBLEMS = [
    p("two_sum", "Two Sum", [FE, BE, FS, PY, JV], "hash maps", "Easy", "two_sum", "nums, target",
      "Given a list of integers nums and an integer target, return the indices [i, j] (i < j) of the two numbers "
      "that add up to target. Exactly one solution exists; an element may not be used twice.",
      "nums: list[int], target: int", "list[int] of two indices", "2 <= len(nums) <= 10^4", "O(n)", "O(n)",
      [([[2, 7, 11, 15], 9], [0, 1]), ([[3, 2, 4], 6], [1, 2])],
      [([[3, 3], 6], [0, 1]), ([[-1, -2, -3, -4, -5], -8], [2, 4]), ([[0, 4, 3, 0], 0], [0, 3]), ([[1, 5, 9, 13], 22], [2, 3])]),
    p("valid_parentheses", "Valid Parentheses", [FE, BE, FS, JV], "stacks", "Easy", "is_valid", "s",
      "Return True if every bracket in s ('()', '[]', '{}') is closed by the same type in the correct order, otherwise False.",
      "s: str", "bool", "0 <= len(s) <= 10^4", "O(n)", "O(n)",
      [(["()"], T), (["()[]{}"], T)],
      [(["(]"], F), (["([)]"], F), (["{[]}"], T), ([""], T), (["(("], F), (["]"], F)]),
    p("longest_unique", "Longest Substring Without Repeats", [FE, FS, PY, JV], "sliding window", "Medium",
      "length_of_longest_substring", "s",
      "Return the length of the longest substring of s that contains no repeated characters.",
      "s: str", "int", "0 <= len(s) <= 5*10^4", "O(n)", "O(min(n, alphabet))",
      [(["abcabcbb"], 3), (["bbbbb"], 1)],
      [(["pwwkew"], 3), ([""], 0), ([" "], 1), (["dvdf"], 3), (["abba"], 2)]),
    p("group_by_key", "Group Counts", [DA, ML, AI, DB], "aggregation", "Easy", "group_counts", "rows",
      "Each row is [key, value]. Return a dict mapping each key to the number of rows with that key.",
      "rows: list[list]", "dict[str, int]", "0 <= len(rows) <= 10^5", "O(n)", "O(k) distinct keys",
      [([[["a", 1], ["b", 2], ["a", 3]]], {"a": 2, "b": 1})],
      [([[]], {}), ([[["x", 1], ["x", 2], ["x", 3], ["y", 0]]], {"x": 3, "y": 1})]),
    p("normalize_path", "Simplify a Unix Path", [DO, BE], "stacks", "Medium", "simplify_path", "path",
      "Given an absolute Unix path, return its canonical form: single slashes, no trailing slash, '.' removed and "
      "'..' moving up one directory (never above root).",
      "path: str", "str", "1 <= len(path) <= 3000", "O(n)", "O(n)",
      [(["/home/"], "/home"), (["/../"], "/")],
      [(["/home//foo/"], "/home/foo"), (["/a/./b/../../c/"], "/c"), (["/a/../../b/../c//.//"], "/c"), (["/..."], "/...")]),
    p("merge_intervals", "Merge Intervals", [BE, FS, JV, DB], "sorting", "Medium", "merge_intervals", "intervals",
      "Merge all overlapping (or touching) intervals [start, end] and return them sorted by start.",
      "intervals: list[list[int]]", "list[list[int]]", "0 <= len(intervals) <= 10^4", "O(n log n)", "O(n)",
      [([[[1, 3], [2, 6], [8, 10], [15, 18]]], [[1, 6], [8, 10], [15, 18]]), ([[[1, 4], [4, 5]]], [[1, 5]])],
      [([[[1, 4], [0, 4]]], [[0, 4]]), ([[[1, 4], [2, 3]]], [[1, 4]]), ([[]], []), ([[[5, 6], [1, 2], [2, 3]]], [[1, 3], [5, 6]])]),
    p("top_k_frequent", "Top K Frequent Words", [PY, DA, AI], "hash maps / sorting", "Medium", "top_k_frequent", "words, k",
      "Return the k most frequent words, ordered by frequency (highest first); ties are broken alphabetically.",
      "words: list[str], k: int", "list[str]", "1 <= k <= number of distinct words", "O(n log n)", "O(n)",
      [([["i", "love", "leetcode", "i", "love", "coding"], 2], ["i", "love"]),
       ([["the", "day", "is", "sunny", "the", "the", "the", "sunny", "is", "is"], 4], ["the", "is", "sunny", "day"])],
      [([["b", "a", "c"], 2], ["a", "b"]), ([["x"], 1], ["x"]), ([["a", "b", "b", "a", "c"], 3], ["a", "b", "c"])]),
    p("rate_limiter", "Sliding-Window Rate Limiter", [BE, DO], "queues", "Medium", "allowed_requests",
      "timestamps, limit, window",
      "Requests arrive at non-decreasing integer timestamps. A request at time t is allowed if fewer than `limit` "
      "previously ALLOWED requests have timestamps in (t - window, t]. Return one boolean per request.",
      "timestamps: list[int], limit: int, window: int", "list[bool]", "0 <= len(timestamps) <= 10^5", "O(n)", "O(limit)",
      [([[1, 2, 3, 11, 12], 2, 10], [T, T, F, T, T]), ([[0, 0, 0], 1, 5], [T, F, F])],
      [([[], 3, 5], []), ([[1, 2, 3, 4], 2, 2], [T, T, T, T]), ([[5, 5, 6, 7, 15], 2, 10], [T, T, F, F, T])]),
    p("log_levels", "Count Log Levels", [DO], "string parsing", "Easy", "count_log_levels", "lines",
      "Each line starts with a log level followed by a message. Count lines per level for DEBUG, INFO, WARN and ERROR "
      "(case-insensitive; report levels in upper case). Ignore other levels and blank lines.",
      "lines: list[str]", "dict[str, int]", "0 <= len(lines) <= 10^5", "O(n)", "O(1)",
      [([["INFO started", "ERROR failed to connect", "INFO ready"]], {"INFO": 2, "ERROR": 1})],
      [([[]], {}), ([["warn disk low", "DEBUG x", "TRACE y", "", "ERROR a", "error b"]], {"WARN": 1, "DEBUG": 1, "ERROR": 2})]),
    p("moving_average", "Moving Average", [DA, ML], "sliding window", "Easy", "moving_average", "values, k",
      "Return the average of every contiguous window of size k, each rounded to 2 decimals. "
      "Return [] if k <= 0 or k > len(values).",
      "values: list[float], k: int", "list[float]", "0 <= len(values) <= 10^5", "O(n)", "O(n) output",
      [([[1, 2, 3, 4, 5], 2], [1.5, 2.5, 3.5, 4.5]), ([[10, 20, 30], 3], [20.0])],
      [([[1, 2], 3], []), ([[5], 1], [5.0]), ([[1, 1, 1, 1], 0], []), ([[1, 2, 4], 2], [1.5, 3.0])]),
    p("most_similar", "Most Similar Vector", [AI, ML], "vectors / cosine similarity", "Medium", "most_similar",
      "query, documents",
      "Return the index of the document vector with the highest cosine similarity to query (first index wins ties). "
      "Skip zero vectors. Return -1 if no document can be compared.",
      "query: list[float], documents: list[list[float]]", "int", "dimensions match; 0 <= len(documents) <= 10^4",
      "O(n*d)", "O(1)",
      [([[1, 0], [[0, 1], [1, 1], [2, 0]]], 2), ([[1, 1], [[1, 0], [0, 1], [3, 3]]], 2)],
      [([[0, 1], [[1, 0], [0, 5]]], 1), ([[1, 2, 3], [[1, 2, 3], [3, 2, 1]]], 0), ([[1, 0], [[0, 0], [-1, 0]]], 1), ([[1, 0], []], -1)]),
    p("precision_recall", "Precision and Recall", [ML, AI], "evaluation metrics", "Easy", "precision_recall",
      "y_true, y_pred",
      "Given binary labels, return [precision, recall] for the positive class, each rounded to 3 decimals. "
      "Use 0.0 when a denominator is zero.",
      "y_true: list[int], y_pred: list[int]", "list[float]", "equal lengths", "O(n)", "O(1)",
      [([[1, 0, 1, 1], [1, 1, 0, 1]], [0.667, 0.667]), ([[1, 1, 0], [1, 1, 0]], [1.0, 1.0])],
      [([[0, 0], [0, 0]], [0.0, 0.0]), ([[1, 1, 1, 0], [0, 0, 1, 1]], [0.5, 0.333])]),
    p("latest_per_key", "Latest Record per Key", [DB, BE], "deduplication", "Easy", "latest_per_key", "rows",
      "Each row is [key, timestamp, value]. Keep the value with the greatest timestamp for each key (on equal "
      "timestamps keep the first one seen). Return [[key, value], ...] sorted by key.",
      "rows: list[list]", "list[list]", "0 <= len(rows) <= 10^5", "O(n + k log k)", "O(k)",
      [([[[1, 10, "a"], [1, 12, "b"], [2, 5, "c"]]], [[1, "b"], [2, "c"]])],
      [([[]], []), ([[[3, 1, "x"], [3, 1, "y"], [2, 9, "z"]]], [[2, "z"], [3, "x"]]),
       ([[[5, 3, "old"], [5, 7, "new"], [5, 6, "mid"]]], [[5, "new"]])]),
    p("debounce", "Debounced Event Times", [FE, FS], "event timing", "Medium", "debounce_fire_times", "events, delay",
      "Events arrive at sorted times. A debounced handler fires `delay` ms after an event only if no further event "
      "arrives within `delay` ms of it. Return the times at which the handler fires.",
      "events: list[int], delay: int", "list[int]", "0 <= len(events) <= 10^5", "O(n)", "O(n) output",
      [([[0, 100, 200, 800], 300], [500, 1100]), ([[0], 50], [50])],
      [([[], 100], []), ([[0, 300, 600], 300], [300, 600, 900]), ([[10, 20, 30], 5], [15, 25, 35])]),
    p("flatten_nested", "Flatten Nested Lists", [FE, PY], "recursion / stacks", "Easy", "flatten", "items",
      "Return all non-list elements of an arbitrarily nested list, in order.",
      "items: list", "list", "nesting depth may be large", "O(n)", "O(depth)",
      [([[1, [2, [3, 4]], 5]], [1, 2, 3, 4, 5]), ([[[], [[]]]], [])],
      [([[]], []), ([[[1], [2, [3, [4, [5]]]]]], [1, 2, 3, 4, 5]), ([["a", ["b"], "c"]], ["a", "b", "c"])]),
    p("lru_cache", "LRU Cache Simulation", [BE, PY, JV], "hash map + linked order", "Hard", "run_lru",
      "capacity, operations",
      "Simulate an LRU cache. Operations are ['put', key, value] or ['get', key]. Return one output per operation: "
      "None for put, the value or -1 for get. get and put mark the key as most recently used; exceeding capacity "
      "evicts the least recently used key.",
      "capacity: int, operations: list[list]", "list", "1 <= capacity <= 1000", "O(1) per operation", "O(capacity)",
      [([2, [["put", 1, 1], ["put", 2, 2], ["get", 1], ["put", 3, 3], ["get", 2], ["get", 3]]], [N, N, 1, N, -1, 3])],
      [([1, [["put", 1, 1], ["put", 2, 2], ["get", 1], ["get", 2]]], [N, N, -1, 2]),
       ([2, [["put", 1, 1], ["put", 1, 10], ["put", 2, 2], ["put", 3, 3], ["get", 1], ["get", 2]]], [N, N, N, N, -1, 2])]),
]


def main() -> None:
    doc = {
        "dataset": "InterviewMind coding problems",
        "version": "1.0.0",
        "language": "python",
        "generated_by": "scripts/build_coding_dataset.py",
        "notes": "Statements, examples and hidden tests were written for this project. Expected outputs are "
                 "hand-computed and verified against reference solutions by tests/test_coding_dataset.py.",
        "problems": PROBLEMS,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(PROBLEMS)} problems to {OUT}")


if __name__ == "__main__":
    main()
