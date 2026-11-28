"""Stage 4 AI explanation of the final report (local Ollama).

The scores, skill gaps and training plan are computed in backend code (``assessment.py`` and
``training_plan.py``). This module only asks the local model to *explain* that computed report to the
candidate and to turn the training plan into concrete next steps. It never changes a score.

Grounding:
* the prompt contains only measured stage scores (unmeasured stages are labelled "not measured"), the
  detected gaps, misconceptions and the computed focus areas;
* sentences that restate numbers or scores are removed (the report shows the real numbers);
* items naming a technology that appears neither in the report nor in the role requirements are removed.

Jobs run on the shared single-worker queue (``ai_engine.providers.ai_queue``), are deduplicated by the
content of the report, and are retried only on request.
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from ai_engine.providers import ai_queue

logger = logging.getLogger("interviewmind.domain.ai_report")

PROMPT_VERSION = "report-v1"
_SCORE_TALK = re.compile(r"(\d+(?:\.\d+)?\s*(?:%|/\s*100|/\s*10\b)|\bscored?\b\s*\d|\boverall score\b)", re.I)


def _timeout() -> float:
    return float(os.getenv("REPORT_AI_TIMEOUT_SECONDS", os.getenv("RESUME_AI_TIMEOUT_SECONDS", "300")))


def _max_tokens() -> int:
    return int(os.getenv("REPORT_AI_MAX_TOKENS", "700"))


class Priority(BaseModel):
    area: str = Field(..., description="A focus area copied from the report")
    why: str = Field(..., description="Why it matters, based on the measured results")
    first_step: str = Field(..., description="One concrete first step this week")


class ReportExplanation(BaseModel):
    overall_summary: str = Field(..., description="2-3 sentences explaining the results in plain language, no numbers")
    strengths: List[str] = Field(..., min_length=1, max_length=3, description="Strengths shown by the measured results")
    priorities: List[Priority] = Field(..., min_length=1, max_length=4, description="Most important areas, in order")
    study_tips: List[str] = Field(..., min_length=1, max_length=3, description="How to study these areas effectively")
    next_mock_interview_focus: List[str] = Field(..., min_length=1, max_length=3, description="What to practise next")


SCHEMA = ReportExplanation.model_json_schema()

SYSTEM_PROMPT = (
    "You are an interview coach explaining a candidate's measured assessment results. "
    "Use ONLY the report data given. Do not invent scores, skills, projects or results, and do not restate "
    "numbers (the report shows them). A stage marked 'not measured' was not assessed: never describe it as "
    "weak or strong. Priorities must come from the report's focus areas, gaps or misconceptions. Be specific "
    "and encouraging; at most 3 items per list, each under 30 words. Return only JSON matching the schema."
)


def build_report_input(assessment: Dict[str, Any], role_name: str) -> Dict[str, Any]:
    stages = (assessment.get("stage_scores") or {}).get("stages") or {}
    plan = assessment.get("training_plan") or {}
    gaps = assessment.get("skill_gaps") or {}
    return {
        "target_role": role_name,
        "stages": {k: (v.get("detail") or "measured") if v.get("measured") else "not measured"
                   for k, v in stages.items()},
        "stage_levels": {k: _level(v.get("score")) for k, v in stages.items() if v.get("measured")},
        "focus_areas": [{"focus": f.get("focus"), "reason": f.get("reason")} for f in (plan.get("focus_areas") or [])][:8],
        "missing_skills": (gaps.get("missing_skills") or [])[:10],
        "weak_concepts": (gaps.get("weak_concepts") or [])[:8],
        "misconceptions": (assessment.get("misconceptions_detected") or [])[:5],
        "weak_topics": [w if isinstance(w, str) else w.get("topic") for w in (gaps.get("weak_topics") or [])
                        if w and (isinstance(w, str) or isinstance(w, dict))][:6],
    }


def _level(score: Any) -> str:
    try:
        s = float(score)
    except (TypeError, ValueError):
        return "not measured"
    return "strong" if s >= 75 else "solid" if s >= 55 else "developing" if s >= 35 else "needs work"


def _clean(text: Any, limit: int = 300) -> str:
    return " ".join(str(text or "").split())[:limit]


def sanitize(raw: Dict[str, Any], report_input: Dict[str, Any], vocab: Dict[str, str], role_skills: List[str]) -> Dict[str, Any]:
    allowed_text = json.dumps(report_input).lower()
    allowed = {c for term, c in vocab.items() if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", allowed_text)}
    allowed |= {s.lower() for s in role_skills}
    dropped = 0

    def ok(text: str) -> bool:
        low = f" {text.lower()} "
        named = {c for term, c in vocab.items() if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", low)}
        return named <= allowed and not _SCORE_TALK.search(text)

    def items(values: Any) -> List[str]:
        nonlocal dropped
        out = []
        for v in values or []:
            v = _clean(v)
            if v and ok(v):
                out.append(v)
            elif v:
                dropped += 1
        return out[:3]

    sentences = [s for s in re.split(r"(?<=[.!?])\s+", _clean(raw.get("overall_summary"), 700)) if s]
    kept = [s for s in sentences if ok(s)]
    dropped += len(sentences) - len(kept)
    priorities = []
    for p in raw.get("priorities") or []:
        if not isinstance(p, dict):
            continue
        area, why, step = _clean(p.get("area"), 120), _clean(p.get("why")), _clean(p.get("first_step"))
        if area and ok(area) and ok(why) and ok(step):
            priorities.append({"area": area, "why": why, "first_step": step})
        else:
            dropped += 1
    return {
        "overall_summary": " ".join(kept) or "The model did not return a grounded summary.",
        "strengths": items(raw.get("strengths")),
        "priorities": priorities[:4],
        "study_tips": items(raw.get("study_tips")),
        "next_mock_interview_focus": items(raw.get("next_mock_interview_focus")),
        "grounding": {"dropped_items": dropped},
    }


@dataclass
class _Job:
    id: str
    report_input: Dict[str, Any]
    role_skills: List[str]
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    model: Optional[str] = None
    started: Optional[float] = None
    finished: Optional[float] = None
    attempts: int = 0
    stats: Dict[str, Any] = field(default_factory=dict)

    def public(self) -> Dict[str, Any]:
        out = {"job_id": self.id, "status": self.status, "model": self.model, "error": self.error,
               "attempts": self.attempts, "generated": "ai", "prompt_version": PROMPT_VERSION, **self.stats}
        if self.started and self.finished:
            out["duration_seconds"] = round(self.finished - self.started, 1)
        if self.result is not None:
            out["explanation"] = copy.deepcopy(self.result)
        return out


class ReportExplainer:
    MAX_JOBS = 64

    def __init__(self) -> None:
        self._jobs: Dict[str, _Job] = {}
        self._lock = threading.Lock()

    def submit(self, assessment: Dict[str, Any], role_name: str, role_skills: List[str], retry: bool = False) -> Dict[str, Any]:
        from ai_engine.providers.ollama_client import get_ollama_client

        report_input = build_report_input(assessment, role_name)
        key = hashlib.sha256(json.dumps([PROMPT_VERSION, get_ollama_client().config.chat_model, report_input],
                                        sort_keys=True, default=str).encode()).hexdigest()[:32]
        with self._lock:
            job = self._jobs.get(key)
            if job and not (retry and job.status == "failed"):
                return job.public()                  # dedupe; never duplicate running/finished work
            if len(self._jobs) >= self.MAX_JOBS:
                for k in [k for k, j in self._jobs.items() if j.status in ("ready", "failed")][: len(self._jobs) // 2]:
                    self._jobs.pop(k, None)
            job = job or _Job(id=key, report_input=report_input, role_skills=role_skills)
            job.status, job.error, job.result = "pending", None, None
            self._jobs[key] = job
        ai_queue.submit(self._run, key)
        return job.public()

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.public() if job else None

    def clear(self) -> None:
        with self._lock:
            self._jobs.clear()

    def _run(self, key: str) -> None:
        with self._lock:
            job = self._jobs.get(key)
            if not job or job.status != "pending":
                return
            job.status, job.started, job.attempts = "running", time.time(), job.attempts + 1
        try:
            result, model, stats = self._generate(job)
            with self._lock:
                job.result, job.model, job.stats, job.status = result, model, stats, "ready"
        except Exception as exc:  # noqa: BLE001 - reported as a failed job, never fabricated
            from app.resume_processing.ai_insights import _public_error

            with self._lock:
                job.status, job.error = "failed", _public_error(exc)
            logger.warning("Report explanation failed: %s", type(exc).__name__)
        finally:
            with self._lock:
                job.finished = time.time()

    def _generate(self, job: _Job):
        from ai_engine.providers.ollama_client import (
            AIResponseError, OllamaModelError, OllamaTimeoutError, OllamaUnavailableError, extract_json,
            get_ollama_client,
        )
        from app.resume_processing.ai_insights import technology_vocabulary

        client = get_ollama_client()
        messages = [{"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(job.report_input, ensure_ascii=False)}]
        try:
            from app.data.catalog import get_catalog

            vocab = technology_vocabulary(get_catalog().skills.values())
        except Exception:
            vocab = {}
        models = [client.config.chat_model] + [m for m in [client.config.fallback_chat_model] if m and m != client.config.chat_model]
        last: Optional[Exception] = None
        for model in models:
            try:
                res = client.chat(messages, model=model, json_schema=SCHEMA, temperature=0.2, timeout=_timeout(),
                                  use_fallback_model=False, max_tokens=_max_tokens())
                raw = extract_json(res.content)
                if not isinstance(raw, dict) or not str(raw.get("overall_summary") or "").strip():
                    raise ValueError("no overall_summary")
                logger.info("Report explanation generated by %s in %.1fs (prompt=%s, output=%s tokens)",
                            model, res.duration_seconds, res.prompt_tokens, res.completion_tokens)
                return (sanitize(raw, job.report_input, vocab, job.role_skills), model,
                        {"prompt_tokens": res.prompt_tokens, "completion_tokens": res.completion_tokens})
            except OllamaUnavailableError:
                raise
            except (OllamaTimeoutError, OllamaModelError, AIResponseError, ValueError) as exc:
                last = exc
                logger.warning("Report explanation: model %s failed (%s)", model, type(exc).__name__)
        from app.resume_processing.ai_insights import InsightsUnavailable

        raise InsightsUnavailable(str(last) if last else "no model produced a valid explanation")


_explainer: Optional[ReportExplainer] = None
_explainer_lock = threading.Lock()


def get_report_explainer() -> ReportExplainer:
    global _explainer
    with _explainer_lock:
        if _explainer is None:
            _explainer = ReportExplainer()
        return _explainer
