"""Phase 3 dataset collection: inspect, normalise and QA 14 downloaded sources.

Run from anywhere with:  python -I normalize_and_qa.py
Reads only:  ./raw/**  (unmodified originals), the canonical question/answer files and the
Phase 1 staged candidate questions (read-only).
Writes only inside this folder: normalized/<slug>.jsonl, qa_accepted.jsonl, qa_rejected.jsonl,
qa_pending_review.jsonl, qa_stats.json, qa_report.md, source_inspection.md.

Not opened: quarantine_pending_privacy_review/, quarantine_pending_licence_check/.
techwolf_working_histories is counted/described only (no records normalised).
workrb is benchmark code: its contents are described, no records are produced.
"""
import csv
import difflib
import glob
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict

csv.field_size_limit(10 ** 9)
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
NORM = os.path.join(HERE, "normalized")
REPO_DATA = os.path.normpath(os.path.join(HERE, "..", "..", "sources"))
CANONICAL_Q = os.path.join(REPO_DATA, "questions", "canonical_questions.jsonl")
CANONICAL_A = os.path.join(REPO_DATA, "questions", "reference_answers.jsonl")
PHASE1_Q = os.path.normpath(os.path.join(HERE, "..", "dataset_expansion_2026-11-29", "merged", "candidate_questions.jsonl"))
CATALOGUE = os.path.normpath(os.path.join(HERE, "..", "dataset_discovery_phase2", "extended_source_catalogue.csv"))

COLLECTION_DATE = "2026-11-29"
VALID_ROLES = {"ai_engineer", "backend_developer", "data_analyst", "database_developer",
               "devops_cloud_engineer", "frontend_developer", "full_stack_developer",
               "java_developer", "machine_learning_engineer", "python_developer", "*"}
QUESTION_TYPES = {"technical_question", "behavioral_question"}
JACCARD_T = 0.8          # project standard
TSR_T = 0.95             # token-set ratio (difflib-based) secondary signal, only for Jaccard in [0.6, 0.8)

# --------------------------------------------------------------------------------------------
# Source metadata (licence / attribution re-read from each download's LICENSE/README/NOTICE)
# --------------------------------------------------------------------------------------------
SRC = {
    "thirty_seconds_of_interviews": dict(
        url="https://github.com/Chalarangelo/30-seconds-of-interviews", license="MIT",
        attribution="30-seconds-of-interviews, Copyright (c) 2018 Stefan Fejes and contributors, MIT License "
                    "(https://github.com/Chalarangelo/30-seconds-of-interviews). Reformatted into JSONL."),
    "fullstack_interview_questions": dict(
        url="https://github.com/ivankupach/fullstack-interview-questions", license="MIT",
        attribution="Fullstack Interview Questions & Answers, Copyright (c) 2026 Ivan Kupach, MIT License "
                    "(https://github.com/ivankupach/fullstack-interview-questions). Reformatted into JSONL."),
    "java_interview_qa": dict(
        url="https://github.com/ViacheslavChernyshov/java-interview-questions-and-answers", license="MIT",
        attribution="Java Interview Questions and Answers, Copyright (c) 2026 Viacheslav Chernyshov, MIT License "
                    "(https://github.com/ViacheslavChernyshov/java-interview-questions-and-answers). English files only; reformatted."),
    "codeprep_questions": dict(
        url="https://github.com/codeprepdev/codeprep-questions", license="CC-BY-4.0",
        attribution="Questions from CodePrep (https://codeprep.dev), CC-BY-4.0. Changed: reformatted into JSONL; "
                    "answer object rendered as text."),
    "llm_interview_hub": dict(
        url="https://github.com/KalyanKS-NLP/LLM-Interview-Questions-and-Answers-Hub", license="Apache-2.0",
        attribution="LLM Interview Questions and Answers Hub, authored by Kalyan KS, Apache License 2.0 "
                    "(https://github.com/KalyanKS-NLP/LLM-Interview-Questions-and-Answers-Hub). Modified: extracted Q/A, promo sections removed."),
    "rag_interview_hub": dict(
        url="https://github.com/KalyanKS-NLP/RAG-Interview-Questions-and-Answers-Hub", license="Apache-2.0",
        attribution="RAG Interview Questions and Answers Hub, authored by Kalyan KS, Apache License 2.0 "
                    "(https://github.com/KalyanKS-NLP/RAG-Interview-Questions-and-Answers-Hub). Modified: extracted Q/A, promo sections removed."),
    "amazon_leadership_principles": dict(
        url="https://github.com/design-gurus/amazon-leadership-principles", license="CC-BY-4.0",
        attribution="Adapted from Amazon Leadership Principles (https://github.com/design-gurus/amazon-leadership-principles) "
                    "by DesignGurus.io, licensed under CC BY 4.0. Changed: reformatted into JSONL records. "
                    "No endorsement by DesignGurus.io implied; no rights to DesignGurus/Grokking names or logos."),
    "skillspan": dict(
        url="https://huggingface.co/datasets/jjzha/skillspan", license="CC-BY-4.0",
        attribution="SkillSpan (Zhang, Jensen, Sonniks, Plank, NAACL 2022, doi:10.18653/v1/2022.naacl-main.366), CC-BY-4.0, "
                    "via https://huggingface.co/datasets/jjzha/skillspan. Reformatted."),
    "techwolf_skill_extraction_tech": dict(
        url="https://huggingface.co/datasets/TechWolf/skill-extraction-tech", license="CC-BY-4.0",
        attribution="Skill Extraction TECH (Decorte et al., RecSys-in-HR 2022, CEUR Vol-3218), CC-BY-4.0, "
                    "https://huggingface.co/datasets/TechWolf/skill-extraction-tech; extends SkillSpan TECH. Rows grouped per sentence."),
    "techwolf_skill_extraction_house": dict(
        url="https://huggingface.co/datasets/TechWolf/skill-extraction-house", license="CC-BY-4.0",
        attribution="Skill Extraction HOUSE (Decorte et al., RecSys-in-HR 2022, CEUR Vol-3218), CC-BY-4.0, "
                    "https://huggingface.co/datasets/TechWolf/skill-extraction-house; extends SkillSpan HOUSE. Rows grouped per sentence."),
    "mind_tech_ontology": dict(
        url="https://github.com/MIND-TechAI/MIND-tech-ontology", license="MIT",
        attribution="MIND Tech Skills & Concepts Ontology, Copyright (c) 2025 or-mihai-or-gheorghe, MIT License "
                    "(https://github.com/MIND-TechAI/MIND-tech-ontology). Reformatted."),
    "digiklausur_asag": dict(
        url="https://github.com/DigiKlausur/ASAG-Dataset", license="MPL-2.0",
        attribution="DigiKlausur ASAG-Dataset (Hochschule Bonn-Rhein-Sieg neural networks exam), MPL-2.0 "
                    "(https://github.com/DigiKlausur/ASAG-Dataset). Selected columns of asag_dataset.csv; MPL-2.0 requires "
                    "the covered file to stay available under MPL-2.0."),
}
NORMALISED_SLUGS = list(SRC.keys())
ALL_SLUGS = NORMALISED_SLUGS + ["workrb", "techwolf_working_histories"]

# --------------------------------------------------------------------------------------------
# Role rules (explicit, topic -> roles)
# --------------------------------------------------------------------------------------------
FE = ["frontend_developer", "full_stack_developer"]
BE = ["backend_developer", "full_stack_developer"]
DB = ["database_developer", "backend_developer", "full_stack_developer"]
OPS = ["devops_cloud_engineer"]
ROLE_RULES = {
    # 30s tags / fullstack folders / codeprep technologies
    "javascript": FE, "typescript": FE, "react": FE, "html": FE, "css": FE, "accessibility": FE,
    "frontend": FE, "nextjs": FE, "react-native": FE, "web-platform": FE,
    "node": BE, "nodejs": BE, "nestjs": BE, "backend": BE, "api": BE, "http-apis": BE,
    "microservices": BE, "system-design": BE, "security": ["frontend_developer", "backend_developer", "full_stack_developer"],
    "testing": ["frontend_developer", "backend_developer", "full_stack_developer"],
    "databases": DB, "postgres": DB, "databases-sql": DB + ["data_analyst"],
    "devops": OPS + ["backend_developer"], "aws": OPS,
    "python": ["python_developer", "backend_developer"],
    "ai-engineering": ["ai_engineer"],
    "llm": ["ai_engineer", "machine_learning_engineer"], "rag": ["ai_engineer"],
    "neural_networks": ["machine_learning_engineer", "ai_engineer"],
    "behavioral": ["*"],
}
JAVA_EXTRA = {"Databases SQL PostgreSQL": ["database_developer"], "Docker Kubernetes": ["devops_cloud_engineer"],
              "Transactions": ["database_developer"], "Hibernate JPA": ["database_developer"]}


def roles_for(topics, extra=()):
    out = []
    for t in topics:
        for r in ROLE_RULES.get(t, []):
            if r not in out:
                out.append(r)
    for r in extra:
        if r not in out:
            out.append(r)
    return out


# --------------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------------
def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def rid(slug, ref, content):
    return f"{slug}-{sha(ref + chr(10) + content)[:12]}"


MD_STRIP = re.compile(r"[`*_#>|~\[\]()]")


def norm_text(s):
    s = (s or "").lower()
    s = re.sub(r"https?://\S+", " ", s)
    s = MD_STRIP.sub(" ", s)
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def wordset(s):
    return frozenset(norm_text(s).split())


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def token_set_ratio(a, b):
    """fuzzywuzzy-style token-set ratio using difflib (rapidfuzz not installed)."""
    inter = " ".join(sorted(a & b))
    da = " ".join(sorted(a - b))
    db = " ".join(sorted(b - a))
    s1 = inter
    s2 = (inter + " " + da).strip()
    s3 = (inter + " " + db).strip()
    r = lambda x, y: difflib.SequenceMatcher(None, x, y).ratio()
    return max(r(s1, s2), r(s1, s3), r(s2, s3))


def base(slug, record_type, content, ref, topic=None, subtopic=None, difficulty="unknown",
         job_roles=None, reference_answer=None, **extra):
    m = SRC[slug]
    rec = {
        "record_id": rid(slug, ref, content),
        "record_type": record_type,
        "content": content,
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "job_roles": job_roles or [],
        "reference_answer": reference_answer,
        "source_name": slug,
        "source_url": m["url"],
        "license": m["license"],
        "attribution": m["attribution"],
        "source_type": "publicly_sourced",
        "collection_date": COLLECTION_DATE,
        "verification_status": "unverified",
        "review_status": "pending_review",
        "language": "en",
        "source_record_ref": ref,
    }
    rec.update(extra)
    return rec


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def rel(path):
    return os.path.relpath(path, RAW).replace("\\", "/")


def repo_root(slug):
    d = glob.glob(os.path.join(RAW, slug, "extracted", "*"))
    return [x for x in d if os.path.isdir(x)][0]


# --------------------------------------------------------------------------------------------
# Parsers
# --------------------------------------------------------------------------------------------
def parse_thirty_seconds():
    slug = "thirty_seconds_of_interviews"
    root = repo_root(slug)
    out = []
    dmap = {"0": "easy", "1": "medium", "2": "hard"}  # question-template.md: 0 easy, 1 intermediate, 2 hard
    for f in sorted(glob.glob(os.path.join(root, "questions", "*.md"))):
        t = read(f)
        m = re.search(r"^###\s+(.*?)\n(.*?)^####\s+Answer\s*\n(.*?)(?=^####\s+Good to hear|^#####\s+Additional links|<!--\s*tags)", t, re.S | re.M)
        if not m:
            continue
        q = m.group(1).strip()
        qcode = m.group(2).strip()
        content = q + ("\n\n" + qcode if qcode else "")
        ans = m.group(3).strip()
        gth = re.search(r"^####\s+Good to hear\s*\n(.*?)(?=^#####|<!--)", t, re.S | re.M)
        good = [re.sub(r"^\*\s*", "", l).strip() for l in (gth.group(1).splitlines() if gth else []) if l.strip().startswith("*")]
        tags = re.search(r"<!--\s*tags:\s*\((.*?)\)\s*-->", t)
        tags = [x.strip() for x in tags.group(1).split(",") if x.strip()] if tags else []
        fallback = None
        if not tags:  # documented fallback: language of the first code fence in the answer
            fm = re.search(r"```(js|javascript|html|css)", ans)
            if fm:
                tags = [{"js": "javascript"}.get(fm.group(1), fm.group(1))]
                fallback = "topic_inferred_from_code_fence_language"
        exp = re.search(r"<!--\s*expertise:\s*\((\d)\)\s*-->", t)
        diff = dmap.get(exp.group(1), "unknown") if exp else "unknown"
        out.append(base(slug, "technical_question", content, rel(f), topic=tags[0] if tags else None,
                        subtopic=",".join(tags[1:]) or None, difficulty=diff, job_roles=roles_for(tags),
                        reference_answer=ans, good_to_hear=good, source_tags=tags if not fallback else [],
                        **({"topic_rule": fallback} if fallback else {})))
    return out


def parse_fullstack():
    slug = "fullstack_interview_questions"
    root = repo_root(slug)
    out = []
    lv = {"Junior": "easy", "Middle": "medium", "Senior": "hard"}
    for f in sorted(glob.glob(os.path.join(root, "*", "README.md"))):
        folder = os.path.basename(os.path.dirname(f))
        t = read(f)
        lines = t.split("\n")
        section = None
        cur = None
        blocks = []
        for line in lines:
            if line.startswith("## ") and not line.startswith("## Table of contents"):
                section = line[3:].strip()
            m = re.match(r"^###\s+(\d+)\.\s+(.*)$", line)
            if m:
                cur = {"n": int(m.group(1)), "q": m.group(2).strip(), "section": section, "body": []}
                blocks.append(cur)
                continue
            if cur is not None:
                if line.startswith("## "):
                    cur = None
                    continue
                cur["body"].append(line)
        for b in blocks:
            body = "\n".join(b["body"])
            body = body.split("[↑ Back to top]")[0].strip()
            mm = re.match(r"^`[^`]*?(Junior|Middle|Senior)`\s*(.*?)\n", body + "\n")
            diff, tags = "unknown", []
            if mm:
                diff = lv[mm.group(1)]
                tags = re.findall(r"`#([^`]+)`", mm.group(2))
                body = body[mm.end():].strip()
            out.append(base(slug, "technical_question", b["q"], f"{rel(f)}#{b['n']}", topic=folder,
                            subtopic=b["section"], difficulty=diff, job_roles=roles_for([folder]),
                            reference_answer=body, source_tags=tags))
    return out


def parse_java():
    slug = "java_interview_qa"
    root = repo_root(slug)
    out = []
    smap = {1: "easy", 2: "medium", 3: "hard"}
    for d in sorted(glob.glob(os.path.join(root, "eng", "*"))):
        if not os.path.isdir(d):
            continue
        topic = re.sub(r"^\d+\.\s*", "", os.path.basename(d))
        nav = glob.glob(os.path.join(d, "00.*.md"))
        stars = {}
        if nav:
            for line in read(nav[0]).splitlines():
                m = re.match(r"^\|\s*\**(\d+)\**\s*\|", line)
                if not m:
                    continue
                st = re.search(r"\|\s*(⭐+)\s*\|", line)
                lv = re.search(r"\b(Junior|Middle|Senior)\b", line.split("](")[-1])  # level column (not the title)
                if st:
                    stars[int(m.group(1))] = len(st.group(1))
                elif lv:
                    stars[int(m.group(1))] = {"Junior": 1, "Middle": 2, "Senior": 3}[lv.group(1)]
        for f in sorted(glob.glob(os.path.join(d, "*.md"))):
            name = os.path.basename(f)
            if name.startswith("00.") or name == "README.md":
                continue
            num = int(re.match(r"(\d+)", name).group(1))
            t = read(f)
            m = re.match(r"\s*#\s+(.*?)\n(.*)", t, re.S)
            q = m.group(1).strip() if m else re.sub(r"^\d+\.\s*|\.md$", "", name)
            body = (m.group(2) if m else t).strip()
            body = re.sub(r"^-{3,}\s*", "", body).strip()
            out.append(base(slug, "technical_question", q, rel(f), topic=topic, subtopic=None,
                            difficulty=smap.get(stars.get(num), "unknown"),
                            job_roles=roles_for([], ["java_developer", "backend_developer"] + JAVA_EXTRA.get(topic, [])),
                            reference_answer=body))
    return out


def render_codeprep_answer(q):
    a = q.get("answer") or {}
    opts = {o["id"]: o["text"] for o in a.get("options", [])}
    parts = []
    if "correctOptionId" in a:
        parts.append("Correct option: " + opts.get(a["correctOptionId"], a["correctOptionId"]))
    if "correctOptionIds" in a:
        parts.append("Correct options: " + "; ".join(opts.get(i, i) for i in a["correctOptionIds"]))
    if "value" in a:
        parts.append("Answer: " + ("True" if a["value"] else "False"))
    if "expectedOutput" in a:
        parts.append("Expected output: " + str(a["expectedOutput"]))
    if "buggyLines" in a:
        parts.append("Buggy line(s): " + ", ".join(map(str, a["buggyLines"])))
    if "sampleAnswer" in a:
        parts.append(a["sampleAnswer"])
    if "back" in a:
        parts.append(a["back"])
    if q.get("explanation"):
        parts.append("Explanation: " + q["explanation"])
    return "\n\n".join(parts)


def parse_codeprep():
    slug = "codeprep_questions"
    root = repo_root(slug)
    f = os.path.join(root, "data", "questions.json")
    d = json.loads(read(f))
    dmap = {"intro": "easy", "easy": "easy", "medium": "medium", "hard": "hard", "expert": "hard"}
    out = []
    for q in d["questions"]:
        a = q.get("answer") or {}
        content = q["prompt"]
        if a.get("code"):
            content += "\n\n```" + (a.get("language") or "") + "\n" + a["code"] + "\n```"
        if a.get("options"):
            content += "\n\nOptions:\n" + "\n".join(f"{o['id']}) {o['text']}" for o in a["options"])
        out.append(base(slug, "technical_question", content, f"{rel(f)}#{q['id']}", topic=q["technology"],
                        subtopic=",".join(q.get("tags", [])) or None, difficulty=dmap.get(q.get("difficultyLabel"), "unknown"),
                        job_roles=roles_for([q["technology"]]), reference_answer=render_codeprep_answer(q),
                        question_format=q["type"], source_difficulty=f"{q.get('difficulty')}/{q.get('difficultyLabel')}"))
    return out


def parse_kalyan(slug, topic):
    root = repo_root(slug)
    out = []
    files = sorted(glob.glob(os.path.join(root, "Interview_QA", "QA_*.md")),
                   key=lambda p: int(re.search(r"QA_(\d+)", p).group(1)))
    for f in files:
        t = read(f)
        for m in re.finditer(r"^##\s+📌\s*Q(\d+):\s*(.*?)\n(.*?)(?=^##\s|\Z)", t, re.S | re.M):
            n, q, body = int(m.group(1)), m.group(2).strip(), m.group(3)
            body = re.sub(r"^\s*###\s+✅\s*Answer\s*", "", body.strip()).strip()
            body = re.sub(r"\n-{10,}\s*$", "", body).strip()
            out.append(base(slug, "technical_question", q, f"{rel(f)}#Q{n}", topic=topic, subtopic=None,
                            difficulty="unknown", job_roles=roles_for([topic]), reference_answer=body))
    return out


def parse_amazon():
    slug = "amazon_leadership_principles"
    root = repo_root(slug)
    out = []
    for f in sorted(glob.glob(os.path.join(root, "principles", "*.md"))):
        if os.path.basename(f) == "README.md":
            continue
        t = read(f)
        principle = re.match(r"\s*#\s+(.*)", t).group(1).strip()
        sec = {m.group(1).strip(): m.group(2).strip() for m in re.finditer(r"^##\s+(.*?)\n(.*?)(?=^##\s|\Z)", t, re.S | re.M)}
        hints = [re.sub(r"^-\s*", "", l).strip() for l in sec.get("What the interviewer listens for", "").splitlines() if l.strip().startswith("-")]
        weak_strong = sec.get("Weak and strong answers")
        for m in re.finditer(r"^(\d+)\.\s+(.*)$", sec.get("Questions", ""), re.M):
            out.append(base(slug, "behavioral_question", m.group(2).strip(), f"{rel(f)}#q{m.group(1)}", topic="behavioral",
                            subtopic=principle, difficulty="unknown", job_roles=["*"], reference_answer=None,
                            evaluation_hints=hints, weak_strong_answers=weak_strong))
        sa = sec.get("Sample answer")
        if sa:
            txt = "\n".join(re.sub(r"^>\s?", "", l) for l in sa.splitlines()).strip()
            out.append(base(slug, "reference_answer", txt, f"{rel(f)}#sample-answer", topic="behavioral",
                            subtopic=principle, difficulty="unknown", job_roles=["*"], reference_answer=None,
                            answers_question_group=f"{principle} (any of the 6 principle questions; not tied to one question)",
                            evaluation_hints=hints))
    return out


def bio_spans(tokens, tags):
    spans, cur = [], None
    for i, (tok, tg) in enumerate(zip(tokens, tags)):
        if tg == "B" or (tg == "I" and cur is None):
            if cur:
                spans.append(cur)
            cur = {"start": i, "end": i + 1, "text": tok}
        elif tg == "I":
            cur["end"] = i + 1
            cur["text"] += " " + tok
        else:
            if cur:
                spans.append(cur)
            cur = None
    if cur:
        spans.append(cur)
    return spans


def parse_skillspan():
    slug = "skillspan"
    out = []
    for split in ["train", "dev", "test"]:
        f = os.path.join(RAW, slug, f"{split}.json")
        for i, line in enumerate(read(f).splitlines()):
            if not line.strip():
                continue
            x = json.loads(line)
            content = " ".join(x["tokens"])
            out.append(base(slug, "skill_extraction", content, f"{rel(f)}#L{i + 1}", topic="skill_extraction",
                            subtopic=x.get("source"), difficulty="unknown", job_roles=["*"], reference_answer=None,
                            labels={"tokens": x["tokens"], "tags_skill": x["tags_skill"], "tags_knowledge": x["tags_knowledge"],
                                    "skill_spans": bio_spans(x["tokens"], x["tags_skill"]),
                                    "knowledge_spans": bio_spans(x["tokens"], x["tags_knowledge"]),
                                    "split": split, "doc_idx": x.get("idx"), "source_subset": x.get("source")}))
    return out


def parse_techwolf(slug):
    out = []
    for split in ["validation", "test"]:
        f = os.path.join(RAW, slug, f"{split}.csv")
        rows = list(csv.DictReader(open(f, encoding="utf-8", newline="")))
        groups = {}
        for i, r in enumerate(rows):
            g = groups.setdefault(r["sentence"], {"first_row": i + 2, "rows": []})
            g["rows"].append({"span": r["span"], "sub_span": r["sub_span"] or None, "label": r["label"], "csv_line": i + 2})
        for sent, g in groups.items():
            out.append(base(slug, "skill_extraction", sent, f"{rel(f)}#row{g['first_row']}", topic="skill_extraction",
                            subtopic="ESCO v1.1.0 span labels", difficulty="unknown", job_roles=["*"], reference_answer=None,
                            labels={"split": split, "spans": g["rows"]}))
    return out


def parse_mind():
    slug = "mind_tech_ontology"
    root = repo_root(slug)
    out = []
    for fname, kind in [("__aggregated_skills.json", "skill"), ("__aggregated_concepts.json", "concept")]:
        f = os.path.join(root, fname)
        for i, x in enumerate(json.loads(read(f))):
            sub = x.get("type") if kind == "skill" else x.get("category")
            if isinstance(sub, str):
                sub = [sub]
            out.append(base(slug, "ontology_entry", x["name"], f"{rel(f)}#{i}", topic=kind,
                            subtopic=",".join(sub or []) or None, difficulty="unknown", job_roles=["*"], reference_answer=None,
                            labels=x, type_field_was_string=isinstance(x.get("type"), str)))
    return out


def parse_digiklausur():
    slug = "digiklausur_asag"
    root = repo_root(slug)
    f = os.path.join(root, "asag_dataset.csv")
    out = []
    for i, r in enumerate(csv.DictReader(open(f, encoding="utf-8", newline=""))):
        q = r["question"].strip()
        out.append(base(slug, "candidate_response", q, f"{rel(f)}#row{i + 2}(index={r['']})", topic="neural_networks",
                        subtopic=f"exam question {r['question_id']}", difficulty="unknown", job_roles=roles_for(["neural_networks"]),
                        reference_answer=r["ref_answer"].strip(), question=q, question_id=int(r["question_id"]),
                        student_answer=r["student_answer"], human_score=int(r["grades_round"]),
                        score_scale={"min": 0, "max": 2, "meaning": "0 completely incorrect, 1 partially correct, 2 perfect answer",
                                     "grader": "single human judge (per README)"}))
    return out


# --------------------------------------------------------------------------------------------
# Inspection helpers (counts only, never prints personal data)
# --------------------------------------------------------------------------------------------
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w.])(?:\+\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?![\w.])")
EXAMPLE_DOMAINS = re.compile(r"@(?:[\w-]+\.)*(example|test|domain|email|mail|newmail|acme|company|yourdomain|foo|bar|localhost|[a-z]|site|corp|shop|app)\.", re.I)  # single-letter domains (a@b.com) are code placeholders
SOCIAL = re.compile(r"(?:twitter\.com|x\.com|linkedin\.com/in)/[\w-]+", re.I)
THIRD_PARTY = re.compile(r"\bcredit:|\b(openjdk|jdk|hotspot|postgresql|linux|cpython|chromium|v8)\b[^\n]{0,40}\bsource\b( code)?[^\n]{0,30}[:(]"
                         r"|excerpt from|reproduced from|quoted from|courtesy of|from wikipedia|\badapted from"
                         r"|(taken|copied) from (the )?(book|docs|documentation|article|wikipedia|stack ?overflow)|haykin", re.I)
UPSTREAM_CODE = re.compile(r"(//|#)[^\n]{0,20}\b(openjdk|hotspot|jdk source|postgresql source|cpython source)", re.I)
# Reference answers that read as textbook definitions (detected by manual reading of the 17 DigiKlausur reference answers)
DIGI_TEXTBOOK_QIDS = {1: "Haykin-style definition ('massively parallel distributed processor ... experiential knowledge')",
                      2: "Haykin-style neuron model (synapses / adder / activation function)",
                      9: "Haykin-style Widrow-Hoff (delta rule) wording"}


def privacy_scan(text):
    flags = []
    if not text:
        return flags
    emails = EMAIL.findall(text)
    real = [e for e in emails if not EXAMPLE_DOMAINS.search(e)]
    if real:
        flags.append("email_address")
    elif emails:
        flags.append("example_email_only")
    if PHONE.search(text):
        flags.append("phone_like_number")
    if SOCIAL.search(text):
        flags.append("social_profile_link")
    return flags


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_manifest():
    m = json.loads(read(os.path.join(RAW, "manifest_original_download.json")))
    res = {}
    for slug, v in m.items():
        ok = bad = missing = 0
        for fi in v["files"]:
            p = os.path.join(RAW, slug, os.path.basename(fi["file"]))
            if not os.path.exists(p):
                missing += 1
                continue
            if file_sha(p) == fi["sha256"] and os.path.getsize(p) == fi["bytes"]:
                ok += 1
            else:
                bad += 1
        res[slug] = {"files": len(v["files"]), "sha_ok": ok, "sha_mismatch": bad, "missing_in_raw": missing}
    return res


def inspect_extra():
    info = {}
    # workrb: describe only
    root = repo_root("workrb")
    tasks = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(root, "src", "workrb", "tasks", "*", "*.py"))
                   if not p.endswith("__init__.py"))
    data_files = [p for p in glob.glob(os.path.join(root, "**", "*"), recursive=True)
                  if p.lower().endswith((".csv", ".jsonl", ".parquet", ".tsv"))]
    hf = sorted(set(re.findall(r"huggingface\.co/datasets/[\w./-]+", "\n".join(read(p) for p in glob.glob(os.path.join(root, "src", "**", "*.py"), recursive=True)))))
    info["workrb"] = {"python_files": len(glob.glob(os.path.join(root, "**", "*.py"), recursive=True)),
                      "task_modules": tasks, "bundled_data_files": len(data_files), "hf_datasets_referenced_in_src": hf,
                      "readme_task_rows": len(re.findall(r"^\|\s*[A-Z][^|]*\|\s*`\w+`", read(os.path.join(root, "README.md")), re.M))}
    # working histories: counts and structure only, nothing normalised
    wh = {"splits": {}, "industries": Counter(), "experiences": Counter(), "total_experiences": 0,
          "email_hits": 0, "phone_hits": 0, "esco_uri_filled": 0}
    for split in ["train", "validation", "test"]:
        rows = list(csv.DictReader(open(os.path.join(RAW, "techwolf_working_histories", f"{split}.csv"), encoding="utf-8", newline="")))
        wh["splits"][split] = len(rows)
        for r in rows:
            wh["industries"][r["industry"]] += 1
            n = int(r["number_of_experiences"] or 0)
            wh["experiences"][n] += 1
            wh["total_experiences"] += n
            for k in range(17):
                txt = (r.get(f"title_{k}") or "") + " " + (r.get(f"description_{k}") or "")
                if EMAIL.search(txt):
                    wh["email_hits"] += 1
                if PHONE.search(txt):
                    wh["phone_hits"] += 1
                if r.get(f"ESCO_uri_{k}"):
                    wh["esco_uri_filled"] += 1
        wh["columns"] = len(rows[0]) if rows else 0
    wh["industries"] = dict(wh["industries"].most_common())
    wh["experiences"] = dict(sorted(wh["experiences"].items()))
    info["techwolf_working_histories"] = wh
    # file-level privacy scan of raw content for every normalised source (counts only)
    return info


def raw_counts():
    """Actual raw record counts as found in the downloads (independent of parsing success)."""
    c = {}
    r = repo_root("thirty_seconds_of_interviews")
    c["thirty_seconds_of_interviews"] = {"question_md_files": len(glob.glob(os.path.join(r, "questions", "*.md"))),
                                         "data/questions.json entries": len(json.loads(read(os.path.join(r, "data", "questions.json"))))}
    r = repo_root("fullstack_interview_questions")
    c["fullstack_interview_questions"] = {"### N. headings in topic READMEs": sum(len(re.findall(r"^###\s+\d+\.\s", read(f), re.M)) for f in glob.glob(os.path.join(r, "*", "README.md"))),
                                          "README total claim": 817}
    r = repo_root("java_interview_qa")
    eng = [f for f in glob.glob(os.path.join(r, "eng", "*", "*.md")) if not os.path.basename(f).startswith("00.")]
    c["java_interview_qa"] = {"eng question files": len(eng), "eng topic folders": len([d for d in glob.glob(os.path.join(r, "eng", "*")) if os.path.isdir(d)]),
                              "ru files (partial, ignored)": len(glob.glob(os.path.join(r, "ru", "**", "*.md"), recursive=True))}
    r = repo_root("codeprep_questions")
    d = json.loads(read(os.path.join(r, "data", "questions.json")))
    c["codeprep_questions"] = {"questions": len(d["questions"]), "questionCount field": d.get("questionCount")}
    for s in ["llm_interview_hub", "rag_interview_hub"]:
        r = repo_root(s)
        c[s] = {"Q headings in Interview_QA": sum(len(re.findall(r"^##\s+📌\s*Q\d+", read(f), re.M)) for f in glob.glob(os.path.join(r, "Interview_QA", "*.md"))),
                "README table rows": len(re.findall(r"^\|\s*Q?\d+\s*\|", read(os.path.join(r, "README.md")), re.M))}
    r = repo_root("amazon_leadership_principles")
    c["amazon_leadership_principles"] = {"question-bank numbered questions": len(re.findall(r"^\d+\.\s", read(os.path.join(r, "guides", "question-bank.md")), re.M)),
                                         "principle pages": len([f for f in glob.glob(os.path.join(r, "principles", "*.md")) if not f.endswith("README.md")]),
                                         "sample answers": sum("## Sample answer" in read(f) for f in glob.glob(os.path.join(r, "principles", "*.md")))}
    c["skillspan"] = {s: sum(1 for l in read(os.path.join(RAW, "skillspan", f"{s}.json")).splitlines() if l.strip()) for s in ["train", "dev", "test"]}
    for s in ["techwolf_skill_extraction_tech", "techwolf_skill_extraction_house"]:
        c[s] = {}
        for sp in ["validation", "test"]:
            rows = list(csv.DictReader(open(os.path.join(RAW, s, f"{sp}.csv"), encoding="utf-8", newline="")))
            c[s][f"{sp} span rows"] = len(rows)
            c[s][f"{sp} unique sentences"] = len({x["sentence"] for x in rows})
            c[s][f"{sp} LABEL NOT PRESENT"] = sum(x["label"] == "LABEL NOT PRESENT" for x in rows)
            c[s][f"{sp} UNDERSPECIFIED"] = sum(x["label"] == "UNDERSPECIFIED" for x in rows)
    r = repo_root("mind_tech_ontology")
    sk = json.loads(read(os.path.join(r, "__aggregated_skills.json")))
    c["mind_tech_ontology"] = {"skills": len(sk), "concepts": len(json.loads(read(os.path.join(r, "__aggregated_concepts.json")))),
                               "skills with 'type' as string not list": sum(isinstance(x.get("type"), str) for x in sk),
                               "relation links (sum of list fields)": sum(len(v) for x in sk for k, v in x.items() if isinstance(v, list) and k not in ("synonyms", "type"))}
    r = repo_root("digiklausur_asag")
    rows = list(csv.DictReader(open(os.path.join(r, "asag_dataset.csv"), encoding="utf-8", newline="")))
    c["digiklausur_asag"] = {"rows": len(rows), "questions": len({x["question_id"] for x in rows}),
                             "grade distribution": dict(Counter(x["grades_round"] for x in rows)),
                             "empty student answers": sum(not x["student_answer"].strip() for x in rows),
                             "student notebooks (not processed)": len(glob.glob(os.path.join(r, "notebooks", "*.ipynb")))}
    return c


def raw_privacy_scan():
    """Regex scan of the raw text of each normalised source. Returns counts only."""
    res = {}
    for slug in NORMALISED_SLUGS + ["techwolf_working_histories"]:
        if slug in ("skillspan", "techwolf_skill_extraction_tech", "techwolf_skill_extraction_house", "techwolf_working_histories"):
            files = glob.glob(os.path.join(RAW, slug, "*.json")) + glob.glob(os.path.join(RAW, slug, "*.csv"))
        else:
            root = repo_root(slug)
            files = [p for p in glob.glob(os.path.join(root, "**", "*"), recursive=True)
                     if p.lower().endswith((".md", ".json", ".csv", ".ipynb", ".txt")) and os.path.isfile(p)
                     and "package-lock" not in p and os.sep + "ru" + os.sep not in p]
        e = ex = ph = so = 0
        for p in files:
            t = open(p, encoding="utf-8", errors="replace").read()
            for m in EMAIL.findall(t):
                if EXAMPLE_DOMAINS.search(m):
                    ex += 1
                else:
                    e += 1
            ph += len(PHONE.findall(t))
            so += len(SOCIAL.findall(t))
        res[slug] = {"files_scanned": len(files), "non_example_emails": e, "example_domain_emails": ex,
                     "phone_like_numbers": ph, "social_profile_links": so}
    return res


# --------------------------------------------------------------------------------------------
# QA
# --------------------------------------------------------------------------------------------
REQUIRED = ["record_id", "record_type", "content", "topic", "difficulty", "job_roles", "source_name", "source_url",
            "license", "attribution", "source_type", "collection_date", "verification_status", "review_status",
            "language", "source_record_ref"]
PLACEHOLDER = re.compile(r"\b(todo|tbd|answer here|coming soon|to be added|work in progress|lorem ipsum)\b", re.I)
CONTEXT_DEP = re.compile(r"\b(this|the following|below) (snippet|code|puzzle|program|query|output)\b|what does this .{0,40}(print|log|output|return)", re.I)
DOMAIN_KW = {
    "frontend": (re.compile(r"\b(css|html|dom|browser|react|jsx|aria|flexbox|selector)\b", re.I), {"frontend_developer", "full_stack_developer"}),
    "database": (re.compile(r"\b(sql|postgres\w*|mysql|index(es)?|transaction|isolation level|join|mvcc|vacuum)\b", re.I), {"database_developer", "backend_developer", "data_analyst", "full_stack_developer", "java_developer"}),
    "devops": (re.compile(r"\b(docker|kubernetes|k8s|terraform|ci/cd|helm|pod)\b", re.I), {"devops_cloud_engineer", "backend_developer", "java_developer"}),
    "ml": (re.compile(r"\b(neural|gradient|llm|transformer|embedding|fine-tun\w*|rag|backprop\w*)\b", re.I), {"ai_engineer", "machine_learning_engineer"}),
}


def strip_for_len(a):
    a = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", a)        # images
    a = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", a)       # links -> text
    a = re.sub(r"https?://\S+", " ", a)
    a = re.sub(r"<[^>]+>", " ", a)
    return re.sub(r"\s+", " ", a).strip()


def answer_problems(a):
    if a is None or not a.strip():
        return "empty_reference_answer"
    plain = strip_for_len(a)
    if re.fullmatch(r"(\s*!\[[^\]]*\]\([^)]*\)\s*)+", a.strip()):
        return "reference_answer_image_only"
    no_links = re.sub(r"\[[^\]]*\]\([^)]*\)|https?://\S+", " ", a).strip()
    if len(re.sub(r"\W", "", no_links)) < 10 and re.search(r"https?://|\]\(", a):
        return "reference_answer_only_link"
    if len(plain) < 20:
        return "reference_answer_too_short"
    if PLACEHOLDER.search(a) and len(plain) < 200:
        return "reference_answer_placeholder"
    return None


def truncated_suspect(a):
    if not a:
        return False
    s = a.rstrip()
    if s.endswith("```") or s.endswith("|"):
        return False
    return s.endswith("...") or bool(re.search(r"[A-Za-z0-9,]$", s)) and not re.search(r"\n\s*[-*\d]", s[-200:])


def load_existing():
    texts = []
    for path, key in [(CANONICAL_Q, "question"), (CANONICAL_A, "question"), (PHASE1_Q, "question")]:
        n = 0
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    x = json.loads(line)
                    if x.get(key):
                        texts.append((os.path.basename(path), x[key]))
                        n += 1
    uniq = {}
    for src, t in texts:
        k = norm_text(t)
        if k and k not in uniq:
            uniq[k] = src
    return uniq


def run_qa(records, existing):
    accepted, rejected, pending = [], [], []
    ex_keys = existing
    ex_sets = [(wordset(k), k) for k in ex_keys]
    ex_by_len = defaultdict(list)
    for s, k in ex_sets:
        ex_by_len[len(s)].append((s, k))
    seen_exact = {}
    seen_q_sets = []           # accepted/pending phase3 question sets for near-dup within
    seen_skill = {}
    nd_method = Counter()
    for r in records:
        reasons, pend, flags = [], [], []
        rt = r["record_type"]
        # missing fields
        miss = [k for k in REQUIRED if r.get(k) in (None, "", [])]
        if rt == "candidate_response":
            miss += [k for k in ("question", "reference_answer", "human_score", "score_scale") if r.get(k) in (None, "")]
        if miss:
            reasons.append("missing_fields:" + ",".join(miss))
        # role relevance
        if not r["job_roles"] or any(x not in VALID_ROLES for x in r["job_roles"]):
            reasons.append("no_valid_role")
        # attribution / licence
        if not r.get("attribution") or not r.get("license"):
            reasons.append("missing_attribution_or_license")
        key = norm_text(r["content"])
        if not key and rt != "skill_extraction":
            reasons.append("empty_content")
        # privacy
        for fld in ("content", "reference_answer", "student_answer"):
            for p in privacy_scan(r.get(fld) or ""):
                if p in ("email_address", "phone_like_number"):
                    pend.append(f"privacy_{p}_in_{fld}")
                else:
                    flags.append(f"{p}_in_{fld}")
        if rt in QUESTION_TYPES:
            # answer validity (only for sources that ship answers)
            if r["source_name"] != "amazon_leadership_principles":
                prob = answer_problems(r.get("reference_answer"))
                if prob:
                    reasons.append(prob)
                if truncated_suspect(r.get("reference_answer")):
                    flags.append("answer_ends_without_terminal_punctuation")
                if r.get("reference_answer") and re.search(r"!\[[^\]]*\]\(", r["reference_answer"]):
                    flags.append("answer_references_image")
            if CONTEXT_DEP.search(r["content"]) and "```" not in r["content"]:
                pend.append("question_context_incomplete_code_only_in_answer")
            if THIRD_PARTY.search(r.get("reference_answer") or ""):
                pend.append("possible_third_party_content_in_answer")
            elif UPSTREAM_CODE.search(r.get("reference_answer") or ""):
                flags.append("code_comment_cites_upstream_source")
            if r["source_name"] == "codeprep_questions" and r.get("question_format") == "TRUE_FALSE":
                flags.append("statement_not_question_true_false_format")
            # topic sanity: content clearly in one domain but roles do not cover it
            hits = [d for d, (rx, roles) in DOMAIN_KW.items() if rx.search(r["content"])]
            if r["job_roles"] != ["*"] and hits and all(not (DOMAIN_KW[d][1] & set(r["job_roles"])) for d in hits):
                flags.append("topic_role_mismatch_suspect:" + ",".join(hits))
            # duplicates
            if key in ex_keys:
                reasons.append(f"exact_duplicate_of_existing({ex_keys[key]})")
            elif key in seen_exact:
                reasons.append(f"exact_duplicate_within_phase3({seen_exact[key]})")
            else:
                ws = wordset(r["content"])
                n = len(ws)
                best = (0.0, None, None)
                for L in range(int(n * 0.6), int(n / 0.6) + 2 if n else 1):
                    for s, k in ex_by_len.get(L, ()):
                        j = jaccard(ws, s)
                        if j >= 0.6 and j > best[0]:
                            best = (j, k, "existing")
                for s, ref in seen_q_sets:
                    if 0.6 * n <= len(s) <= n / 0.6 + 1:
                        j = jaccard(ws, s)
                        if j >= 0.6 and j > best[0]:
                            best = (j, ref, "phase3")
                if best[1] is not None:
                    other = wordset(best[1]) if best[2] == "existing" else dict((x[1], x[0]) for x in seen_q_sets)[best[1]]
                    method = None
                    if best[0] >= JACCARD_T:
                        method = "jaccard"
                    elif token_set_ratio(ws, other) >= TSR_T:
                        method = "token_set_ratio"
                    if method:
                        nd_method[(best[2], method)] += 1
                        pend.append(f"near_duplicate_of_{best[2]}({method}; jaccard={best[0]:.2f})")
                        r["near_duplicate_of"] = best[1] if best[2] == "phase3" else best[1][:200]
                seen_q_sets.append((ws, r["record_id"]))
            seen_exact.setdefault(key, r["record_id"])
        elif rt == "reference_answer":
            prob = answer_problems(r["content"])
            if prob:
                reasons.append(prob)
            pend.append("exemplar_answer_linked_to_principle_not_question")
        elif rt == "skill_extraction":
            lab = json.dumps(r["labels"].get("spans") or [r["labels"].get("tags_skill"), r["labels"].get("tags_knowledge")], sort_keys=True)
            sk = (r["source_name"], key, lab)
            toks = r["content"].split()
            if toks and all(re.fullmatch(r"<[A-Z_]+>|[\W_]+", t) for t in toks):
                reasons.append("placeholder_or_punctuation_only_sentence")
            elif sk in seen_skill:
                reasons.append(f"exact_duplicate_sentence_and_labels_within_source({seen_skill[sk]})")
            seen_skill.setdefault(sk, r["record_id"])
            if r["source_name"].startswith("techwolf"):
                flags.append("sentence_derived_from_skillspan")
        elif rt == "ontology_entry":
            sk = (r["source_name"], r["topic"], r["content"].strip().lower())  # exact name; norm_text would merge C/C++
            if sk in seen_skill:
                reasons.append(f"duplicate_ontology_name({seen_skill[sk]})")
            seen_skill.setdefault(sk, r["record_id"])
            if r.get("type_field_was_string"):
                flags.append("source_type_field_is_string_not_list")
        elif rt == "candidate_response":
            sa = (r.get("student_answer") or "").strip()
            if not sa:
                reasons.append("empty_student_answer")
            elif len(sa) < 20:
                flags.append("short_student_answer")
            if r["question_id"] in DIGI_TEXTBOOK_QIDS:
                pend.append("reference_answer_likely_textbook_wording(" + DIGI_TEXTBOOK_QIDS[r["question_id"]] + ")")
            flags.append("student_exam_work_consent_not_documented")
        out = dict(r)
        out["qa_flags"] = sorted(set(flags))
        if reasons:
            out["qa_status"] = "rejected"
            out["qa_reasons"] = reasons + pend
            rejected.append(out)
        elif pend:
            out["qa_status"] = "pending_review"
            out["qa_reasons"] = pend
            pending.append(out)
        else:
            out["qa_status"] = "accepted"
            out["qa_reasons"] = []
            accepted.append(out)
    return accepted, rejected, pending, nd_method


# --------------------------------------------------------------------------------------------
# Reports
# --------------------------------------------------------------------------------------------
def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def catalogue_counts():
    out = {}
    if not os.path.exists(CATALOGUE):
        return out
    rows = list(csv.DictReader(open(CATALOGUE, encoding="utf-8-sig", newline="")))
    keys = {"thirty_seconds_of_interviews": "30-seconds-of-interviews", "fullstack_interview_questions": "Fullstack Interview",
            "java_interview_qa": "Java interview questions and answers", "codeprep_questions": "CodePrep",
            "llm_interview_hub": "LLM-Interview-Questions", "rag_interview_hub": "RAG-Interview-Questions",
            "amazon_leadership_principles": "Amazon Leadership", "skillspan": "SkillSpan (HF",
            "techwolf_skill_extraction_tech": "TechWolf skill-extraction-tech", "techwolf_skill_extraction_house": "TechWolf skill-extraction-tech",
            "mind_tech_ontology": "MIND Tech", "workrb": "WorkRB", "techwolf_working_histories": "anonymous-working-histories",
            "digiklausur_asag": "DigiKlausur"}
    for slug, k in keys.items():
        for r in rows:
            if k in r["name"]:
                out[slug] = r["record_count"]
                break
    return out


def md_table(headers, rows):
    s = "| " + " | ".join(headers) + " |\n|" + "|".join("---" for _ in headers) + "|\n"
    for r in rows:
        s += "| " + " | ".join(str(x) for x in r) + " |\n"
    return s


GAP_PATTERNS = {
    "frontend (HTML/CSS/browser/React)": re.compile(r"\b(css|html|dom|browser|react|accessibility|aria)\b", re.I),
    "operating systems": re.compile(r"\b(operating system|kernel|scheduler|scheduling|virtual memory|paging|page fault|context switch|deadlock|semaphore|mutex|system call|syscall|file descriptor|process vs\.? thread|process and thread)\b", re.I),
    "DBMS theory (normalisation/ACID/indexing/transactions)": re.compile(r"\b(normal form|normali[sz]ation|acid|b-?tree|index(es|ing)?|isolation level|transaction|mvcc|query plan|explain)\b", re.I),
    "data analysis (pandas/statistics/BI)": re.compile(r"\b(pandas|statistic\w*|hypothesis test|a/b test|dashboard|power bi|tableau|excel|regression)\b", re.I),
}


def main():
    os.makedirs(NORM, exist_ok=True)
    parsers = {
        "thirty_seconds_of_interviews": parse_thirty_seconds, "fullstack_interview_questions": parse_fullstack,
        "java_interview_qa": parse_java, "codeprep_questions": parse_codeprep,
        "llm_interview_hub": lambda: parse_kalyan("llm_interview_hub", "llm"),
        "rag_interview_hub": lambda: parse_kalyan("rag_interview_hub", "rag"),
        "amazon_leadership_principles": parse_amazon, "skillspan": parse_skillspan,
        "techwolf_skill_extraction_tech": lambda: parse_techwolf("techwolf_skill_extraction_tech"),
        "techwolf_skill_extraction_house": lambda: parse_techwolf("techwolf_skill_extraction_house"),
        "mind_tech_ontology": parse_mind, "digiklausur_asag": parse_digiklausur,
    }
    all_recs = []
    per_norm = {}
    for slug in NORMALISED_SLUGS:
        recs = parsers[slug]()
        ids = Counter(r["record_id"] for r in recs)
        assert all(v == 1 for v in ids.values()), f"record_id collision in {slug}"
        write_jsonl(os.path.join(NORM, f"{slug}.jsonl"), recs)
        per_norm[slug] = len(recs)
        all_recs.extend(recs)

    existing = load_existing()
    accepted, rejected, pending, nd_method = run_qa(all_recs, existing)
    write_jsonl(os.path.join(HERE, "qa_accepted.jsonl"), accepted)
    write_jsonl(os.path.join(HERE, "qa_rejected.jsonl"), rejected)
    write_jsonl(os.path.join(HERE, "qa_pending_review.jsonl"), pending)

    # ---- statistics
    stats = {"existing_unique_question_texts": len(existing), "near_dup_by_method": {f"{a}/{b}": v for (a, b), v in nd_method.items()},
             "sources": {}}
    by = defaultdict(lambda: {"accepted": [], "rejected": [], "pending": []})
    for lst, k in [(accepted, "accepted"), (rejected, "rejected"), (pending, "pending")]:
        for r in lst:
            by[r["source_name"]][k].append(r)
    for slug in NORMALISED_SLUGS:
        b = by[slug]
        everything = b["accepted"] + b["rejected"] + b["pending"]
        rej_reasons = Counter(re.sub(r"\(.*", "", x["qa_reasons"][0]) for x in b["rejected"])
        pend_reasons = Counter(re.sub(r"\(.*", "", y) for x in b["pending"] for y in x["qa_reasons"])
        flags = Counter(re.sub(r":.*", "", f) for x in everything for f in x["qa_flags"])
        is_q = any(x["record_type"] in QUESTION_TYPES for x in everything)
        new_unique = None
        if is_q:
            new_unique = sum(1 for x in b["accepted"] + b["pending"] if x["record_type"] in QUESTION_TYPES
                             and not any(y.startswith("near_duplicate_of_existing") for y in x["qa_reasons"]))
        stats["sources"][slug] = {
            "normalised": per_norm[slug], "accepted": len(b["accepted"]), "rejected": len(b["rejected"]),
            "pending": len(b["pending"]), "rejected_by_reason": dict(rej_reasons), "pending_by_reason": dict(pend_reasons),
            "flags": dict(flags), "new_unique_vs_canonical_phase1": new_unique,
            "record_types": dict(Counter(x["record_type"] for x in everything)),
            "difficulty": dict(Counter(x["difficulty"] for x in everything)),
            "unknown_difficulty_share": round(sum(x["difficulty"] == "unknown" for x in everything) / max(1, len(everything)), 3),
            "roles_accepted": dict(Counter(ro for x in b["accepted"] for ro in x["job_roles"])),
            "topics": dict(Counter(x["topic"] for x in everything).most_common(25)),
        }
    stats["raw_counts"] = raw_counts()
    stats["catalogue_counts"] = catalogue_counts()
    stats["manifest_verification"] = verify_manifest()
    stats["raw_privacy_scan"] = raw_privacy_scan()
    stats["extra"] = inspect_extra()
    usable_q = [x for x in accepted + pending if x["record_type"] in QUESTION_TYPES]
    stats["gap_hits_in_accepted_plus_pending_questions"] = {g: sum(1 for x in usable_q if rx.search(x["content"])) for g, rx in GAP_PATTERNS.items()}
    stats["role_coverage_accepted_questions"] = dict(Counter(ro for x in accepted if x["record_type"] in QUESTION_TYPES for ro in x["job_roles"]))
    stats["totals"] = {"normalised": len(all_recs), "accepted": len(accepted), "rejected": len(rejected), "pending": len(pending)}
    with open(os.path.join(HERE, "qa_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    write_reports(stats)
    print(json.dumps(stats["totals"]))
    for s, v in stats["sources"].items():
        print(s, v["normalised"], v["accepted"], v["rejected"], v["pending"], v["new_unique_vs_canonical_phase1"])


# --------------------------------------------------------------------------------------------
# Markdown reports (findings text for Phase 1 is hand-written from reading each download)
# --------------------------------------------------------------------------------------------
FINDINGS = {
    "thirty_seconds_of_interviews": [
        "Identity: README/package.json and LICENSE (MIT, Copyright (c) 2018 Stefan Fejes); downloaded from Chalarangelo/30-seconds-of-interviews (README badges point at the 30-seconds org).",
        "Structure: questions/*.md (### question, #### Answer, #### Good to hear, ##### Additional links, <!-- tags --> and <!-- expertise: 0|1|2 --> comments; template defines 0 easy / 1 intermediate / 2 hard). data/questions.json is a build artifact holding only 103 entries; 6 Q/A md files are missing from it, so the md files are the source of truth.",
        "Third-party content: one answer (accessibility-aria) carries 'Credit: W3C ARIA 1.1 Combobox example' for its code sample (W3C document licence, not MIT); several answers link to StackOverflow but quote no text. Flagged via the third-party heuristic.",
        "Privacy: no personal data in content (author credit only).",
        "Limits: dated (2018-2022 era, pre-React 19), frontend/JavaScript only.",
    ],
    "fullstack_interview_questions": [
        "Identity: README title 'Fullstack Interview Questions & Answers', LICENSE MIT Copyright (c) 2026 Ivan Kupach; repo ivankupach/fullstack-interview-questions.",
        "Structure: 18 topic folders, each README.md has '### N. question' blocks with a level badge (Junior/Middle/Senior), #hashtags, a markdown answer and '[Back to top]'; 155 Mermaid .mmd + 156 PNG diagrams referenced by answers (images not imported, the answer text keeps the image links).",
        "No statement of copying from third parties. Very new repo (2026) with highly uniform style; AI-assisted authorship is plausible but cannot be verified, so nothing is labelled ai_generated; content stays 'publicly_sourced' and 'unverified'.",
        "Privacy: no personal data found (regex scan; example-domain emails in code samples only).",
    ],
    "java_interview_qa": [
        "Identity: README 'Java Interview Questions and Answers', LICENSE MIT Copyright (c) 2026 Viacheslav Chernyshov.",
        "Structure: eng/<N. Topic>/<NN. Title>.md, one question per file, answers in three layers (Junior/Middle/Senior + 'Interview Cheat Sheet' + tricky questions); per-topic '00. Section Navigator.md' gives 1-3 star difficulty used for the difficulty mapping (1 easy, 2 medium, 3 hard). Titles are topic phrases ('Why String is Immutable'), not always question sentences.",
        "Only English (eng/) was used. ru/ is partial on disk (Windows path-length extraction failure) and was ignored; the ua/ folder referenced by README is not present in the extracted tree.",
        "No third-party copying statement in README/LICENSE, but answers embed code labelled as OpenJDK/HotSpot or PostgreSQL source excerpts "
        "(OpenJDK is GPL-2.0 with Classpath Exception, not MIT): explicit 'source:'/'excerpt from' cases go to pending review, other "
        "'// OpenJDK ...' code comments are flagged (code_comment_cites_upstream_source). Answers are very long (whole file bodies incl. "
        "related-question link footers); quality and accuracy unverified.",
    ],
    "codeprep_questions": [
        "Identity: README 'CodePrep Open Interview Questions', LICENSE CC-BY-4.0 full text, data/questions.json metadata license CC-BY-4.0, attribution 'CodePrep - https://codeprep.dev'.",
        "Required attribution line (README): 'Questions from CodePrep (https://codeprep.dev), CC-BY-4.0.' This line is used verbatim in every record plus a change note.",
        "Structure: one JSON object with 110 questions across 11 technologies, 7 formats (MCQ_SINGLE, MCQ_MULTI, TRUE_FALSE, CODE_OUTPUT, FIND_THE_BUG, SHORT_ANSWER, FLASHCARD), difficulty 1-5 (intro/easy -> easy, medium -> medium, hard/expert -> hard). The answer object is rendered deterministically into reference_answer text (correct option text / value / expected output + verbatim explanation).",
        "README says the sample is 'regenerated from the same source' / 'generated from the upstream bank'; how the upstream bank was authored is not stated (AI generation cannot be excluded, not verifiable). Quiz formats (MCQ/TF) are not open interview questions; flagged.",
    ],
    "llm_interview_hub": [
        "Identity: README '100+ LLM interview questions', LICENSE Apache-2.0; each file starts 'Authored by Kalyan KS' with Twitter/LinkedIn links (author attribution, kept out of records).",
        "Structure: Interview_QA/QA_a-b.md, '## Q<n>: question' + '### Answer'; promotional sections (newsletter, toolkit, book with discount code) stripped. README advertises a paid book with the same questions; the free repo content is what the Apache-2.0 licence covers.",
        "Apache-2.0 obligations: keep a copy of the licence, state changes (done in attribution), no NOTICE file present.",
        "Within-source duplicate: Q11 and Q34 are the identical question.",
    ],
    "rag_interview_hub": [
        "Identity: README '100+ RAG interview questions', LICENSE Apache-2.0, same author/format as the LLM hub.",
        "Structure: 105 Q/A in Interview_QA; README table has 105 rows (README wording sometimes differs slightly from the file heading, file heading used).",
    ],
    "amazon_leadership_principles": [
        "Identity: README/NOTICE.md: Copyright DesignGurus.io, created by Arslan Ahmad; LICENSE CC-BY-4.0.",
        "NOTICE restrictions: licence covers only the free repo content (principle pages, question bank, cheat sheets), not paid DesignGurus courses; no rights to DesignGurus/Grokking names or logos; attribution must not suggest endorsement. Required credit: 'Adapted from Amazon Leadership Principles (link) by DesignGurus.io, licensed under CC BY 4.0' plus a statement of changes - used verbatim.",
        "Trademark: 'Amazon' and the leadership-principle names are Amazon's; the questions themselves are generic STAR prompts. Do not present the data as Amazon material.",
        "Structure: 16 principle pages, each with 6 questions (=96, same as guides/question-bank.md), 'What the interviewer listens for' bullets (kept as evaluation_hints), a weak/strong table and ONE sample STAR answer per principle (16 exemplar answers, not tied to a single question -> pending review).",
    ],
    "skillspan": [
        "Identity: HF card jjzha/skillspan (license cc-by-4.0), citation Zhang et al. NAACL 2022.",
        "Structure: JSON-lines sentences with tokens + BIO tags_skill + tags_knowledge, idx (document) and source tech|house; README counts train 4800 / dev 3174 / test 3569 match the files exactly.",
        "Third-party content: sentences are from real job postings (StackOverflow job ads = tech, STAR = house) anonymised by the authors with placeholders (<ORGANIZATION>, <ADDRESS>, <LOCATION>, ...). The CC-BY-4.0 grant comes from the dataset authors; underlying posting text belongs to the advertisers.",
        "Normalised one record per sentence; sentences without any skill/knowledge tag are kept as negatives; placeholder-only sentences and exact (sentence+labels) duplicates are rejected.",
    ],
    "techwolf_skill_extraction_tech": [
        "Identity: HF card TechWolf/skill-extraction-tech (cc-by-4.0), Decorte et al. RecSys-in-HR 2022; extension of SkillSpan TECH with ESCO v1.1.0 labels.",
        "Structure: CSV span rows (sentence, span, sub_span, label incl. 'LABEL NOT PRESENT' and 'UNDERSPECIFIED'); grouped into one record per sentence (labels.spans). Sentences overlap SkillSpan by design.",
        "README contact email is the dataset maintainer's published contact (not content).",
    ],
    "techwolf_skill_extraction_house": [
        "Identity/structure as the TECH subset but for SkillSpan HOUSE. Contains non-tech postings (healthcare, etc.), so it is less relevant for software roles.",
    ],
    "mind_tech_ontology": [
        "Identity: README 'Tech Skills & Concepts Ontology by MIND', LICENSE MIT Copyright (c) 2025 or-mihai-or-gheorghe.",
        "Structure: __aggregated_skills.json (3333 skills with synonyms, type, implies*, domains, patterns...) and __aggregated_concepts.json (974 concepts with synonyms, category); per-category files duplicate the aggregate. README stats (3333 skills / 974 concepts / 10897 relations) - skills and concepts match exactly; relation count computed differently (see raw counts).",
        "Data quality: some 'type' values are strings instead of lists (flagged).",
    ],
    "workrb": [
        "Identity: README 'WorkRB', LICENSE Apache-2.0, NOTICE 'Techwolf WorkRB, Copyright 2025 Techwolf BV'.",
        "Contents: Python benchmark code only (tasks, metrics, models, tests); no bundled dataset files. Tasks download data at runtime from ESCO and HF datasets (see list); each dataset keeps its own licence. No records produced.",
    ],
    "techwolf_working_histories": [
        "Identity: HF card TechWolf/anonymous-working-histories, cc-by-4.0; card title says 'Structured Anonymous Career Paths extracted from Resumes' while pretty_name says 'Synthetic ESCO skill sentences' (card inconsistency).",
        "Structure: wide CSV, one row per career path, up to 17 experiences each with uuid/title/description/start/end/ESCO_uri/ESCO_title; industry column with 24 values that match the categories of a public scraped resume dataset (provenance of the underlying resumes not documented - possible third-party origin).",
        "Treated as personal-data-adjacent: counted and described only, no normalisation, status pending_privacy_review.",
    ],
    "digiklausur_asag": [
        "Identity: README 'ASAG-Dataset ... exam of neural network course ... University of Applied Sciences Bonn-Rhein-Sieg', 38 students x 17 questions = 646, single human grader, integer 0/1/2; LICENSE MPL-2.0 (a code licence applied to data; file-level copyleft: redistributed copies of the covered file must stay MPL-2.0).",
        "Structure: asag_dataset.csv (question, student_answer, grades_round, ref_answer + NLP features); grades.csv (per pseudonymous exam id usbNN); 39 student notebooks (not processed).",
        "Third-party wording: reference answers for Q1, Q2 and Q9 closely follow standard textbook definitions (Haykin, 'Neural Networks'); flagged pending.",
        "Privacy: students identified only by pseudonymous ids (usbNN) in grades.csv/notebook filenames; no emails found; consent for publishing student exam answers is not documented in the README.",
    ],
}


def write_reports(st):
    S = st["sources"]
    rc, cat, man, priv, extra = st["raw_counts"], st["catalogue_counts"], st["manifest_verification"], st["raw_privacy_scan"], st["extra"]
    # ---------------- source_inspection.md
    L = ["# Phase 3 source inspection (2026-11-29)\n",
         "All counts below were computed by `normalize_and_qa.py` from the files in `raw/`. Licence and attribution text was re-read from each download. "
         "Privacy counts are regex hits only (emails, phone-like numbers, social-profile links); no values are printed anywhere. "
         "Quarantined folders were not opened.\n",
         "## Download integrity (manifest sha256)\n",
         md_table(["source", "files in manifest", "sha256 ok", "mismatch", "missing in raw/"],
                  [[k, v["files"], v["sha_ok"], v["sha_mismatch"], v["missing_in_raw"]] for k, v in man.items()
                   if k in ALL_SLUGS]),
         "\nMismatch/missing for zipped repos means the manifest path basename differs from the zip in raw/ (checked by basename only); treat as 'not verified', not as corruption.\n"]
    for slug in ALL_SLUGS:
        L.append(f"## {slug}\n")
        if slug in SRC:
            L.append(f"- URL: {SRC[slug]['url']}  \n- Licence: {SRC[slug]['license']}\n")
        L.append(f"- Phase 2 catalogue stated count: {cat.get(slug, 'not found')}\n")
        if slug in rc:
            L.append("- Actual raw counts: " + "; ".join(f"{k}: {v}" for k, v in rc[slug].items()) + "\n")
        if slug in priv:
            L.append("- Raw privacy scan: " + "; ".join(f"{k}: {v}" for k, v in priv[slug].items()) + "\n")
        for f in FINDINGS.get(slug, []):
            L.append(f"- {f}\n")
        if slug == "workrb":
            w = extra["workrb"]
            L.append(f"- Python files: {w['python_files']}; task modules: {', '.join(w['task_modules'])}; bundled data files: {w['bundled_data_files']}; README task rows: {w['readme_task_rows']}\n")
            L.append(f"- HF datasets referenced in src: {', '.join(w['hf_datasets_referenced_in_src']) or 'none'}\n")
        if slug == "techwolf_working_histories":
            w = extra["techwolf_working_histories"]
            L.append(f"- Career paths per split: {w['splits']} (total {sum(w['splits'].values())}); total experiences: {w['total_experiences']}; columns: {w['columns']}; experiences with ESCO uri: {w['esco_uri_filled']}\n")
            L.append(f"- Email-like hits in titles/descriptions: {w['email_hits']}; phone-like hits: {w['phone_hits']}\n")
            L.append(f"- Experiences per path: {w['experiences']}\n- Industries ({len(w['industries'])}): {w['industries']}\n")
            L.append("- Status: pending_privacy_review (not normalised).\n")
        L.append("\n")
    L.append("## Not processed\n\n- quarantine_pending_privacy_review/ (Djinni real CVs/JDs) and quarantine_pending_licence_check/ (Mohler, original README states no licence): not opened.\n")
    open(os.path.join(HERE, "source_inspection.md"), "w", encoding="utf-8").write("".join(L))

    # ---------------- qa_report.md
    T = st["totals"]
    R = ["# Phase 3 QA report (2026-11-29)\n\n",
         f"Totals: normalised {T['normalised']}, accepted {T['accepted']}, rejected {T['rejected']}, pending review {T['pending']}. "
         f"Existing unique question texts compared against (canonical_questions + reference_answers questions + Phase 1 candidate_questions, normalised): {st['existing_unique_question_texts']}.\n\n",
         "All records: source_type=publicly_sourced, verification_status=unverified, review_status=pending_review. Nothing is labelled ai_generated or human_reviewed. "
         "`accepted` means 'passed automatic QA', not 'reviewed'.\n\n",
         "## Method\n\n",
         "- Exact duplicate: lower-case, URLs/markdown/punctuation removed, whitespace collapsed; checked against existing data (reject) and earlier Phase 3 records (reject later copy).\n",
         f"- Near duplicate: word-set Jaccard >= {JACCARD_T} (project standard), plus difflib token-set ratio >= {TSR_T} for pairs with Jaccard in [0.6, 0.8) (rapidfuzz not installed). Near duplicates go to pending review. Counts by method: {st['near_dup_by_method']}.\n",
         "- Invalid reference answers (reject): empty, < 20 chars after removing links/images/HTML, link-only, image-only, placeholder words (TODO, TBD, 'answer here') in short answers. Truncation is a flag only (heuristic: ends without terminal punctuation).\n",
         "- Pending: possible third-party content (Credit:/Source:/adapted from/... or known textbook wording), privacy hits (non-example emails, phone-like numbers), near duplicates, questions whose code is only in the answer, exemplar answers not tied to one question.\n",
         "- Roles: explicit topic->role rules in `ROLE_RULES`/`JAVA_EXTRA` of the script; 30s files without tags fall back to the language of the first answer code fence (topic_rule field); '*' only for behavioral; skill/ontology records are role-agnostic resources and get '*'. No valid role -> reject.\n",
         "- Difficulty: only mapped from source levels (30s expertise 0/1/2, fullstack Junior/Middle/Senior, Java navigator stars 1/2/3, CodePrep intro+easy/medium/hard+expert); otherwise unknown.\n",
         "- Skill extraction: placeholder-only sentences and identical (sentence + labels) duplicates within a source are rejected; TechWolf sentences overlap SkillSpan by design (flag only).\n",
         "- DigiKlausur: empty student answers (all graded 0) rejected; Q1/Q2/Q9 pending (textbook wording in reference answer).\n\n",
         "## Per-source summary\n\n",
         md_table(["source", "raw records (as found)", "normalised", "accepted", "rejected", "pending", "new unique vs canonical+Phase1", "unknown difficulty"],
                  [[s, "; ".join(f"{k}: {v}" for k, v in rc.get(s, {}).items()), v["normalised"], v["accepted"], v["rejected"], v["pending"],
                    v["new_unique_vs_canonical_phase1"] if v["new_unique_vs_canonical_phase1"] is not None else "n/a (no comparable existing set)",
                    f"{v['unknown_difficulty_share']:.0%}"] for s, v in S.items()]),
         "\n'new unique' = accepted + pending questions that are not exact or near duplicates of existing data and not exact duplicates within Phase 3 (near duplicates within Phase 3 are still counted once each).\n\n",
         "Not normalised: workrb (code only, 0 records), techwolf_working_histories (2164 career paths, pending_privacy_review).\n\n"]
    for s, v in S.items():
        R.append(f"### {s}\n\n")
        R.append(f"- Record types: {v['record_types']}\n- Difficulty: {v['difficulty']}\n- Rejected by reason: {v['rejected_by_reason'] or 'none'}\n"
                 f"- Pending by reason: {v['pending_by_reason'] or 'none'}\n- Flags (not blocking): {v['flags'] or 'none'}\n"
                 f"- Roles (accepted): {v['roles_accepted']}\n- Topics: {v['topics']}\n\n")
    R.append("## Role coverage of accepted questions (all sources)\n\n" + md_table(["role", "accepted questions"], sorted(st["role_coverage_accepted_questions"].items(), key=lambda x: -x[1])) + "\n")
    R.append("## Remaining gaps\n\nKeyword hits in accepted+pending question text:\n\n" + md_table(["area", "questions"], st["gap_hits_in_accepted_plus_pending_questions"].items()) + "\n")
    R.append("- Frontend: covered by 30s, fullstack (frontend/javascript/typescript/react/nextjs) and CodePrep; Angular/Vue absent.\n"
             "- Operating systems: essentially absent (only incidental hits such as Java threads/mutexes); needs a dedicated licensed source.\n"
             "- DBMS: fullstack databases/postgres + Java SQL/Transactions/Hibernate give practical coverage; formal theory (normal forms, relational algebra) is thin.\n"
             "- data_analyst: only CodePrep databases-sql maps to it; no pandas/statistics/BI interview source.\n"
             "- python_developer: only 10 CodePrep questions.\n"
             "- Behavioral answers: only 16 DesignGurus exemplar STAR answers (per principle, pending); no graded behavioral answers.\n"
             "- Evaluation data: DigiKlausur gives 607 human-graded short answers for 17 ML questions (single grader, 0-2); no graded answers for software-engineering questions. Mohler (data structures) remains quarantined for licence.\n"
             "- Difficulty: LLM/RAG hubs, Amazon LP and DigiKlausur have no source difficulty (unknown).\n\n")
    R.append("## Licence / copyright notes\n\n"
             "- MIT (30s, fullstack, Java, MIND) and Apache-2.0 (LLM/RAG hubs): keep licence text and copyright notice with redistributed data; Apache requires a change statement (in attribution).\n"
             "- CC-BY-4.0 (CodePrep, DesignGurus, SkillSpan, TechWolf): attribution string stored per record; DesignGurus NOTICE forbids implying endorsement and grants no trademark rights; Amazon trademarks are not licensed by anyone here.\n"
             "- MPL-2.0 (DigiKlausur): file-level copyleft on asag_dataset.csv; derived JSONL should be distributed under MPL-2.0 too.\n"
             "- Third-party text: SkillSpan/TechWolf sentences come from real job ads; DigiKlausur reference answers partly follow a textbook; one 30s answer credits W3C for a code sample; Java answers quote OpenJDK (GPL-2.0+CE) / PostgreSQL source fragments. AI-assisted authorship of fullstack/Java/CodePrep cannot be verified.\n")
    open(os.path.join(HERE, "qa_report.md"), "w", encoding="utf-8").write("".join(R))


if __name__ == "__main__":
    sys.exit(main())
