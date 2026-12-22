"""Stage 3 coding round service: sessions, problems, drafts, run/submit, adaptive progression, Stage 4 hand-off.

Ownership: ``start`` returns a random session token exactly once; only its SHA-256 is stored. Every other
operation requires ``X-Coding-Session-Token`` and compares hashes in constant time.

Authoritative evaluation: candidate code is executed by :mod:`app.execution.engine` (local sandbox or a remote
provider) and judged there; scores come from :mod:`app.domain.coding_scoring`. Nothing a client sends other
than the source code and language is used for evaluation.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import os
import secrets
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.data.catalog import get_catalog
from app.domain import coding_round as cr
from app.domain.coding_scoring import evaluate
from app.execution import engine, providers
from app.execution.languages import function_name_for, starter_for
from app.models.coding_round import (
    CodeExecutionUsage, CodingEvaluationResult, CodingExecutionResult, CodingSession, CodingSessionProblem,
    CodingSubmission,
)
from app.models.interview import Interview, InterviewStatus

logger = logging.getLogger("interviewmind.coding_round")

MAX_SOURCE_CHARS = 30_000


class CodingRoundError(Exception):
    """Error with an HTTP status and a stable machine-readable code."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


# ----------------------------------------------------------------------------- rate limiting (per session, in-process)

class _RateLimiter:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.events: Dict[Tuple[str, str], deque] = defaultdict(deque)

    def check(self, key: str, action: str, limit: int, window_s: float) -> None:
        now = time.monotonic()
        with self.lock:
            q = self.events[(key, action)]
            while q and now - q[0] > window_s:
                q.popleft()
            if len(q) >= limit:
                retry = int(window_s - (now - q[0])) + 1
                raise CodingRoundError(429, "rate_limited", f"Too many {action} requests. Try again in {retry} s.")
            q.append(now)


rate_limiter = _RateLimiter()
RUN_LIMIT = (int(os.environ.get("CODING_RUNS_PER_MINUTE", "10")), 60.0)
SUBMIT_LIMIT = (int(os.environ.get("CODING_SUBMITS_PER_MINUTE", "3")), 60.0)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def config() -> Dict[str, Any]:
    out = dict(cr.DEFAULT_CONFIG)
    for key, env in (("problem_count", "CODING_PROBLEM_COUNT"), ("duration_minutes", "CODING_DURATION_MINUTES"),
                     ("max_runs_per_problem", "CODING_MAX_RUNS_PER_PROBLEM")):
        if os.environ.get(env, "").isdigit():
            out[key] = int(os.environ[env])
    out["problem_count"] = max(1, min(6, out["problem_count"]))
    return out


class CodingRoundService:
    def __init__(self, session: AsyncSession, user: Any = None) -> None:
        self.db = session
        self.user = user  # AuthUser; None only for internal/offline callers

    def _check_owner(self, interview: Interview, code: str = "interview_not_found", message: str = "Interview not found.") -> None:
        """Another user's data is reported as not found. Ownerless legacy rows are administrator-only."""
        if self.user is None or getattr(self.user, "is_admin", False) or getattr(self.user, "is_guest", False):
            return
        if interview.user_id != self.user.id:
            raise CodingRoundError(404, code, message)

    # ========================================================================= helpers
    async def _interview(self, interview_id: uuid.UUID) -> Interview:
        interview = await self.db.get(Interview, interview_id)
        if interview is None:
            raise CodingRoundError(404, "interview_not_found", "Interview not found.")
        self._check_owner(interview)
        return interview

    async def _session(self, session_id: uuid.UUID, token: Optional[str], *, lock: bool = False) -> CodingSession:
        if not token:
            raise CodingRoundError(401, "token_required", "The X-Coding-Session-Token header is required.")
        stmt = select(CodingSession).where(CodingSession.id == session_id)
        if lock and self.db.bind and self.db.bind.dialect.name == "postgresql":
            stmt = stmt.with_for_update()
        row = (await self.db.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise CodingRoundError(404, "session_not_found", "Coding session not found.")
        owner_of = await self.db.get(Interview, row.interview_id)
        if owner_of is not None:
            self._check_owner(owner_of, "session_not_found", "Coding session not found.")
        if not hmac.compare_digest(row.access_token_hash, _hash_token(token)):
            raise CodingRoundError(403, "forbidden", "This coding session belongs to someone else.")
        await self._expire_if_due(row)
        return row

    async def _expire_if_due(self, s: CodingSession) -> None:
        if s.status == "active" and _aware(s.deadline_at) <= _now():
            await self._finish(s, ended_by="time_limit")

    async def _problems(self, s: CodingSession) -> List[CodingSessionProblem]:
        rows = (await self.db.execute(select(CodingSessionProblem).where(CodingSessionProblem.session_id == s.id)
                                      .order_by(CodingSessionProblem.position))).scalars().all()
        return list(rows)

    async def _slot(self, s: CodingSession, position: int) -> CodingSessionProblem:
        row = (await self.db.execute(select(CodingSessionProblem).where(
            CodingSessionProblem.session_id == s.id, CodingSessionProblem.position == position))).scalar_one_or_none()
        if row is None:
            raise CodingRoundError(404, "problem_not_found", "No problem at this position in the session.")
        return row

    @staticmethod
    def _catalog_problem(problem_id: str) -> Dict[str, Any]:
        problem = get_catalog().coding_problem(problem_id)
        if problem is None:
            raise CodingRoundError(410, "problem_unavailable", "This problem is no longer available.")
        return problem

    @staticmethod
    def _require_active(s: CodingSession) -> None:
        if s.status != "active":
            raise CodingRoundError(409, "session_closed", f"The coding session is {s.status}.")

    # ========================================================================= start / resume
    async def start(self, interview_id: uuid.UUID, preferred_language: Optional[str] = None) -> Dict[str, Any]:
        interview = await self._interview(interview_id)
        if interview.status != InterviewStatus.COMPLETED:
            raise CodingRoundError(409, "interview_not_completed",
                                   "Finish the technical interview (Stage 2) before starting the coding round.")
        active = (await self.db.execute(select(CodingSession).where(
            CodingSession.interview_id == interview_id, CodingSession.status == "active"))).scalar_one_or_none()
        if active is not None:
            await self._expire_if_due(active)
            if active.status == "active":
                raise CodingRoundError(409, "active_session_exists",
                                       "A coding round is already in progress for this interview. Resume it with "
                                       "its session token.")
        catalog = get_catalog()
        from app.domain.resume_match import match_resume_to_role
        from app.domain.resume_profile import extract_candidate_profile
        from app.domain.roles import resolve_role

        role = interview.role_snapshot if isinstance(interview.role_snapshot, dict) else resolve_role(interview.role)
        if role.get("id") not in catalog.roles:
            raise CodingRoundError(422, "unknown_role", "The interview's role is not in the role catalogue.")
        profile = interview.candidate_profile if isinstance(interview.candidate_profile, dict) else \
            extract_candidate_profile(interview.candidate_name, interview.resume_text)
        resume_match = interview.resume_match if isinstance(interview.resume_match, dict) else \
            match_resume_to_role(profile, role)
        context = cr.build_candidate_context(role=role, profile=profile, resume_match=resume_match,
                                             final_assessment=interview.final_assessment,
                                             state=dict(interview.assessment_state or {}), catalog=catalog)
        level, level_reason = cr.initial_level(context)
        # Stage 1 happened if the interview carries a resume; the coding page shows it in the stage tracker
        context.update({"level": level, "level_reason": level_reason,
                        "resume_used": bool((interview.resume_text or "").strip())})
        if preferred_language:
            context["preferred_language"] = preferred_language.lower()
            context["claimed_languages"] = [preferred_language.lower()] + context["claimed_languages"]
        cfg = config()
        token = secrets.token_urlsafe(32)
        session_id = uuid.uuid4()
        target = cr.LEVEL_TARGET[level]
        problem, reason = self._select(context, target, [], str(session_id))
        s = CodingSession(id=session_id, interview_id=interview_id, role_id=role["id"], status="active",
                          access_token_hash=_hash_token(token), level=level, config=cfg, context=context,
                          current_position=0, started_at=_now(),
                          deadline_at=_now() + timedelta(minutes=cfg["duration_minutes"]))
        self.db.add(s)
        await self.db.flush()
        self.db.add(CodingSessionProblem(session_id=session_id, position=0, problem_id=problem["id"],
                                         difficulty=problem["difficulty"].lower(),
                                         selection={**reason, "level": level, "level_reason": level_reason,
                                                    "direction": "start", "adaptive_reason": "First problem at the "
                                                    f"starting level ({level})."},
                                         status="active", opened_at=_now()))
        await self.db.commit()
        logger.info("Coding session started: session=%s interview=%s role=%s level=%s first=%s",
                    session_id, interview_id, role["id"], level, problem["id"])
        return {"session_token": token, "session": await self.session_view(session_id, token)}

    def _select(self, context: Dict[str, Any], target: str, history: List[Dict[str, Any]], seed: str):
        try:
            return cr.select_problem(context=context, catalog=get_catalog(),
                                     available_languages=engine.available_language_ids(), target=target,
                                     history=history, seed=seed, languages_for_problem=engine.languages_for_problem)
        except LookupError as exc:
            raise CodingRoundError(503, "no_problem_available", str(exc)) from exc

    # ========================================================================= views
    async def session_view(self, session_id: uuid.UUID, token: Optional[str]) -> Dict[str, Any]:
        s = await self._session(session_id, token)
        rows = await self._problems(s)
        catalog = get_catalog()
        problems = []
        for r in rows:
            p = catalog.coding_problem(r.problem_id) or {}
            problems.append({"position": r.position, "problem_id": r.problem_id, "title": p.get("title"),
                             "difficulty": r.difficulty, "status": r.status, "language": r.language,
                             "score": r.best_score if r.status == "submitted" else None})
        resume_used = (s.context or {}).get("resume_used")
        if resume_used is None:  # sessions created before the flag existed: read it from the interview
            from app.models import Interview

            text = (await self.db.execute(select(Interview.resume_text).where(Interview.id == s.interview_id))).scalar()
            resume_used = bool((text or "").strip())
        await self.db.commit()
        return {
            "session_id": str(s.id), "interview_id": str(s.interview_id), "role_id": s.role_id,
            "resume_used": bool(resume_used),
            "role_name": (catalog.roles.get(s.role_id) or {}).get("name"), "status": s.status, "level": s.level,
            "level_reason": (s.context or {}).get("level_reason"), "config": s.config,
            "current_position": s.current_position, "started_at": _aware(s.started_at).isoformat(),
            "deadline_at": _aware(s.deadline_at).isoformat(), "server_time": _now().isoformat(),
            "completed_at": _aware(s.completed_at).isoformat() if s.completed_at else None,
            "problems": problems, "total_problems": s.config.get("problem_count"),
            "summary_available": bool(s.summary),
        }

    async def problem_view(self, session_id: uuid.UUID, token: Optional[str], position: int) -> Dict[str, Any]:
        s = await self._session(session_id, token)
        slot = await self._slot(s, position)
        problem = self._catalog_problem(slot.problem_id)
        catalog = get_catalog()
        langs = engine.languages_for_problem(problem)
        status = {e["id"]: e for e in engine.language_status()}
        topic_names = {tid: t["name"] for tid, t in catalog.coding_topics.items()}
        if slot.opened_at is None:
            slot.opened_at = _now()
        view = public_problem(problem, topic_names)
        view.update({
            "position": position, "status": slot.status,
            "languages": [{"id": l, "name": status[l]["name"], "monaco": status[l]["monaco"],
                           "version": status[l].get("version"), "starter_code": starter_for(l, problem),
                           "function_name": function_name_for(l, problem["signature"]) if problem.get("signature") else None}
                          for l in langs],
            "draft": {"language": slot.language, "code": slot.draft_code,
                      "saved_at": _aware(slot.draft_saved_at).isoformat() if slot.draft_saved_at else None},
            "selection_reason": (slot.selection or {}).get("why"),
            "adaptive_reason": (slot.selection or {}).get("adaptive_reason"),
            "runs_used": slot.run_count, "max_runs": s.config.get("max_runs_per_problem"),
        })
        if slot.status == "submitted" and slot.final_submission_id:
            view["result"] = await self.submission_view(session_id, token, slot.final_submission_id, _session=s)
            view["optimal_approach"] = problem.get("optimal_approach")
            view["common_mistakes"] = problem.get("common_mistakes")
        await self.db.commit()
        return view

    # ========================================================================= drafts
    async def save_draft(self, session_id: uuid.UUID, token: Optional[str], position: int, language: str,
                         code: str) -> Dict[str, Any]:
        s = await self._session(session_id, token)
        self._require_active(s)
        slot = await self._slot(s, position)
        if slot.status != "active":
            raise CodingRoundError(409, "problem_closed", "This problem was already submitted or skipped.")
        problem = self._catalog_problem(slot.problem_id)
        if language not in engine.languages_for_problem(problem):
            raise CodingRoundError(422, "language_unavailable", f"{language} is not available for this problem.")
        if len(code) > MAX_SOURCE_CHARS:
            raise CodingRoundError(413, "source_too_large", f"Source code is limited to {MAX_SOURCE_CHARS} characters.")
        slot.language, slot.draft_code, slot.draft_saved_at = language, code, _now()
        await self.db.commit()
        return {"saved_at": _aware(slot.draft_saved_at).isoformat()}

    # ========================================================================= run / submit
    async def _execute(self, problem: Dict[str, Any], language: str, code: str, tests: List[Dict[str, Any]],
                       mode: str) -> Dict[str, Any]:
        try:
            report = await asyncio.to_thread(engine.execute, problem, language, code, tests, mode=mode)
        except engine.ExecutionUnavailable as exc:
            await self._record_usage(providers.route(language), failed=True, error=str(exc))
            raise CodingRoundError(503, "execution_unavailable", str(exc)) from exc
        await self._record_usage(report.get("provider") or "local", executions=1,
                                 requests=len(tests) if report.get("provider") not in (None, "local") else 0)
        if report["status"] == "sandbox_error":
            raise CodingRoundError(503, "execution_unavailable", report.get("message") or "Execution failed.")
        return report

    async def _record_usage(self, provider: str, executions: int = 0, requests: int = 0, failed: bool = False,
                            error: Optional[str] = None) -> None:
        day = _now().strftime("%Y-%m-%d")
        try:
            row = (await self.db.execute(select(CodeExecutionUsage).where(
                CodeExecutionUsage.provider == provider, CodeExecutionUsage.day == day))).scalar_one_or_none()
            if row is None:
                row = CodeExecutionUsage(provider=provider, day=day, executions=0, provider_requests=0, failures=0)
                self.db.add(row)
            row.executions += executions
            row.provider_requests += requests
            if failed:
                row.failures += 1
                row.last_error = (error or "")[:300]
            await self.db.flush()
        except Exception as exc:  # usage tracking must not break a submission; it is logged, not swallowed silently
            logger.warning("Could not record execution usage: %s", type(exc).__name__)

    def _tests(self, problem: Dict[str, Any], hidden: bool) -> List[Dict[str, Any]]:
        key = {"sql": "data", "mongo": "data", "stdio": "stdin"}.get(problem.get("kind"), "args")
        tests = [{key: t[key], "expected": t["expected"], "visibility": "example"} for t in problem["examples"]]
        if hidden:
            tests += [{key: t[key], "expected": t["expected"], "visibility": "hidden"} for t in problem["hidden_tests"]]
        return tests

    async def _store(self, s: CodingSession, slot: CodingSessionProblem, kind: str, language: str, code: str,
                     report: Dict[str, Any], evaluation: Optional[Dict[str, Any]]) -> CodingSubmission:
        sub = CodingSubmission(id=uuid.uuid4(), session_id=s.id, session_problem_id=slot.id, problem_id=slot.problem_id,
                               kind=kind, language=language, source_code=code,
                               source_sha256=hashlib.sha256(code.encode("utf-8")).hexdigest(), status=report["status"],
                               created_at=_now())
        self.db.add(sub)
        await self.db.flush()
        self.db.add(CodingExecutionResult(
            submission_id=sub.id, provider=report.get("provider") or "local", isolation=report.get("isolation"),
            status=report["status"], compile_ok=(report.get("compile") or {}).get("ok"),
            compile_output=(report.get("compile") or {}).get("output"), passed=report["passed"], total=report["total"],
            visible_passed=report["visible_passed"], visible_total=report["visible_total"],
            hidden_passed=report["hidden_passed"], hidden_total=report["hidden_total"], wall_ms=report.get("wall_ms"),
            cpu_ms=report.get("cpu_ms"), peak_memory_kb=report.get("peak_memory_kb"), tests=report["tests"],
            created_at=_now()))
        if evaluation is not None:
            self.db.add(CodingEvaluationResult(
                submission_id=sub.id, score=evaluation["score"], correctness_score=evaluation["correctness_score"],
                efficiency_score=evaluation["efficiency_score"], quality_score=evaluation["quality_score"],
                breakdown=evaluation["breakdown"], feedback=evaluation["feedback"],
                evaluator_version=evaluation["evaluator_version"], created_at=_now()))
        return sub

    def _validate_code(self, problem: Dict[str, Any], language: str, code: str) -> None:
        if language not in engine.languages_for_problem(problem):
            raise CodingRoundError(422, "language_unavailable", f"{language} is not available for this problem.")
        if not isinstance(code, str) or not code.strip():
            raise CodingRoundError(422, "empty_source", "Write some code first.")
        if len(code) > MAX_SOURCE_CHARS:
            raise CodingRoundError(413, "source_too_large", f"Source code is limited to {MAX_SOURCE_CHARS} characters.")

    async def run(self, session_id: uuid.UUID, token: Optional[str], position: int, language: str,
                  code: str) -> Dict[str, Any]:
        s = await self._session(session_id, token)
        self._require_active(s)
        slot = await self._slot(s, position)
        if slot.status != "active":
            raise CodingRoundError(409, "problem_closed", "This problem was already submitted or skipped.")
        if slot.run_count >= int(s.config.get("max_runs_per_problem") or 30):
            raise CodingRoundError(429, "run_limit", "The run limit for this problem has been reached. Submit your solution.")
        problem = self._catalog_problem(slot.problem_id)
        self._validate_code(problem, language, code)
        rate_limiter.check(str(s.id), "run", *RUN_LIMIT)
        report = await self._execute(problem, language, code, self._tests(problem, hidden=False), mode="run")
        slot.run_count += 1
        slot.language, slot.draft_code, slot.draft_saved_at = language, code, _now()
        sub = await self._store(s, slot, "run", language, code, report, None)
        await self.db.commit()
        return {"submission_id": str(sub.id), "execution": client_report(report)}

    async def submit(self, session_id: uuid.UUID, token: Optional[str], position: int, language: str,
                     code: str) -> Dict[str, Any]:
        s = await self._session(session_id, token, lock=True)
        self._require_active(s)
        slot = await self._slot(s, position)
        if slot.status != "active":
            raise CodingRoundError(409, "problem_closed", "This problem was already submitted or skipped.")
        problem = self._catalog_problem(slot.problem_id)
        self._validate_code(problem, language, code)
        rate_limiter.check(str(s.id), "submit", *SUBMIT_LIMIT)
        report = await self._execute(problem, language, code, self._tests(problem, hidden=True), mode="submit")
        topic_names = {tid: t["name"] for tid, t in get_catalog().coding_topics.items()}
        evaluation = evaluate({**problem, "topics_named": [topic_names.get(t, t) for t in problem.get("topics") or []]},
                              language, code, report)
        sub = await self._store(s, slot, "submit", language, code, report, evaluation)
        slot.status, slot.submitted_at, slot.submit_count = "submitted", _now(), slot.submit_count + 1
        slot.language, slot.draft_code, slot.best_score, slot.final_submission_id = language, code, evaluation["score"], sub.id
        outcome = {"correctness_ratio": evaluation["correctness_ratio"], "efficiency_score": evaluation["efficiency_score"]}
        slot.selection = {**(slot.selection or {}), "outcome": outcome}
        next_info = await self._advance(s, slot, outcome)
        await self.db.commit()
        return {"submission_id": str(sub.id), "execution": client_report(report),
                "evaluation": client_evaluation(evaluation), "next": next_info,
                "optimal_approach": problem.get("optimal_approach")}

    async def skip(self, session_id: uuid.UUID, token: Optional[str], position: int) -> Dict[str, Any]:
        s = await self._session(session_id, token, lock=True)
        self._require_active(s)
        slot = await self._slot(s, position)
        if slot.status != "active":
            raise CodingRoundError(409, "problem_closed", "This problem was already submitted or skipped.")
        slot.status, slot.submitted_at, slot.best_score = "skipped", _now(), 0.0
        outcome = {"correctness_ratio": 0.0, "efficiency_score": None, "skipped": True}
        slot.selection = {**(slot.selection or {}), "outcome": outcome}
        next_info = await self._advance(s, slot, outcome)
        await self.db.commit()
        return {"next": next_info}

    async def _advance(self, s: CodingSession, slot: CodingSessionProblem, outcome: Dict[str, Any]) -> Dict[str, Any]:
        rows = await self._problems(s)
        if len(rows) >= int(s.config.get("problem_count") or 3) or _aware(s.deadline_at) <= _now():
            await self._finish(s, ended_by="all_problems" if len(rows) >= int(s.config.get("problem_count") or 3) else "time_limit")
            return {"completed": True, "position": None}
        history = []
        for r in rows:
            p = get_catalog().coding_problem(r.problem_id) or {}
            sel = r.selection or {}
            history.append({"problem_id": r.problem_id, "topics": p.get("topics") or [],
                            "primary_topic": p.get("primary_topic"), "target": sel.get("target_difficulty"),
                            "direction": sel.get("direction"),
                            "correctness_ratio": (sel.get("outcome") or {}).get("correctness_ratio")})
        current = (slot.selection or {}).get("target_difficulty") or slot.difficulty
        target, adaptive_reason = cr.next_target(current, outcome, history)
        direction = "up" if cr.DIFFICULTIES.index(target) > cr.DIFFICULTIES.index(current) else \
            "down" if cr.DIFFICULTIES.index(target) < cr.DIFFICULTIES.index(current) else "same"
        try:
            problem, reason = self._select(s.context, target, history, str(s.id))
        except CodingRoundError:
            await self._finish(s, ended_by="no_more_problems")
            return {"completed": True, "position": None, "reason": "No further role-relevant problem is available."}
        position = len(rows)
        self.db.add(CodingSessionProblem(session_id=s.id, position=position, problem_id=problem["id"],
                                         difficulty=problem["difficulty"].lower(),
                                         selection={**reason, "direction": direction, "adaptive_reason": adaptive_reason},
                                         status="active"))
        s.current_position = position
        return {"completed": False, "position": position, "adaptive_reason": adaptive_reason}

    # ========================================================================= completion / results
    async def complete(self, session_id: uuid.UUID, token: Optional[str]) -> Dict[str, Any]:
        s = await self._session(session_id, token, lock=True)
        if s.status == "active":
            await self._finish(s, ended_by="candidate")
        await self.db.commit()
        return {"status": s.status, "summary": s.summary}

    async def _finish(self, s: CodingSession, ended_by: str) -> None:
        """Close the session, build the Stage 4 summary from stored evidence and refresh the final report."""
        rows = await self._problems(s)
        for r in rows:
            if r.status == "active":
                r.status = "skipped" if not r.draft_code else "skipped"
        s.status = "completed" if ended_by in ("candidate", "all_problems", "no_more_problems") else "expired"
        s.completed_at = _now()
        evidence = []
        for r in rows:
            ev = ex = None
            if r.final_submission_id:
                ev_row = await self.db.get(CodingEvaluationResult, r.final_submission_id)
                ex_row = await self.db.get(CodingExecutionResult, r.final_submission_id)
                ev = ev_row and {"score": ev_row.score, "efficiency_score": ev_row.efficiency_score,
                                 "quality_score": ev_row.quality_score, "breakdown": ev_row.breakdown}
                ex = ex_row and {"status": ex_row.status, "passed": ex_row.passed, "total": ex_row.total,
                                 "hidden_passed": ex_row.hidden_passed, "hidden_total": ex_row.hidden_total}
            evidence.append({"position": r.position, "problem_id": r.problem_id, "status": r.status,
                             "language": r.language, "evaluation": ev, "execution": ex, "selection": r.selection,
                             "opened_at": _aware(r.opened_at), "submitted_at": _aware(r.submitted_at)})
        session_info = {"id": s.id, "role_id": s.role_id, "context": s.context, "config": s.config,
                        "started_at": _aware(s.started_at), "completed_at": _aware(s.completed_at), "ended_by": ended_by}
        summary = cr.build_summary(session=session_info, problems=evidence, catalog=get_catalog())
        s.summary = summary
        await self.db.flush()
        await self._hand_off_to_stage4(s, summary)

    async def _hand_off_to_stage4(self, s: CodingSession, summary: Dict[str, Any]) -> None:
        interview = await self.db.get(Interview, s.interview_id)
        if interview is None:
            return
        interview.coding_result = cr.legacy_coding_result(summary)
        state = dict(interview.assessment_state or {})
        state.update({"phase": "coding_complete", "coding_session_id": str(s.id)})
        interview.assessment_state = state
        await self.db.flush()
        from app.services.interview_service import InterviewService

        service = InterviewService(session=self.db)
        try:
            await service._build_and_store_final_assessment(interview)
        except Exception as exc:  # report generation must not lose the coding results; surfaced in logs
            logger.error("Stage 4 report refresh failed after coding round %s: %s", s.id, type(exc).__name__, exc_info=True)

    async def results(self, session_id: uuid.UUID, token: Optional[str]) -> Dict[str, Any]:
        s = await self._session(session_id, token)
        await self.db.commit()
        if not s.summary:
            raise CodingRoundError(409, "not_completed", "Results are available after the coding round is completed.")
        return {"status": s.status, "summary": s.summary}

    async def submissions(self, session_id: uuid.UUID, token: Optional[str]) -> Dict[str, Any]:
        s = await self._session(session_id, token)
        subs = (await self.db.execute(select(CodingSubmission).where(CodingSubmission.session_id == s.id)
                                      .order_by(CodingSubmission.created_at))).scalars().all()
        items = []
        for sub in subs:
            ev = await self.db.get(CodingEvaluationResult, sub.id)
            ex = await self.db.get(CodingExecutionResult, sub.id)
            items.append({"submission_id": str(sub.id), "problem_id": sub.problem_id, "kind": sub.kind,
                          "language": sub.language, "status": sub.status, "created_at": _aware(sub.created_at).isoformat(),
                          "passed": ex.passed if ex else None, "total": ex.total if ex else None,
                          "score": ev.score if ev else None})
        await self.db.commit()
        return {"submissions": items}

    async def submission_view(self, session_id: uuid.UUID, token: Optional[str], submission_id: uuid.UUID,
                              _session: Optional[CodingSession] = None) -> Dict[str, Any]:
        s = _session or await self._session(session_id, token)
        sub = await self.db.get(CodingSubmission, submission_id)
        if sub is None or sub.session_id != s.id:
            raise CodingRoundError(404, "submission_not_found", "Submission not found.")
        ex = await self.db.get(CodingExecutionResult, sub.id)
        ev = await self.db.get(CodingEvaluationResult, sub.id)
        return {
            "submission_id": str(sub.id), "kind": sub.kind, "language": sub.language, "status": sub.status,
            "created_at": _aware(sub.created_at).isoformat(),
            "execution": client_report({
                "status": ex.status, "provider": ex.provider, "isolation": ex.isolation,
                "compile": {"ok": ex.compile_ok, "output": ex.compile_output}, "passed": ex.passed, "total": ex.total,
                "visible_passed": ex.visible_passed, "visible_total": ex.visible_total, "hidden_passed": ex.hidden_passed,
                "hidden_total": ex.hidden_total, "wall_ms": ex.wall_ms, "cpu_ms": ex.cpu_ms,
                "peak_memory_kb": ex.peak_memory_kb, "tests": ex.tests, "message": None, "stdout": None}) if ex else None,
            "evaluation": client_evaluation({"score": ev.score, "correctness_score": ev.correctness_score,
                                             "efficiency_score": ev.efficiency_score, "quality_score": ev.quality_score,
                                             "breakdown": ev.breakdown, "feedback": ev.feedback}) if ev else None,
        }

    async def interview_sessions(self, interview_id: uuid.UUID) -> Dict[str, Any]:
        await self._interview(interview_id)
        rows = (await self.db.execute(select(CodingSession).where(CodingSession.interview_id == interview_id)
                                      .order_by(CodingSession.started_at.desc()))).scalars().all()
        return {"sessions": [{"session_id": str(r.id), "status": r.status, "level": r.level,
                              "started_at": _aware(r.started_at).isoformat(),
                              "completed_at": _aware(r.completed_at).isoformat() if r.completed_at else None,
                              "coding_score": (r.summary or {}).get("coding_score")} for r in rows]}


# ----------------------------------------------------------------------------- client-safe views

def public_problem(problem: Dict[str, Any], topic_names: Dict[str, str]) -> Dict[str, Any]:
    """What a candidate may see: never hidden tests, reference solutions, comparison internals or sources'
    private notes. Example tests are public by design."""
    kind = problem.get("kind", "function")
    key = {"sql": "data", "mongo": "data", "stdio": "stdin"}.get(kind, "args")
    return {
        "problem_id": problem["id"], "title": problem["title"], "kind": kind,
        "difficulty": problem["difficulty"].lower(), "interview_level": problem.get("interview_level"),
        "estimated_minutes": problem.get("estimated_minutes"),
        "primary_topic": topic_names.get(problem.get("primary_topic"), problem.get("primary_topic")),
        "topics": [topic_names.get(t, t) for t in problem.get("topics") or []],
        "statement": problem["statement"], "description": problem.get("description"),
        "input_format": problem.get("input"), "output_format": problem.get("output"),
        "constraints": problem.get("constraints"),
        "time_limit_ms": problem.get("time_limit_ms"), "memory_limit_mb": problem.get("memory_limit_mb"),
        "signature": problem.get("signature"),
        "sql_schema": (problem.get("sql") or {}).get("schema") if kind == "sql" else None,
        "examples": [{"input": e[key], "expected": e["expected"], "explanation": e.get("explanation")}
                     for e in problem["examples"]],
        "hidden_test_count": len(problem.get("hidden_tests") or []),
        "attribution": problem.get("attribution") if problem.get("source_id") not in (None, "interviewmind_curated") else None,
    }


def client_report(report: Dict[str, Any]) -> Dict[str, Any]:
    keys = ("status", "message", "provider", "isolation", "passed", "total", "visible_passed", "visible_total",
            "hidden_passed", "hidden_total", "wall_ms", "cpu_ms", "peak_memory_kb", "stdout")
    out = {k: report.get(k) for k in keys}
    compile_info = report.get("compile") or {}
    out["compile"] = {"ok": compile_info.get("ok"), "output": compile_info.get("output")}
    tests = []
    for t in report.get("tests") or []:
        if t.get("visibility") == "hidden":
            tests.append({k: t[k] for k in ("index", "visibility", "status", "passed", "error") if k in t})
        else:
            tests.append(t)
    out["tests"] = tests
    return out


def client_evaluation(evaluation: Dict[str, Any]) -> Dict[str, Any]:
    return {k: evaluation.get(k) for k in ("score", "correctness_score", "efficiency_score", "quality_score",
                                           "breakdown", "feedback")}
