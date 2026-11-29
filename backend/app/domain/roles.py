"""Technical role catalogue lookups.

Role data lives in the canonical dataset (table ``job_roles``; source file
``data/sources/roles/role_catalog.json``). Add roles there and re-import.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


def _role(
    role_id: str,
    name: str,
    aliases: List[str],
    required_skills: List[str],
    important_topics: List[str],
    question_areas: List[str],
    coding_topics: List[str],
    languages: List[str],
) -> Dict[str, Any]:
    return {
        "id": role_id,
        "name": name,
        "aliases": aliases,
        "required_skills": required_skills,
        "important_topics": important_topics,
        "question_areas": question_areas,
        "difficulty_levels": ["Easy", "Medium", "Hard"],
        "coding_topics": coding_topics,
        "languages": languages,
    }


def _catalog_roles() -> List[Dict[str, Any]]:
    """Roles from the canonical dataset catalogue (Supabase in production)."""
    from app.data.catalog import get_catalog

    roles = []
    for role in get_catalog().role_list():
        role = dict(role)
        role.setdefault("difficulty_levels", ["Easy", "Medium", "Hard"])
        roles.append(role)
    return roles


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def list_roles() -> List[Dict[str, Any]]:
    return [
        {
            "id": role["id"],
            "name": role["name"],
            "required_skills": role["required_skills"],
            "important_topics": role["important_topics"],
            "question_areas": role["question_areas"],
            "difficulty_levels": role["difficulty_levels"],
            "coding_topics": role["coding_topics"],
            "languages": role["languages"],
        }
        for role in _catalog_roles()
    ]


def resolve_role(name: Optional[str]) -> Dict[str, Any]:
    """Resolve a candidate-selected role name to a catalog entry."""
    raw = (name or "").strip() or "Software Engineer"
    needle = _normalize(raw)

    for role in _catalog_roles():
        candidates = [_normalize(role["name"]), role["id"].replace("_", " ")]
        candidates.extend(_normalize(alias) for alias in role["aliases"])
        if needle in candidates or any(alias and alias in needle for alias in candidates):
            resolved = dict(role)
            resolved["selected_name"] = raw
            return resolved

    slug = re.sub(r"[^a-z0-9]+", "_", needle).strip("_") or "custom_role"
    return {
        "id": slug,
        "name": raw,
        "selected_name": raw,
        "aliases": [],
        "required_skills": [],
        "important_topics": [
            f"{raw} fundamentals",
            "Data structures",
            "Algorithms",
            "Debugging",
            "System design",
        ],
        "question_areas": ["fundamentals", "problem solving", "trade-offs"],
        "difficulty_levels": ["Easy", "Medium", "Hard"],
        "coding_topics": ["arrays", "hash maps", "strings"],
        "languages": ["python"],
        "custom": True,
    }


class UnknownRoleError(ValueError):
    """The role is not in the catalogue, so a resume cannot be scored against it."""


def analysis_role_name(name: Optional[str]) -> str:
    """Catalogue role name the resume analysis (Module 1) should score against.

    Custom roles ("Other - Type your own role" in the UI) are an intended feature for interviews WITHOUT a
    resume: :func:`resolve_role` gives them a generic profile. A resume, however, can only be scored against a
    catalogued role's requirements, so ``/resume/analyze`` and ``/start`` (with a resume) both resolve the role
    here, with the same alias handling, and both reject an unknown role with the same message.
    """
    from app.resume_processing.config import get_role_by_identifier

    raw = (name or "").strip()
    if raw and get_role_by_identifier(raw):
        return raw
    role = resolve_role(raw) if raw else {"custom": True}
    if not role.get("custom") and get_role_by_identifier(role["name"]):
        return role["name"]
    raise UnknownRoleError(
        f"'{raw}' is not a role in the catalogue, so a resume cannot be scored against it. "
        "Choose one of the listed roles, or start the interview without a resume to practise a custom role."
    )
