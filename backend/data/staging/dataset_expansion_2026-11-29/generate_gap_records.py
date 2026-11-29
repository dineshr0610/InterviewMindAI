"""Gap-filling records for the InterviewMind dataset (STAGING ONLY - never imported automatically).

Every record here is AI-generated (written by Claude for this dataset task on 2026-11-29). None is real interview
data, none is human-verified, and none cites an external source. Each record carries:

    provenance            = "ai_generated:claude:dataset-expansion-2026-11-29"
    verification_status   = "pending_review"     (a reviewer must approve before import)
    generated             = true

Run:  python generate_gap_records.py   -> writes the *.jsonl files next to this script.
The gaps these fill are listed in GAP_REPORT.md (behavioral questions, OS / DBMS fundamentals, answer-evaluation
cases for roles that had none, job descriptions).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROV = "ai_generated:claude:dataset-expansion-2026-11-29"
META = {"provenance": PROV, "verification_status": "pending_review", "generated": True}


def rid(prefix: str, text: str) -> str:
    return f"{prefix}-{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}"


# --------------------------------------------------------------------------------------------------------------
# 1. Behavioral questions (gap: 0 in the canonical bank). Role-independent ("*"); STAR rubric per question.
# --------------------------------------------------------------------------------------------------------------
STAR = {"strong_indicators": ["Specific situation with context", "Own actions, not only the team's",
                              "Concrete, preferably measurable result", "Reflection or lesson learned"],
        "weak_indicators": ["Hypothetical answer instead of a real example", "Blames others",
                            "No result or outcome", "Only 'we', no personal contribution"]}
BEHAVIORAL = [
    ("easy", "teamwork", "Tell me about a project where you worked closely with others. What was your role?"),
    ("easy", "learning", "Describe a time you had to learn a new technology quickly. How did you approach it?"),
    ("easy", "communication", "Tell me about a time you explained a technical topic to a non-technical person."),
    ("easy", "motivation", "Which project are you most proud of, and why?"),
    ("easy", "feedback", "Describe a time you received critical feedback on your work. What did you do with it?"),
    ("medium", "conflict", "Tell me about a disagreement with a teammate about a technical decision. How was it resolved?"),
    ("medium", "ownership", "Describe a bug or incident you caused. How did you handle it?"),
    ("medium", "prioritization", "Tell me about a time you had more work than you could finish. How did you decide what to do first?"),
    ("medium", "deadlines", "Describe a time you were at risk of missing a deadline. What did you do?"),
    ("medium", "ambiguity", "Tell me about a task with unclear requirements. How did you make progress?"),
    ("medium", "quality", "Describe a time you pushed back on shipping something you thought was not ready."),
    ("medium", "collaboration", "Tell me about working with a person or team that was hard to collaborate with."),
    ("medium", "initiative", "Describe an improvement you made that nobody asked you to make."),
    ("medium", "failure", "Tell me about a project that did not go as planned. What would you do differently?"),
    ("medium", "code review", "Describe a code review where you disagreed with the reviewer or the author."),
    ("medium", "mentoring", "Tell me about a time you helped a colleague grow or get unblocked."),
    ("hard", "leadership", "Describe a technical decision you led that others initially disagreed with."),
    ("hard", "trade-offs", "Tell me about a time you had to trade quality against speed. How did you decide?"),
    ("hard", "incident", "Walk me through the most serious production incident you were involved in."),
    ("hard", "influence", "Describe a time you changed a team's process or standard. How did you get buy-in?"),
    ("hard", "ethics", "Tell me about a time you were asked to do something you thought was wrong or risky."),
    ("hard", "stakeholders", "Describe a time two stakeholders wanted conflicting things from you."),
    ("hard", "technical debt", "Tell me about a time you convinced others to pay down technical debt."),
    ("hard", "estimation", "Describe an estimate you got badly wrong. What did you learn about estimating?"),
]


def behavioral_records():
    out = []
    for difficulty, topic, q in BEHAVIORAL:
        out.append({"id": rid("beh", q), "role": "*", "difficulty": difficulty, "intent": "behavioral",
                    "topic": f"Behavioral: {topic}", "question": q, "evaluation_rubric": STAR,
                    "follow_ups": ["What exactly did you do yourself?", "What was the measurable outcome?",
                                   "What would you do differently next time?"], **META})
    return out


# --------------------------------------------------------------------------------------------------------------
# 2. CS fundamentals with reference answers (gap: operating systems ~2-15 and DBMS theory ~3 questions).
# --------------------------------------------------------------------------------------------------------------
FUNDAMENTALS = [
    # (roles, difficulty, topic, question, expected answer, strong, weak)
    (["python_developer", "java_developer", "backend_developer", "devops_cloud_engineer"], "easy", "Operating Systems: processes",
     "What is the difference between a process and a thread?",
     "A process has its own address space and resources; threads are units of execution inside a process that share its memory and open files but have their own stack and registers. Threads are cheaper to create and switch, but shared memory needs synchronisation.",
     ["Separate vs shared address space", "Per-thread stack", "Synchronisation need"], ["Says threads cannot run in parallel", "Confuses thread with core"]),
    (["backend_developer", "java_developer", "python_developer"], "medium", "Operating Systems: concurrency",
     "What is a deadlock and what four conditions must hold for it to occur?",
     "A deadlock is a state where threads wait forever for resources held by each other. It needs mutual exclusion, hold and wait, no preemption and circular wait. Breaking any one (for example a global lock order to prevent circular wait) prevents it.",
     ["Names all four Coffman conditions", "A prevention technique such as lock ordering"], ["Confuses deadlock with livelock or starvation"]),
    (["backend_developer", "devops_cloud_engineer", "python_developer"], "medium", "Operating Systems: memory",
     "What is virtual memory and why is paging used?",
     "Virtual memory gives each process its own address space mapped to physical frames through page tables. Paging divides memory into fixed-size pages, avoids external fragmentation, allows pages to be swapped to disk and isolates processes. The TLB caches recent translations.",
     ["Per-process address space", "Page table / TLB", "Isolation and swapping"], ["Thinks virtual memory is just disk space"]),
    (["devops_cloud_engineer", "backend_developer"], "medium", "Operating Systems: scheduling",
     "What is a context switch and why is it expensive?",
     "The CPU saves the running thread's registers and state and loads another's. It costs direct time plus indirect costs: cache and TLB entries become cold, and a process switch may change the address space. Too many switches reduce throughput.",
     ["Saved register state", "Cache/TLB effects"], ["Says context switches are free"]),
    (["devops_cloud_engineer", "backend_developer"], "easy", "Operating Systems: I/O",
     "What is the difference between blocking and non-blocking I/O?",
     "Blocking I/O suspends the calling thread until the operation completes. Non-blocking I/O returns immediately and the program checks readiness later, usually through an event loop using select/epoll/kqueue or completion ports, so one thread can serve many connections.",
     ["Thread suspension vs immediate return", "Event loop / epoll"], ["Equates non-blocking with multithreaded"]),
    (["devops_cloud_engineer"], "hard", "Operating Systems: Linux",
     "A Linux server shows high load average but low CPU usage. What could cause this and how would you investigate?",
     "Load average counts runnable and uninterruptible (D-state) tasks, so heavy I/O wait, slow disks or NFS can raise it without CPU use. Check iowait with top/vmstat, disk latency with iostat, D-state processes with ps, and memory pressure or swapping.",
     ["Load includes uninterruptible I/O wait", "Concrete tools: vmstat, iostat, ps"], ["Assumes load average equals CPU percentage"]),
    (["database_developer", "backend_developer", "data_analyst"], "easy", "DBMS: normalization",
     "What problem does database normalization solve? Explain 1NF, 2NF and 3NF briefly.",
     "Normalization removes redundancy that causes update, insert and delete anomalies. 1NF: atomic values, no repeating groups. 2NF: 1NF and no non-key attribute depends on part of a composite key. 3NF: 2NF and no non-key attribute depends on another non-key attribute (no transitive dependency).",
     ["Anomalies as motivation", "Correct partial and transitive dependency"], ["Says normalization always improves performance"]),
    (["database_developer", "backend_developer"], "medium", "DBMS: transactions",
     "Explain the ACID properties with an example.",
     "Atomicity: all of a transaction or none (a transfer debits and credits together). Consistency: constraints hold before and after. Isolation: concurrent transactions behave as if serialised to the chosen level. Durability: committed data survives crashes, usually through a write-ahead log.",
     ["All four with a concrete example", "WAL for durability"], ["Confuses consistency with replication consistency"]),
    (["database_developer", "backend_developer", "java_developer"], "hard", "DBMS: isolation",
     "What anomalies do the SQL isolation levels prevent? Where does PostgreSQL's REPEATABLE READ differ from the standard?",
     "READ UNCOMMITTED allows dirty reads; READ COMMITTED prevents them but allows non-repeatable reads; REPEATABLE READ prevents non-repeatable reads; SERIALIZABLE also prevents phantoms and write skew. PostgreSQL implements REPEATABLE READ as snapshot isolation, which also prevents phantoms but still allows write skew; SERIALIZABLE (SSI) detects that.",
     ["Maps anomalies to levels", "Snapshot isolation and write skew"], ["Thinks higher isolation never aborts transactions"]),
    (["database_developer", "backend_developer", "data_analyst"], "medium", "DBMS: indexing",
     "When does an index not help a query, or make things worse?",
     "Low-selectivity predicates, functions on the indexed column, leading wildcards, type mismatches and small tables can lead the planner to ignore an index. Every index slows writes and uses space, and an unused index is pure cost. EXPLAIN shows what the planner chose.",
     ["Selectivity", "Write overhead", "Uses EXPLAIN"], ["Index every column"]),
    (["database_developer"], "medium", "DBMS: joins",
     "Compare nested loop, hash and merge joins. When would the optimizer choose each?",
     "Nested loop: good for small outer inputs with an index on the inner side. Hash join: builds a hash table on the smaller input, good for large unsorted equi-joins. Merge join: both inputs sorted on the key (or indexed), good for large sorted inputs and range-friendly. The choice depends on sizes, indexes, sort order and memory.",
     ["Correct cost conditions for each"], ["Says one join type is always fastest"]),
    (["database_developer", "backend_developer"], "hard", "DBMS: concurrency control",
     "How does MVCC work and what maintenance does it require in PostgreSQL?",
     "Each update writes a new row version tagged with transaction IDs; readers see the versions visible to their snapshot, so readers do not block writers. Old versions become dead tuples that VACUUM reclaims; autovacuum also prevents transaction-ID wraparound and updates visibility maps.",
     ["Row versions and snapshots", "VACUUM and wraparound"], ["Says MVCC uses read locks"]),
    (["backend_developer", "full_stack_developer", "frontend_developer"], "easy", "Networking: HTTP",
     "What happens when you type a URL into a browser and press Enter?",
     "The browser parses the URL, resolves the host through DNS, opens a TCP connection (or QUIC for HTTP/3), performs a TLS handshake for HTTPS, sends the HTTP request, receives the response, then parses HTML and fetches CSS, JavaScript and images before rendering. Caches can short-circuit several steps.",
     ["DNS, TCP/TLS, HTTP, rendering in order"], ["Skips DNS or TLS"]),
    (["backend_developer", "devops_cloud_engineer"], "medium", "Networking: TCP",
     "What is the difference between TCP and UDP, and when would you choose UDP?",
     "TCP is connection-oriented with ordered, reliable delivery, flow and congestion control. UDP sends independent datagrams with no delivery or ordering guarantees but lower latency and overhead. UDP suits real-time media, DNS, games, or protocols that add their own reliability such as QUIC.",
     ["Reliability and ordering", "Valid UDP use cases"], ["Says UDP is always faster for bulk transfer"]),
    (["java_developer", "python_developer", "backend_developer"], "medium", "OOP: design",
     "What is the Liskov Substitution Principle? Give an example of a violation.",
     "Objects of a subtype must be usable wherever the base type is expected without breaking correctness. A classic violation is Square extending Rectangle: setting the width of a Square also changes its height, so code that sets width and height independently breaks.",
     ["Substitutability definition", "Concrete violation"], ["Confuses with interface segregation"]),
    (["java_developer", "python_developer"], "easy", "OOP: fundamentals",
     "What is the difference between composition and inheritance, and why is composition often preferred?",
     "Inheritance is an is-a relationship that reuses and extends a base class; composition is has-a, building behaviour from contained objects. Composition keeps coupling lower, allows changing behaviour at runtime and avoids fragile base-class problems.",
     ["is-a vs has-a", "Coupling / fragile base class"], ["Says inheritance should always be avoided"]),
    (["python_developer", "java_developer", "backend_developer", "full_stack_developer"], "medium", "DSA: hashing",
     "How does a hash map handle collisions and what affects its performance?",
     "Collisions are handled by chaining (a list or tree per bucket) or open addressing (probing). Performance depends on the hash function's distribution and the load factor; the table resizes and rehashes when the load factor passes a threshold. Average O(1), worst case O(n), or O(log n) with tree bins as in Java 8+.",
     ["Chaining vs open addressing", "Load factor and resize"], ["Claims guaranteed O(1)"]),
    (["python_developer", "java_developer", "backend_developer"], "medium", "DSA: complexity",
     "Why is appending to a dynamic array amortized O(1)?",
     "When the array is full it allocates a larger buffer, typically growing geometrically, and copies the elements. Copies are rare enough that the total cost of n appends is O(n), so the amortized cost per append is O(1) even though a single resize is O(n).",
     ["Geometric growth", "Amortized argument"], ["Says every append is O(n)"]),
]


def fundamentals_records():
    qs, answers = [], []
    for roles, difficulty, topic, q, ans, strong, weak in FUNDAMENTALS:
        for role in roles:
            qid = rid("fund", f"{role}|{q}")
            qs.append({"id": qid, "role": role, "difficulty": difficulty, "intent": "fundamentals",
                       "topic": topic, "question": q, **META})
            answers.append({"id": rid("ans", qid), "question_id": qid, "question": q, "expected_answer": ans,
                            "evaluation_rubric": {"strong_indicators": strong, "weak_indicators": weak},
                            "source_provenance": PROV, "verified": False, **META})
    return qs, answers


# --------------------------------------------------------------------------------------------------------------
# 3. Answer-evaluation cases (gap: 10 cases for 4 roles). Same question answered at different quality levels.
# --------------------------------------------------------------------------------------------------------------
EVAL = [
    ("frontend_developer", "What is the difference between debouncing and throttling an event handler?", [
        ("excellent", (7, 10), [], "Debouncing delays the call until events stop for a set interval, so a search box fires once after typing pauses. Throttling runs the handler at most once per interval while events continue, which suits scroll or resize. Both cut work on high-frequency events; the choice depends on whether you need the final value or periodic updates."),
        ("partial", (4, 6), [], "Both limit how often a function runs. Debounce waits a bit before running."),
        ("misconception", (0, 3), ["same thing"], "Debouncing and throttling are the same thing; both cancel the event so the handler never runs."),
    ]),
    ("devops_cloud_engineer", "What is the difference between a Kubernetes liveness probe and a readiness probe?", [
        ("excellent", (7, 10), [], "A liveness probe tells the kubelet whether to restart a container that is stuck. A readiness probe controls whether the pod receives traffic from Services; a failing readiness probe removes it from endpoints without restarting. Misusing liveness for dependency checks can cause restart storms."),
        ("partial", (4, 6), [], "Liveness checks if the app is alive. Readiness checks if it is ready."),
        ("misconception", (0, 3), ["restart"], "A failing readiness probe restarts the container, and liveness decides traffic routing."),
    ]),
    ("data_analyst", "What is the difference between WHERE and HAVING in SQL?", [
        ("excellent", (7, 10), [], "WHERE filters rows before grouping and cannot use aggregates; HAVING filters groups after GROUP BY and can use aggregates such as HAVING COUNT(*) > 5. Filtering early with WHERE is usually cheaper."),
        ("partial", (4, 6), [], "HAVING is used with GROUP BY and WHERE is used without it."),
        ("misconception", (0, 3), ["interchangeable"], "They are interchangeable; HAVING is just an older syntax for WHERE."),
    ]),
    ("java_developer", "Why must you override hashCode when you override equals in Java?", [
        ("excellent", (7, 10), [], "Hash-based collections look up the bucket by hashCode and then compare with equals. If equal objects have different hash codes, a HashMap or HashSet will not find them, breaking the contract that equal objects must have equal hash codes."),
        ("partial", (4, 6), [], "Because HashMap uses hashCode, so they should match."),
        ("misconception", (0, 3), ["unique"], "hashCode must be unique for every object, so equals is only needed when hashCode collides."),
    ]),
    ("machine_learning_engineer", "What is overfitting and how do you detect and reduce it?", [
        ("excellent", (7, 10), [], "Overfitting is when a model learns noise in the training data and generalises poorly. It shows as low training error but higher validation error. Reduce it with more data, regularisation (L1/L2, dropout), simpler models, early stopping, data augmentation and proper cross-validation."),
        ("partial", (4, 6), [], "When the model is too good on training data. You can use dropout."),
        ("misconception", (0, 3), ["more epochs"], "Overfitting means the model has not trained enough, so you fix it by training for more epochs."),
    ]),
    ("full_stack_developer", "What is CORS and why does the browser enforce it?", [
        ("excellent", (7, 10), [], "CORS lets a server declare which other origins may read its responses through headers such as Access-Control-Allow-Origin. Browsers enforce the same-origin policy so a malicious page cannot read data from another site using the user's cookies; non-simple requests are preceded by a preflight OPTIONS request."),
        ("partial", (4, 6), [], "It is a security feature that blocks requests from other domains."),
        ("misconception", (0, 3), ["server security"], "CORS protects the server from attackers, so curl requests from other domains are blocked too."),
    ]),
]


def evaluation_records():
    out = []
    for role, q, answers in EVAL:
        for label, rng, kws, ans in answers:
            out.append({"id": rid("eval", f"{role}|{label}|{q}"), "role": role, "question": q, "answer": ans,
                        "label": label, "expected_score_range": list(rng),
                        "expected_misconception_keywords": kws, "split": "test", **META})
    return out


# --------------------------------------------------------------------------------------------------------------
# 4. Synthetic job descriptions (gap: none). One per role, built from the role's catalogue requirements.
# --------------------------------------------------------------------------------------------------------------
def job_description_records():
    import sys
    backend = HERE.parents[2]
    sys.path.insert(0, str(backend))
    from app.data.catalog import use_source_bundle_for_tools

    cat = use_source_bundle_for_tools()
    out = []
    for role_id, role in cat.roles.items():
        reqs = cat.role_requirements(role_id) or {}
        required = list(reqs.get("required") or [])[:10]
        if reqs.get("options"):
            required.append("One of: " + ", ".join(reqs["options"]))
        preferred = list(reqs.get("preferred") or [])[:6]
        name = role.get("name") or role_id
        text = (f"{name}\n\nWe are hiring a {name} to join a product engineering team.\n\n"
                f"Requirements:\n" + "".join(f"- {s}\n" for s in required)
                + ("\nNice to have:\n" + "".join(f"- {s}\n" for s in preferred) if preferred else ""))
        out.append({"id": rid("jd", role_id), "role": role_id, "title": name, "text": text,
                    "required_skills": required, "preferred_skills": preferred, **META})
    return out


def main() -> None:
    fq, fa = fundamentals_records()
    files = {
        "behavioral_questions.jsonl": behavioral_records(),
        "fundamentals_questions.jsonl": fq,
        "fundamentals_reference_answers.jsonl": fa,
        "answer_evaluation_cases.jsonl": evaluation_records(),
        "job_descriptions.jsonl": job_description_records(),
    }
    for name, rows in files.items():
        with open(HERE / name, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{name}: {len(rows)}")


if __name__ == "__main__":
    main()
