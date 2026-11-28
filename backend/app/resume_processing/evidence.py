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

# Short or common-word skill names need case-sensitive, context-checked matching.
# "go live", "go ahead", "Go-to person" ... are English, not the Go language.
_GO_NEGATIVE = re.compile(r"^(?:-|\s+(?:to|live|ahead|through|back|over|beyond|out|on|into|forward|for)\b)")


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
        return token == "C" and after[:1] not in ("+", "#", "&", "-", "'")
    if key in ("ts", "typescript") and token.lower() == "ts":
        return token == "TS"
    if key == "react" and token.lower() == "react":
        # "react quickly to incidents" is a verb; the library is written with a capital R.
        return token != "react"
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


def phrase_pattern(phrase: str) -> re.Pattern:
    """Whole-word pattern; allows plural endings; trailing partial words (e.g. 'load balanc') may extend."""
    prefix = WORD_PREFIX if phrase[:1].isalnum() else ""
    if phrase.endswith("balanc"):
        suffix = ""
    elif phrase[-1:].isalnum():
        suffix = r"(?:s|es)?(?![A-Za-z0-9])"
    else:
        suffix = ""
    return re.compile(prefix + re.escape(phrase) + suffix, re.IGNORECASE)


def iter_resume_units(candidate) -> Iterable[Tuple[str, str, str]]:
    """Yield (section_key, source_title, text) for every bullet/description, then loose sentences."""
    parsed = getattr(candidate, "parsed_resume", None)
    seen = set()
    if parsed:
        for sec_name, sec in parsed.sections.items():
            key = section_key(sec_name)
            for item in sec.items:
                title = item.title if item.title and item.title.lower() != sec_name.lower() else SECTION_LABEL.get(key, sec_name.title())
                units = item.bullet_points or [item.description]
                if item.title and item.title not in units:
                    units = [item.title] + list(units)
                for text in units:
                    text = (text or "").strip()
                    if text and (key, text) not in seen:
                        seen.add((key, text))
                        yield key, title, text
        for sentence in parsed.all_sentences:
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
        "equivalent": [("backend engineer", 0.85), ("backend developer", 0.85), ("back-end developer", 0.85),
                       ("backend services", 0.82), ("server-side", 0.80)],
        "implied": [("microservices", 0.6), ("rest api", 0.6)],
    },
    "server-side programming": {
        "equivalent": [("server-side", 0.85), ("node.js", 0.80), ("nestjs", 0.80), ("django", 0.80),
                       ("spring boot", 0.80), ("fastapi", 0.80), ("flask", 0.80), ("asp.net", 0.80), ("express", 0.78)],
        "implied": [("backend", 0.55)],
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
            # Skills-list mentions of an equivalent technology are weaker than demonstrated use.
            section_factor = 1.0 if sec in ("projects", "experience") else 0.9
            confidence = round(min(conf, cap) * section_factor, 2)
            if best is None or confidence > best.confidence:
                reason = (
                    f"'{m.group(0)}' is direct evidence of {concept} (equivalent technology, not the exact name)"
                    if kind == "equivalent"
                    else f"'{m.group(0)}' suggests related work but does not prove {concept}"
                )
                best = EvidenceHit(sec, source, text, m.group(0), kind, confidence, reason + f" ({SECTION_LABEL.get(sec, sec)})")
    return best


def best_explicit_hit(candidate, skill: str, aliases: Iterable[str]) -> Optional[EvidenceHit]:
    """Strongest explicit mention of ``skill`` (or an alias), by section confidence."""
    terms = sorted({a for a in aliases if a} | {skill.lower()}, key=len, reverse=True)
    patterns = [(phrase_pattern(t), t) for t in terms]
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
