"""Transparent skill-evidence model for Stage 1.

Every role skill is classified as one of:

* ``explicit``   the resume names the skill (or a registered alias of it).
* ``equivalent`` the resume names a specific instance of the skill
                 (Kafka is a message queue; PostgreSQL is SQL).
* ``implied``    the resume shows related work that suggests, but does not prove,
                 the skill (GraphQL/REST work suggests API experience, not proven
                 API *design* expertise).
* ``none``       no supporting evidence (reported as missing).

Confidence depends on *where* the evidence appears: use in a project or work
experience is stronger than a skills-list mention. Repeated mentions do not add
confidence (only the strongest hit counts). Every match keeps the matched phrase,
section, source item and a human-readable reason; no evidence text is ever invented.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

# Confidence for an explicit mention, by section of the resume.
SECTION_CONFIDENCE: Dict[str, float] = {
    "projects": 0.95,
    "experience": 0.95,
    "achievements": 0.85,
    "summary": 0.82,
    "activities": 0.80,   # volunteering / leadership: real, but not project or employment evidence
    "certifications": 0.80,
    "skills": 0.75,       # listed but not demonstrated
    "education": 0.70,
    "general": 0.70,      # unsectioned text
}
SECTION_LABEL = {
    "projects": "Projects", "experience": "Work Experience", "achievements": "Achievements",
    "activities": "Activities & Leadership",
    "summary": "Summary", "certifications": "Certifications", "skills": "Skills",
    "education": "Education", "general": "General Resume",
}
# Upper bounds for indirect evidence; implied evidence stays below the match threshold (0.72)
# so it is reported as a partial match, never as a confirmed skill.
EQUIVALENT_MAX = 0.85
IMPLIED_MAX = 0.65
# Indirect evidence outside Projects/Work is discounted; a skills-list entry most of all (listed, not shown).
INDIRECT_SECTION_FACTOR: Dict[str, float] = {"projects": 1.0, "experience": 1.0, "skills": 0.85}
PRACTICAL_SECTION_KEYS = {"projects", "experience"}

# Short or common-word skill names need case-sensitive, context-checked matching.
# "go live", "go ahead", "Go-to person" ... are English, not the Go language.
# "Go-based"/"Go-powered" are the language; only "Go-to"/"Go-getter"... after a hyphen are English.
_GO_NEGATIVE = re.compile(
    r"^(?:-(?:to|getter|ahead|live|between)\b|\s+(?:to|live|ahead|through|back|over|beyond|out|on|into|forward|for)\b)"
)
# Whole-word context terms (substring checks matched "in charge", "chemistry", "ci/cd", "American Express").
_C_CONTEXT = re.compile(
    r"\b(?:programming|language|languages|embedded|firmware|drivers?|kernel|compilers?|pointers?|python|java|rust|"
    r"assembly|microcontrollers?|linux|posix|memory management|malloc|(?:written|coded|programmed|implemented) in)\b"
    r"|c\+\+|c#",
    re.IGNORECASE,
)
# "Express" next to other server-side technology is the framework; "express interest" is English.
_EXPRESS_CONTEXT = re.compile(
    r"\b(?:node(?:\.?js)?|nestjs|nest\.js|javascript|typescript|mongo(?:db)?|apis?|rest(?:ful)?|servers?|routes?|"
    r"routing|middleware|backend|mern|mean stack)\b",
    re.IGNORECASE,
)


def ambiguous_match_ok(canonical: str, text: str, start: int, end: int) -> bool:
    """Reject matches of ambiguous short skill names that are ordinary words in context."""
    token = text[start:end]
    key = canonical.strip().lower()
    after = text[end:end + 24]
    before = text[max(0, start - 2):start]
    if key == "go":
        if token.lower() == "golang":
            return True
        return token == "Go" and not _GO_NEGATIVE.match(after)
    if key == "r":
        # "R" must be the capital letter, not R&D / R's, and used in a programming context.
        if token != "R" or after[:1] in ("&", "'", "’", "-") or before.endswith("&"):
            return False
        window = text[max(0, start - 60):end + 60].lower()
        return any(w in window for w in (",", "programming", "rstudio", "statistic", "language", "tidyverse", "ggplot", "shiny"))
    if key == "c":
        # "Section C", "grade C", "Plan C" are letters; the language appears in a programming context.
        if token != "C" or after[:1] in ("+", "#", "&", "-", "'", "’"):
            return False
        window = text[max(0, start - 50):start] + " " + text[end:end + 50]
        return bool(_C_CONTEXT.search(window))
    if key in ("ts", "typescript") and token.lower() == "ts":
        return token == "TS"
    if key == "react" and token.lower() == "react":
        # "react quickly to incidents" is a verb; the library is written with a capital R.
        return token != "react"
    if key == "node.js" and token.lower() == "node":
        # "a cluster of 10 nodes", "graph node": the runtime is written "Node" (or Node.js / NodeJS).
        return token == "Node"
    if key in ("express.js", "express") and token.lower() == "express":
        before_text = text[max(0, start - 60):start]
        if re.search(r"\bamerican\s*$", before_text, re.IGNORECASE):
            return False                       # American Express is a company
        window = before_text + " " + text[end:end + 60]
        return token == "Express" and bool(_EXPRESS_CONTEXT.search(window))
    if key == "rest api" and token.lower() == "rest":
        # "the rest of the team" is English; the architectural style is written "REST".
        return token == "REST"
    return True


@dataclass
class EvidenceHit:
    section: str          # canonical section key
    source: str           # project/company/item title
    snippet: str          # resume text containing the match (verbatim)
    phrase: str           # the matched phrase
    evidence_type: str    # explicit | equivalent | implied
    confidence: float
    reason: str

    @property
    def section_label(self) -> str:
        return SECTION_LABEL.get(self.section, self.section.title())


def section_key(name: str) -> str:
    n = (name or "").strip().lower()
    for key in SECTION_CONFIDENCE:
        if key in n:
            return key
    if "work" in n or "employment" in n:
        return "experience"
    return "general"


# A phrase starting with a letter/digit must not continue another token. A preceding "." also
# counts: "js" inside "Vue.js"/"Node.js" is part of a library name, not a JavaScript mention.
WORD_PREFIX = r"(?<![A-Za-z0-9.])"


def skill_variants(name: str) -> set:
    """Spelling variants of a canonical skill name that mean the same thing.

    "Next.js" <-> "nextjs" <-> "next js"; "Scikit-Learn" <-> "scikit learn"; "Vue" -> "vue.js", "vuejs".
    Only mechanical spelling variants -- never a different technology.
    """
    base = (name or "").strip().lower()
    if not base:
        return set()
    out = {base}
    if base.endswith(".js"):
        stem = base[:-3]
        out |= {stem + "js", stem + " js"}
    elif re.fullmatch(r"[a-z][a-z0-9]{2,}", base) and base in _JS_FRAMEWORKS:
        out |= {base + ".js", base + "js", base + " js"}
    if "-" in base:
        out |= {base.replace("-", " "), base.replace("-", "")}
    return out


# Single-word framework names that are commonly written with a ".js" suffix.
_JS_FRAMEWORKS = {"vue", "react", "angular", "ember", "svelte", "nuxt", "nest", "backbone", "three", "d3", "express", "next", "node"}


def phrase_pattern(phrase: str, plural: bool = True) -> re.Pattern:
    """Whole-word pattern; trailing partial words (e.g. 'load balanc') may extend.

    ``plural`` allows "-s/-es" endings for concept phrases (microservices, containers). It is off for named
    technologies: "nodes" is not Node.js.
    """
    prefix = WORD_PREFIX if phrase[:1].isalnum() else ""
    if phrase.endswith("balanc"):
        suffix = ""
    elif phrase[-1:].isalnum():
        suffix = (r"(?:s|es)?" if plural else "") + r"(?![A-Za-z0-9])"
    else:
        suffix = ""
    return re.compile(prefix + re.escape(phrase) + suffix, re.IGNORECASE)


# Named-technology categories in the catalogue. Their names never take plural endings in evidence.
TECHNOLOGY_CATEGORIES = {"language", "framework", "database", "tool", "library"}


def skill_category(name: str) -> str:
    """Catalogue category of a skill ("" when unknown or the catalogue is not loaded)."""
    try:
        from app.data.catalog import get_catalog

        low = (name or "").strip().lower()
        for s in get_catalog().skills.values():
            if str(s.get("name", "")).lower() == low:
                return str(s.get("category") or "")
    except Exception:
        return ""
    return ""


# A title is: optional seniority, at most three qualifier words, ONE singular title noun, then optionally a
# separator followed by company / dates / location. Plurals ("senior engineers") describe other people.
_TITLE_LINE = re.compile(
    r"^(?:(?:senior|junior|lead|principal|staff|sr\.?|jr\.?|associate|chief|head of)\s+)?"
    r"(?:[A-Za-z/+&.\-]+\s+){0,3}?(?:developer|engineer|programmer|architect|analyst|scientist|consultant|intern)\b"
    r"(?!s\b)(?P<tail>\s*(?:,|\||@|-|–|\bat\b).{0,70})?$",
    re.IGNORECASE,
)
# Verbs that describe work. A line containing one is a description, even if it starts with a title noun.
_WORK_VERB = re.compile(
    r"\b(?:built|building|develop(?:ed|ing)|design(?:ed|ing)|implement(?:ed|ing)|creat(?:ed|ing)|led|leading|"
    r"wrote|writing|ship(?:ped|ping)|migrat(?:ed|ing)|maintain(?:ed|ing)|deploy(?:ed|ing)|optimi[sz](?:ed|ing)|"
    r"reduc(?:ed|ing)|improv(?:ed|ing)|automat(?:ed|ing)|integrat(?:ed|ing)|own(?:ed|ing)|onboard(?:ed|ing)|"
    r"mentor(?:ed|ing)|support(?:ed|ing)|programmed|launch(?:ed|ing)|architected|refactor(?:ed|ing)|scal(?:ed|ing)|"
    r"test(?:ed|ing)|using|with|years?|experience)\b",
    re.IGNORECASE,
)


_TECH_PATTERN_CACHE: Dict[int, Optional[re.Pattern]] = {}


def _tech_pattern() -> Optional[re.Pattern]:
    """One compiled whole-word pattern of catalogue skill names/aliases (3+ chars), cached per loaded catalogue."""
    try:
        from app.data.catalog import get_catalog

        catalog = get_catalog()
    except Exception:
        return None
    key = id(catalog)
    if key not in _TECH_PATTERN_CACHE:
        terms = set()
        for s in catalog.skills.values():
            for t in [s.get("name", ""), *(s.get("aliases") or [])]:
                t = (t or "").strip().lower()
                if len(t) >= 3:
                    terms.add(t)
        try:  # common technologies outside the catalogue (Kafka, Spark, Airflow ...)
            from app.resume_processing.ai_insights import EXTRA_TECHNOLOGIES

            terms |= {t.lower() for t in EXTRA_TECHNOLOGIES if len(t) >= 3}
        except Exception:
            pass
        alternation = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
        _TECH_PATTERN_CACHE.clear()
        _TECH_PATTERN_CACHE[key] = re.compile(rf"(?<![a-z0-9])(?:{alternation})(?![a-z0-9])") if terms else None
    return _TECH_PATTERN_CACHE[key]


def looks_like_job_title(text: str) -> bool:
    """A short line that is only a job title (headline or employment line) and describes no work.

    "Senior Backend Developer, Example Corp (2021 - Present)" is a title. These are NOT titles and stay evidence:
    "Backend engineer at Acme building microservices in Go" (work verb), "Onboarded new engineers | wrote ..."
    (plural, verb), "Data Engineer - Kafka, Spark, Airflow" (the tail names technologies).
    """
    t = (text or "").strip()
    if not t or len(t) > 110 or len(t.split()) > 12 or _WORK_VERB.search(t):
        return False
    m = _TITLE_LINE.match(t)
    if not m:
        return False
    tail = (m.group("tail") or "").lower()
    pattern = _tech_pattern() if tail else None
    if pattern is not None and pattern.search(tail):
        return False
    return True


def iter_resume_units(candidate) -> Iterable[Tuple[str, str, str]]:
    """Yield (section_key, source_title, text) for every bullet/description, then loose sentences.

    Job titles ("Senior Backend Developer, Example Corp", or a headline under the name) are never yielded:
    a title says what someone was called, not what they did, so it cannot prove a technical skill.
    Project titles are kept (a project name such as "React dashboard" describes what was built).
    """
    parsed = getattr(candidate, "parsed_resume", None)
    seen = set()
    skipped = set()
    if parsed:
        for sec_name, sec in parsed.sections.items():
            key = section_key(sec_name)
            for item in sec.items:
                title = item.title if item.title and item.title.lower() != sec_name.lower() else SECTION_LABEL.get(key, sec_name.title())
                units = list(item.bullet_points or [item.description])
                # Experience headers are skipped only when they ARE job titles. When an entry has no header line,
                # the parser stores its first bullet as the title; that text describes work and must stay evidence.
                if item.title and key == "experience" and looks_like_job_title(item.title):
                    skipped.add(item.title.strip())
                elif item.title and item.title not in units:
                    units = [item.title] + units
                for text in units:
                    text = (text or "").strip()
                    if not text or (key == "experience" and looks_like_job_title(text)):
                        skipped.add(text)
                        continue
                    if (key, text) not in seen:
                        seen.add((key, text))
                        yield key, title, text
        for sentence in parsed.all_sentences:
            s = (sentence or "").strip()
            if s in skipped or looks_like_job_title(s):
                continue
            if not any(sentence == t for (_, t) in seen):
                yield "general", "Resume", sentence
    elif getattr(candidate, "raw_text", ""):
        for line in candidate.raw_text.splitlines():
            if line.strip():
                yield "general", "Resume", line.strip()
LEGACY_ASSOCIATIONS: Dict[str, List[Tuple[str, float]]] = {
    "machine learning": [
        ("classification model", 0.94),
        ("regression model", 0.94),
        ("predictive model", 0.92),
        ("trained model", 0.90),
        ("xgboost", 0.93),
        ("random forest", 0.93),
        ("scikit-learn", 0.92),
        ("churn prediction", 0.90),
        ("machine learning", 0.95),
        ("ml", 0.92),
        ("rag", 0.92),
        ("retrieval-augmented generation", 0.95),
        ("embeddings", 0.92),
        ("chromadb", 0.90),
        ("hugging face", 0.92),
        ("langgraph", 0.92),
    ],
    "supervised learning": [
        ("classification", 0.90),
        ("regression", 0.90),
        ("labeled data", 0.85),
        ("supervised", 0.95),
    ],
    "unsupervised learning": [
        ("clustering", 0.92),
        ("k-means", 0.92),
        ("pca", 0.90),
        ("dimensionality reduction", 0.90),
    ],
    "classification": [
        ("classification", 0.95),
        ("classifier", 0.95),
        ("churn prediction", 0.88),
        ("fraud detection", 0.88),
        ("sentiment analysis", 0.85),
        ("logistic regression", 0.90),
        ("xgboost", 0.85),
    ],
    "regression": [
        ("regression", 0.95),
        ("price prediction", 0.85),
        ("forecasting", 0.85),
        ("linear regression", 0.90),
    ],
    "deep learning": [
        ("neural network", 0.92),
        ("cnn", 0.90),
        ("rnn", 0.90),
        ("lstm", 0.90),
        ("transformer", 0.92),
        ("pytorch", 0.93),
        ("tensorflow", 0.93),
    ],
    "feature engineering": [
        ("feature engineering", 0.95),
        ("feature extraction", 0.92),
        ("preprocessing", 0.85),
        ("data normalization", 0.85),
        ("one-hot encoding", 0.90),
    ],
    "model training": [
        ("model training", 0.95),
        ("trained a", 0.90),
        ("trained model", 0.92),
        ("training model", 0.90),
        ("fine-tuned", 0.90),
        ("hyperparameter tuning", 0.88),
    ],
    "model evaluation": [
        ("roc-auc", 0.92),
        ("f1-score", 0.92),
        ("precision", 0.85),
        ("recall", 0.85),
        ("cross-validation", 0.90),
        ("accuracy of", 0.85),
        ("confusion matrix", 0.90),
    ],
    "data preprocessing": [
        ("preprocessing", 0.95),
        ("data cleaning", 0.92),
        ("cleaned data", 0.90),
        ("imputation", 0.88),
        ("data transformation", 0.88),
    ],
    "state management": [
        ("redux", 0.95),
        ("state management", 0.95),
        ("context api", 0.90),
        ("zustand", 0.90),
        ("vuex", 0.90),
        ("mobx", 0.90),
    ],
    "component architecture": [
        ("component", 0.92),
        ("components", 0.92),
        ("single page application", 0.90),
        ("spa", 0.88),
        ("reusable ui", 0.88),
        ("react", 0.85),
    ],
    "asynchronous javascript": [
        ("async", 0.92),
        ("await", 0.92),
        ("promises", 0.95),
        ("promises", 0.95),
        ("event loop", 0.95),
        ("fetch", 0.85),
        ("axios", 0.85),
    ],
    "dom": [
        ("dom", 0.95),
        ("document object model", 0.95),
        ("virtual dom", 0.92),
        ("event handling", 0.85),
    ],
    "responsive web design": [
        ("responsive", 0.95),
        ("mobile-first", 0.92),
        ("media queries", 0.90),
        ("flexbox", 0.88),
        ("grid layout", 0.88),
    ],
    "rest api": [
        ("rest api", 0.95),
        ("restful", 0.95),
        ("endpoints", 0.85),
        ("fastapi", 0.90),
        ("express", 0.90),
        ("postman", 0.85),
    ],
    "microservices": [
        ("microservice", 0.95),
        ("microservices", 0.95),
        ("distributed services", 0.88),
        ("event-driven", 0.85),
        ("grpc", 0.90),
        ("service-oriented", 0.85),
    ],
    "database management": [
        ("sql", 0.88),
        ("postgresql", 0.90),
        ("mongodb", 0.90),
        ("mysql", 0.90),
        ("database", 0.90),
        ("schema design", 0.92),
        ("indexing", 0.88),
    ],
    "authentication": [
        ("jwt", 0.92),
        ("oauth", 0.92),
        ("authentication", 0.95),
        ("auth", 0.90),
        ("login", 0.85),
    ],
    "authorization": [
        ("rbac", 0.92),
        ("authorization", 0.95),
        ("permissions", 0.88),
        ("roles and permissions", 0.90),
    ],
    "ci/cd": [
        ("ci/cd", 0.95),
        ("continuous integration", 0.95),
        ("continuous deployment", 0.95),
        ("pipeline", 0.85),
        ("github actions", 0.92),
        ("jenkins", 0.92),
    ],
    "containerization": [
        ("docker", 0.95),
        ("container", 0.92),
        ("containers", 0.92),
        ("kubernetes", 0.92),
        ("k8s", 0.90),
    ],
    "infrastructure as code": [
        ("terraform", 0.95),
        ("ansible", 0.92),
        ("cloudformation", 0.92),
        ("iac", 0.95),
    ],
    "data analysis": [
        ("data analysis", 0.95),
        ("exploratory data analysis", 0.95),
        ("eda", 0.92),
        ("analyzed data", 0.90),
        ("insights", 0.85),
    ],
    "data visualization": [
        ("visualization", 0.95),
        ("dashboard", 0.92),
        ("matplotlib", 0.92),
        ("seaborn", 0.92),
        ("power bi", 0.95),
        ("tableau", 0.95),
        ("charts", 0.85),
    ],
    "data structures": [
        ("data structures", 0.95),
        ("trees", 0.85),
        ("graphs", 0.85),
        ("hash tables", 0.88),
        ("leetcode", 0.85),
    ],
    "algorithms": [
        ("algorithms", 0.95),
        ("dynamic programming", 0.90),
        ("sorting", 0.85),
        ("time complexity", 0.88),
    ],
    "object oriented programming": [
        ("oop", 0.95),
        ("object-oriented", 0.95),
        ("object oriented", 0.95),
        ("classes and objects", 0.90),
        ("inheritance", 0.88),
        ("polymorphism", 0.88),
    ],
    "api design": [
        ("api design", 0.95),
        ("api-first", 0.95),
        ("modular, api-first", 0.95),
        ("rest apis", 0.90),
        ("rest api", 0.90),
        ("swagger", 0.90),
        ("openapi", 0.90),
        ("graphql", 0.84),
        ("grpc", 0.84),
        ("api gateway", 0.86),
    ],
    "problem solving": [
        ("problem solving", 0.95),
        ("leetcode", 0.92),
        ("data structures and algorithms", 0.92),
        ("coding interview", 0.90),
        ("solved 300+", 0.92),
        ("competitive programming", 0.92),
    ],
    "software development": [
        ("software development", 0.95),
        ("developing an", 0.90),
        ("developed", 0.88),
        ("application development", 0.92),
    ],
    "network security": [
        ("firewall", 0.90),
        ("ids", 0.90),
        ("ips", 0.90),
        ("network security", 0.95),
        ("vpn", 0.90),
    ],
    "threat detection": [
        ("threat detection", 0.95),
        ("vulnerability assessment", 0.95),
        ("penetration testing", 0.92),
        ("security audit", 0.88),
    ],
    # --- Implied evidence for common backend/engineering concepts ---------
    "message queues": [
        ("message queue", 0.90), ("message broker", 0.88), ("rabbitmq", 0.88), ("kafka", 0.88),
        ("amazon sqs", 0.86), ("pub/sub", 0.84), ("celery", 0.80), ("amqp", 0.86),
    ],
    "sql": [
        ("sql", 0.92), ("postgresql", 0.85), ("mysql", 0.85), ("sql server", 0.88), ("sqlite", 0.80),
        ("relational database", 0.82), ("query optimization", 0.82), ("stored procedure", 0.84),
    ],
    "concurrency": [
        ("concurrency", 0.92), ("distributed lock", 0.85), ("multithreading", 0.86), ("multi-threading", 0.86),
        ("goroutine", 0.84), ("thread pool", 0.84), ("race condition", 0.84), ("asyncio", 0.80),
        ("mutex", 0.84), ("parallel processing", 0.80),
    ],
    "backend development": [
        ("backend engineer", 0.88), ("backend developer", 0.90), ("back-end", 0.84), ("backend services", 0.86),
        ("server-side", 0.84), ("microservices", 0.80),
    ],
    "server-side programming": [
        ("server-side", 0.88), ("backend engineer", 0.84), ("backend developer", 0.84), ("node.js", 0.80),
        ("nestjs", 0.80), ("django", 0.80), ("spring boot", 0.80), ("fastapi", 0.80), ("express", 0.78),
    ],
    "http": [
        ("http", 0.92), ("rest api", 0.82), ("restful", 0.82), ("grpc", 0.78), ("websocket", 0.80),
    ],
    "crud operations": [
        ("crud", 0.92), ("rest api", 0.78), ("restful", 0.78),
    ],
    "server architecture": [
        ("microservices", 0.82), ("distributed system", 0.84), ("domain-driven design", 0.82),
        ("load balanc", 0.82), ("system design", 0.82), ("event-driven", 0.80),
    ],
    "caching": [
        ("cache", 0.88), ("caching", 0.92), ("redis", 0.82), ("memcached", 0.84), ("cdn", 0.78),
    ],
}


# Curated indirect-evidence rules: concept -> specific instances (equivalent) and related work (implied).
# These take precedence over LEGACY_ASSOCIATIONS for the listed concepts.
EVIDENCE_RULES: Dict[str, Dict[str, List[Tuple[str, float]]]] = {
    "message queues": {
        "equivalent": [("message queue", 0.85), ("message broker", 0.85), ("rabbitmq", 0.85), ("kafka", 0.85),
                       ("amazon sqs", 0.85), ("activemq", 0.85), ("amqp", 0.82), ("pub/sub", 0.80)],
        "implied": [("celery", 0.6), ("event-driven", 0.55)],
    },
    "sql": {
        "equivalent": [("postgresql", 0.85), ("mysql", 0.85), ("sql server", 0.85), ("sqlite", 0.80),
                       ("oracle database", 0.85), ("t-sql", 0.85), ("pl/sql", 0.85), ("mariadb", 0.85)],
        "implied": [("relational database", 0.6), ("query optimization", 0.6)],
    },
    "concurrency": {
        "equivalent": [("multithreading", 0.85), ("multi-threading", 0.85), ("thread pool", 0.82), ("mutex", 0.82),
                       ("goroutine", 0.82), ("distributed lock", 0.80), ("race condition", 0.80),
                       ("asyncio", 0.78), ("parallel processing", 0.75)],
        "implied": [("async/await", 0.55), ("asynchronous", 0.5)],
    },
    "backend development": {
        # Job titles ("Backend Developer") are not used: titles are excluded from evidence and a self-description
        # in a summary only suggests the skill.
        "equivalent": [("backend services", 0.82), ("back-end services", 0.82), ("backend service", 0.82),
                       ("server-side", 0.80), ("nestjs", 0.80), ("django", 0.80), ("spring boot", 0.80),
                       ("fastapi", 0.80), ("flask", 0.78), ("asp.net", 0.80), ("ruby on rails", 0.80),
                       ("laravel", 0.78), ("express.js", 0.78)],
        "implied": [("backend engineer", 0.55), ("backend developer", 0.55), ("back-end developer", 0.55),
                    ("microservices", 0.6), ("rest api", 0.6)],
    },
    "server-side programming": {
        "equivalent": [("server-side", 0.85), ("node.js", 0.80), ("nestjs", 0.80), ("django", 0.80),
                       ("spring boot", 0.80), ("fastapi", 0.80), ("flask", 0.80), ("asp.net", 0.80), ("express", 0.78)],
        "implied": [("backend", 0.55)],
    },
    "microservices": {
        "equivalent": [("service mesh", 0.8), ("distributed services", 0.8)],
        # gRPC, events and service orientation are common in microservice systems but do not prove one.
        "implied": [("grpc", 0.6), ("event-driven", 0.55), ("service-oriented", 0.6), ("api gateway", 0.55)],
    },
    "api design": {
        # Designing APIs: artefacts of design work count; merely consuming/building on GraphQL/REST/gRPC
        # suggests API experience but does not prove design expertise.
        "equivalent": [("api-first", 0.85), ("openapi", 0.82), ("swagger", 0.80), ("api versioning", 0.82),
                       ("designed rest", 0.82), ("designed api", 0.85), ("api contract", 0.80)],
        "implied": [("rest api", 0.62), ("restful", 0.62), ("graphql", 0.6), ("grpc", 0.58), ("api gateway", 0.55)],
    },
    "rest api": {
        "equivalent": [("restful", 0.9), ("rest endpoint", 0.88), ("rest service", 0.88)],
        "implied": [("http api", 0.6), ("api gateway", 0.5)],
    },
    "http": {
        "equivalent": [("https", 0.85), ("http/2", 0.85), ("status code", 0.8)],
        "implied": [("rest api", 0.6), ("restful", 0.6), ("websocket", 0.55)],
    },
    "crud operations": {
        "equivalent": [("crud", 0.9), ("create, read, update", 0.85)],
        "implied": [("rest api", 0.55)],
    },
    "server architecture": {
        "equivalent": [("system design", 0.8), ("distributed system", 0.8), ("load balanc", 0.78)],
        "implied": [("microservices", 0.62), ("domain-driven design", 0.6), ("event-driven", 0.55)],
    },
    "caching": {
        "equivalent": [("cache", 0.85), ("memcached", 0.85), ("cdn", 0.75)],
        "implied": [("redis", 0.6)],
    },
    "containerization": {
        "equivalent": [("docker", 0.88), ("container", 0.85), ("podman", 0.85), ("kubernetes", 0.8)],
        "implied": [],
    },
    "ci/cd": {
        "equivalent": [("github actions", 0.88), ("jenkins", 0.85), ("gitlab ci", 0.88), ("circleci", 0.85),
                       ("continuous integration", 0.9), ("continuous deployment", 0.9), ("azure devops", 0.82)],
        "implied": [("pipeline", 0.5)],
    },
    "cloud platforms": {
        "equivalent": [("aws", 0.88), ("amazon web services", 0.88), ("azure", 0.85), ("gcp", 0.88), ("google cloud", 0.88)],
        "implied": [],
    },
    # --- Frontend -------------------------------------------------------------
    "javascript": {
        # Building with a JavaScript framework/runtime requires writing JavaScript.
        "equivalent": [("react", 0.85), ("react.js", 0.85), ("vue.js", 0.85), ("vue", 0.85), ("angular", 0.85),
                       ("node.js", 0.85), ("next.js", 0.85), ("express.js", 0.82), ("typescript", 0.85),
                       ("jquery", 0.82)],
        "implied": [],
    },
    "state management": {
        "equivalent": [("state management", 0.9), ("redux", 0.85), ("vuex", 0.85), ("pinia", 0.85), ("zustand", 0.85),
                       ("mobx", 0.85), ("context api", 0.82), ("ngrx", 0.85)],
        "implied": [("usestate", 0.6), ("react hooks", 0.6)],
    },
    "component architecture": {
        "equivalent": [("reusable component", 0.85), ("component-based", 0.85), ("component library", 0.85),
                       ("ui component", 0.82), ("components", 0.78)],
        "implied": [("react", 0.6), ("vue", 0.6), ("angular", 0.6), ("single page application", 0.55)],
    },
    "dom": {
        "equivalent": [("document object model", 0.9), ("dom manipulation", 0.88), ("virtual dom", 0.82)],
        "implied": [("react", 0.5), ("vue", 0.5), ("angular", 0.5), ("jquery", 0.6), ("event handling", 0.55)],
    },
    "responsive web design": {
        "equivalent": [("mobile-first", 0.85), ("media queries", 0.85), ("responsive", 0.85)],
        # A CSS framework suggests, but does not prove, responsive-layout work.
        "implied": [("tailwind", 0.6), ("bootstrap", 0.6), ("flexbox", 0.55), ("css grid", 0.55)],
    },
    "git": {
        # A GitHub/GitLab account suggests, but does not prove, working knowledge of Git.
        "equivalent": [],
        "implied": [("github", 0.6), ("gitlab", 0.6), ("bitbucket", 0.58)],
    },
    "authentication": {
        "equivalent": [("jwt", 0.85), ("oauth", 0.85), ("openid connect", 0.85), ("single sign-on", 0.82), ("sso", 0.78)],
        "implied": [("login", 0.5)],
    },
    "authorization": {
        "equivalent": [("rbac", 0.85), ("role-based access", 0.85), ("access control", 0.8), ("permissions", 0.7)],
        "implied": [("oauth", 0.55)],
    },
}


# Why each reviewed mapping holds. Equivalent = the phrase names a specific instance or implementation of the
# skill (it counts as evidence of the skill, labelled "equivalent"). Implied = related work that suggests, but
# does not prove, the skill (a partial match; never a confirmed skill).
MAPPING_REASONS: Dict[str, Dict[str, str]] = {
    "message queues": {"equivalent": "it is a message broker/queue technology",
                       "implied": "it is often used with queues but is not itself a message queue"},
    "sql": {"equivalent": "it is a SQL database engine or SQL dialect, so using it means writing SQL",
            "implied": "relational work usually involves SQL, but the resume does not say so"},
    "concurrency": {"equivalent": "it is a concurrency mechanism (threads, locks, goroutines)",
                    "implied": "asynchronous code is related to, but not the same as, concurrency control"},
    "backend development": {"equivalent": "building services with a server-side framework is backend work",
                            "implied": "a job title or related term suggests backend work without describing it"},
    "server-side programming": {"equivalent": "it is a server-side runtime or framework",
                                "implied": "the word 'backend' alone does not show server-side code"},
    "microservices": {"equivalent": "it is infrastructure specific to microservice systems",
                      "implied": "it is common in microservice systems but does not prove one was built"},
    "api design": {"equivalent": "it is an artefact of API design work (specification, versioning, contract)",
                   "implied": "building or consuming an API is not the same as designing it"},
    "rest api": {"equivalent": "it is a spelling of REST API work", "implied": "an HTTP API is not necessarily REST"},
    "http": {"equivalent": "it is part of the HTTP protocol", "implied": "REST/WebSocket work runs over HTTP but "
             "does not show HTTP knowledge itself"},
    "crud operations": {"equivalent": "it names create/read/update/delete operations",
                        "implied": "REST APIs usually expose CRUD operations, but that is not stated"},
    "server architecture": {"equivalent": "it is a server-architecture practice",
                            "implied": "it is an architectural style that suggests, but does not prove, the skill"},
    "caching": {"equivalent": "it is a caching technique or cache technology",
                "implied": "Redis is often, but not always, used as a cache"},
    "containerization": {"equivalent": "it is a container technology", "implied": ""},
    "ci/cd": {"equivalent": "it is a CI/CD system or practice", "implied": "a 'pipeline' may not be a CI/CD pipeline"},
    "cloud platforms": {"equivalent": "it is a cloud platform", "implied": ""},
    "javascript": {"equivalent": "writing code with this framework/runtime/superset requires JavaScript", "implied": ""},
    "state management": {"equivalent": "it is a state-management library or technique",
                         "implied": "component state is related to, but not the same as, state management"},
    "component architecture": {"equivalent": "it describes component-based UI design",
                               "implied": "a component framework suggests, but does not prove, component design"},
    "dom": {"equivalent": "it is DOM work", "implied": "UI frameworks abstract the DOM; they do not show DOM skill"},
    "responsive web design": {"equivalent": "it is a responsive-design technique",
                              "implied": "a CSS framework suggests, but does not prove, responsive layout work"},
    "git": {"equivalent": "", "implied": "a GitHub/GitLab account suggests, but does not prove, Git use"},
    "authentication": {"equivalent": "it is an authentication protocol or mechanism",
                       "implied": "a login feature suggests authentication without describing it"},
    "authorization": {"equivalent": "it is an authorization model or mechanism",
                      "implied": "OAuth is mainly delegated authentication/consent, not access control"},
}


def mapping_reason(concept: str, kind: str) -> str:
    key = concept.strip().lower()
    if key in MAPPING_REASONS:
        return MAPPING_REASONS[key].get(kind, "")
    return "recorded association for this skill" if kind == "equivalent" else "related work only"


def _rules_for(concept: str) -> List[Tuple[str, float, str]]:
    key = concept.strip().lower()
    if key in EVIDENCE_RULES:
        rule = EVIDENCE_RULES[key]
        return [(p, c, "equivalent") for p, c in rule.get("equivalent", [])] + \
               [(p, c, "implied") for p, c in rule.get("implied", [])]
    # Legacy table: strong associations are specific instances, weaker ones are only suggestive.
    return [(p, c, "equivalent" if c >= 0.9 else "implied") for p, c in LEGACY_ASSOCIATIONS.get(key, [])]


def best_indirect_hit(candidate, concept: str) -> Optional[EvidenceHit]:
    """Strongest equivalent/implied evidence for ``concept``; never invents text."""
    rules = _rules_for(concept)
    if not rules:
        return None
    best: Optional[EvidenceHit] = None
    compiled = [(phrase_pattern(p), p, c, kind) for p, c, kind in rules]
    for sec, source, text in iter_resume_units(candidate):
        for pattern, phrase, conf, kind in compiled:
            m = next((mm for mm in pattern.finditer(text) if ambiguous_match_ok(phrase, text, mm.start(), mm.end())), None)
            if not m:
                continue
            cap = EQUIVALENT_MAX if kind == "equivalent" else IMPLIED_MAX
            # An equivalent technology that is only listed is weaker than one shown in use.
            section_factor = INDIRECT_SECTION_FACTOR.get(sec, 0.9)
            confidence = round(min(conf, cap) * section_factor, 2)
            if best is None or confidence > best.confidence:
                why = mapping_reason(concept, kind)
                reason = (
                    f"'{m.group(0)}' is equivalent evidence of {concept} (not the exact name)"
                    if kind == "equivalent"
                    else f"'{m.group(0)}' suggests related work but does not prove {concept}"
                ) + (f": {why}" if why else "")
                best = EvidenceHit(sec, source, text, m.group(0), kind, confidence, reason + f" ({SECTION_LABEL.get(sec, sec)})")
    return best


def best_explicit_hit(candidate, skill: str, aliases: Iterable[str]) -> Optional[EvidenceHit]:
    """Strongest explicit mention of ``skill`` (or an alias), by section confidence."""
    terms = sorted({a for a in aliases if a} | {skill.lower()}, key=len, reverse=True)
    plural = skill_category(skill) not in TECHNOLOGY_CATEGORIES
    patterns = [(phrase_pattern(t, plural=plural), t) for t in terms]
    best: Optional[EvidenceHit] = None
    for sec, source, text in iter_resume_units(candidate):
        for pattern, _term in patterns:
            for m in pattern.finditer(text):
                if not ambiguous_match_ok(skill, text, m.start(), m.end()):
                    continue
                confidence = SECTION_CONFIDENCE.get(sec, 0.7)
                if best is None or confidence > best.confidence:
                    best = EvidenceHit(
                        sec, source, text, m.group(0), "explicit", confidence,
                        f"'{m.group(0)}' is named in {SECTION_LABEL.get(sec, sec)}"
                        + (" (listed only, not shown in project or work use)" if sec == "skills" else ""),
                    )
                break
    return best
