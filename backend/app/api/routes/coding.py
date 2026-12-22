"""Stage 3 coding round API (candidates) and dataset/execution administration (admins).

Candidate endpoints require ``X-Coding-Session-Token`` (issued once by ``POST /api/coding/sessions``).
Admin endpoints require ``X-Admin-Key`` matching ``ADMIN_API_KEY``; when that variable is not set the admin
API is disabled (503), never open.

Hidden tests, expected outputs of hidden tests and reference solutions are never part of any response.
"""

from __future__ import annotations

import asyncio
import hmac
import os
import uuid
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db_session
from app.services.coding_round_service import CodingRoundError, CodingRoundService, config
from app.utils.response import success_response

from app.core.auth import AuthUser, get_current_user

router = APIRouter(prefix="/api/coding", tags=["Coding round (Stage 3)"])
admin_router = APIRouter(prefix="/api/admin/coding", tags=["Coding administration"])

LANGUAGE_IDS = Literal["python", "javascript", "typescript", "java", "cpp", "c", "sql", "mongodb", "bash"]


class StartSessionRequest(BaseModel):
    interview_id: uuid.UUID
    preferred_language: Optional[LANGUAGE_IDS] = None


class CodeRequest(BaseModel):
    language: LANGUAGE_IDS
    code: str = Field(..., max_length=30_000)


def _error(exc: CodingRoundError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content={"success": False, "message": exc.message, "error_code": exc.code})


async def get_service(db: AsyncSession = Depends(get_db_session, scope="function"),
                      user: AuthUser = Depends(get_current_user)) -> CodingRoundService:
    return CodingRoundService(db, user)


Token = Header(default=None, alias="X-Coding-Session-Token", description="Session token returned when the session started")


# ============================================================================= candidate API

@router.get("/languages", summary="Languages that really execute on this server (probed through the sandbox/provider)")
async def languages() -> dict:
    from app.execution import engine

    status_list = await asyncio.to_thread(engine.language_status)
    safe = [{k: e.get(k) for k in ("id", "name", "monaco", "version", "available", "reason", "provider", "isolation")}
            for e in status_list]
    return success_response({"languages": safe})


@router.get("/config", summary="Coding-round configuration (problem count, duration, limits, scoring weights)")
async def round_config() -> dict:
    from app.domain.coding_scoring import WEIGHTS
    from app.services.coding_round_service import RUN_LIMIT, SUBMIT_LIMIT

    return success_response({**config(), "scoring_weights": WEIGHTS, "runs_per_minute": RUN_LIMIT[0],
                             "submits_per_minute": SUBMIT_LIMIT[0], "submit_is_final": True})


@router.post("/sessions", status_code=status.HTTP_201_CREATED, summary="Start the coding round for a completed interview")
async def start_session(body: StartSessionRequest, service: CodingRoundService = Depends(get_service)):
    try:
        data = await service.start(body.interview_id, body.preferred_language)
    except CodingRoundError as exc:
        return _error(exc)
    return success_response(data, status_code=status.HTTP_201_CREATED)


@router.get("/interviews/{interview_id}/sessions", summary="Coding sessions of an interview (no code, no tokens)")
async def interview_sessions(interview_id: uuid.UUID, service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.interview_sessions(interview_id))
    except CodingRoundError as exc:
        return _error(exc)


@router.get("/sessions/{session_id}", summary="Session state (resume after refresh/interruption)")
async def get_session(session_id: uuid.UUID, token: Optional[str] = Token, service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.session_view(session_id, token))
    except CodingRoundError as exc:
        return _error(exc)


@router.get("/sessions/{session_id}/problems/{position}", summary="Problem details, starter code and saved draft")
async def get_problem(session_id: uuid.UUID, position: int, token: Optional[str] = Token,
                      service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.problem_view(session_id, token, position))
    except CodingRoundError as exc:
        return _error(exc)


@router.put("/sessions/{session_id}/problems/{position}/draft", summary="Auto-save a code draft")
async def save_draft(session_id: uuid.UUID, position: int, body: CodeRequest, token: Optional[str] = Token,
                     service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.save_draft(session_id, token, position, body.language, body.code))
    except CodingRoundError as exc:
        return _error(exc)


@router.post("/sessions/{session_id}/problems/{position}/run", summary="Run against the visible examples only")
async def run_code(session_id: uuid.UUID, position: int, body: CodeRequest, token: Optional[str] = Token,
                   service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.run(session_id, token, position, body.language, body.code))
    except CodingRoundError as exc:
        return _error(exc)


@router.post("/sessions/{session_id}/problems/{position}/submit", summary="Final submission: all tests, scored on the server")
async def submit_code(session_id: uuid.UUID, position: int, body: CodeRequest, token: Optional[str] = Token,
                      service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.submit(session_id, token, position, body.language, body.code))
    except CodingRoundError as exc:
        return _error(exc)


@router.post("/sessions/{session_id}/problems/{position}/skip", summary="Skip the problem (scores 0)")
async def skip_problem(session_id: uuid.UUID, position: int, token: Optional[str] = Token,
                       service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.skip(session_id, token, position))
    except CodingRoundError as exc:
        return _error(exc)


@router.get("/sessions/{session_id}/submissions", summary="Submission history of the session")
async def list_submissions(session_id: uuid.UUID, token: Optional[str] = Token,
                           service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.submissions(session_id, token))
    except CodingRoundError as exc:
        return _error(exc)


@router.get("/sessions/{session_id}/submissions/{submission_id}", summary="Submission status and evaluation")
async def get_submission(session_id: uuid.UUID, submission_id: uuid.UUID, token: Optional[str] = Token,
                         service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.submission_view(session_id, token, submission_id))
    except CodingRoundError as exc:
        return _error(exc)


@router.post("/sessions/{session_id}/complete", summary="Finish the round and send results to the final report")
async def complete_session(session_id: uuid.UUID, token: Optional[str] = Token,
                           service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.complete(session_id, token))
    except CodingRoundError as exc:
        return _error(exc)


@router.get("/sessions/{session_id}/results", summary="Skill-wise coding-round results")
async def session_results(session_id: uuid.UUID, token: Optional[str] = Token,
                          service: CodingRoundService = Depends(get_service)):
    try:
        return success_response(await service.results(session_id, token))
    except CodingRoundError as exc:
        return _error(exc)


# ============================================================================= admin API

async def require_admin(x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
                        authorization: Optional[str] = Header(default=None),
                        db: AsyncSession = Depends(get_db_session)) -> None:
    """Administrators: a signed-in user with role=admin, or the X-Admin-Key (ADMIN_API_KEY) for scripts."""
    if authorization and authorization.lower().startswith("bearer ") and not x_admin_key:
        user = await get_current_user(authorization=authorization, db=db)
        if not user.is_admin:
            raise HTTPException(status_code=403, detail="Administrator access required.")
        return
    expected = os.environ.get("ADMIN_API_KEY", "")
    if len(expected) < 16:
        raise HTTPException(status_code=503, detail="The admin API is disabled (set ADMIN_API_KEY, at least 16 characters).")
    if not x_admin_key or not hmac.compare_digest(x_admin_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Admin key required.")


class ProblemStatusRequest(BaseModel):
    status: Literal["active", "inactive"]


class BlueprintEntry(BaseModel):
    topic_id: str = Field(..., max_length=60)
    weight: float = Field(..., gt=0, le=1)
    requirement: Literal["required", "preferred"]
    proficiency: Literal["beginner", "intermediate", "advanced", "expert"]


class BlueprintRequest(BaseModel):
    topics: List[BlueprintEntry] = Field(..., min_length=1, max_length=40)


class ImportRequest(BaseModel):
    apply: bool = False


@admin_router.get("/execution", dependencies=[Depends(require_admin)], summary="Execution providers: health, usage, languages")
async def admin_execution(db: AsyncSession = Depends(get_db_session, scope="function")):
    from sqlalchemy import select

    from app.execution import engine
    from app.models.coding_round import CodeExecutionUsage

    health = await asyncio.to_thread(engine.provider_health)
    usage = (await db.execute(select(CodeExecutionUsage).order_by(CodeExecutionUsage.day.desc()).limit(30))).scalars().all()
    return success_response({"providers": health, "languages": await asyncio.to_thread(engine.language_status),
                             "usage": [{"provider": u.provider, "day": u.day, "executions": u.executions,
                                        "provider_requests": u.provider_requests, "failures": u.failures,
                                        "last_error": u.last_error} for u in usage]})


@admin_router.post("/execution/refresh-languages", dependencies=[Depends(require_admin)],
                   summary="Re-probe language availability")
async def admin_refresh_languages():
    from app.execution import engine

    return success_response({"languages": await asyncio.to_thread(engine.language_status, True)})


@admin_router.post("/dataset/validate", dependencies=[Depends(require_admin)],
                   summary="Validate the coding dataset sources (no execution, no writes)")
async def admin_validate_dataset():
    from app.data import coding_dataset as cd

    def run() -> Dict[str, Any]:
        ds = cd.load_dataset()
        issues = cd.validate(ds)
        report = cd.quality_report(ds, issues)
        report.pop("problems", None)
        return report

    return success_response(await asyncio.to_thread(run))


@admin_router.get("/dataset/report", dependencies=[Depends(require_admin)], summary="Last generated quality report")
async def admin_dataset_report():
    import json

    from app.data.coding_dataset import ROOT

    path = ROOT / "quality_report.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="No quality report yet. Run scripts/coding_dataset.py report.")
    report = json.loads(path.read_text(encoding="utf-8"))
    report.pop("problems", None)
    return success_response(report)


@admin_router.post("/dataset/import", dependencies=[Depends(require_admin)],
                   summary="Import the catalogue (dry run by default; apply=true writes in one transaction)")
async def admin_import_dataset(body: ImportRequest):
    from app.core import database as db_module
    from app.data.bundle import build_bundle
    from app.data.catalog import load_catalog, set_catalog
    from app.data.importer import import_bundle

    bundle = await asyncio.to_thread(build_bundle)
    result = await import_bundle(db_module.engine, bundle, commit=body.apply)
    if body.apply:
        source = "local_sqlite" if str(db_module.db_url).startswith("sqlite") else "database"
        set_catalog(await load_catalog(db_module.engine, source))
    return success_response({"applied": body.apply, "version": bundle.version, "results": result,
                             "coding_totals": bundle.coding_report.get("totals"),
                             "review_queue": len(bundle.review)})


@admin_router.get("/dataset/import-logs", dependencies=[Depends(require_admin)], summary="Recent import logs")
async def admin_import_logs(limit: int = Query(50, ge=1, le=500), db: AsyncSession = Depends(get_db_session, scope="function")):
    from sqlalchemy import select

    from app.models.catalog import DatasetImportLog

    rows = (await db.execute(select(DatasetImportLog).order_by(DatasetImportLog.id.desc()).limit(limit))).scalars().all()
    return success_response({"logs": [{"id": r.id, "dataset_version_id": r.dataset_version_id, "entity": r.entity,
                                       "inserted": r.inserted, "updated": r.updated, "unchanged": r.unchanged,
                                       "skipped": r.skipped, "rejected": r.rejected, "status": r.status,
                                       "details": r.details, "finished_at": r.finished_at.isoformat()} for r in rows]})


@admin_router.get("/problems", dependencies=[Depends(require_admin)], summary="List coding problems (paginated)")
async def admin_problems(page: int = Query(1, ge=1), size: int = Query(25, ge=1, le=100),
                         role_id: Optional[str] = None, difficulty: Optional[str] = None,
                         status_filter: Optional[str] = Query(None, alias="status"),
                         db: AsyncSession = Depends(get_db_session, scope="function")):
    from sqlalchemy import func, select

    from app.models.catalog import CodingProblem, CodingProblemRole

    q = select(CodingProblem)
    if role_id:
        q = q.join(CodingProblemRole, CodingProblemRole.problem_id == CodingProblem.id).where(CodingProblemRole.role_id == role_id)
    if difficulty:
        q = q.where(CodingProblem.difficulty == difficulty.lower())
    if status_filter:
        q = q.where(CodingProblem.status == status_filter)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    rows = (await db.execute(q.order_by(CodingProblem.id).offset((page - 1) * size).limit(size))).scalars().all()
    return success_response({"page": page, "size": size, "total": total, "problems": [
        {"id": r.id, "title": r.title, "kind": r.kind, "difficulty": r.difficulty, "status": r.status,
         "primary_topic": r.primary_topic, "source_id": r.source_id, "license": r.license,
         "verification_status": r.verification_status, "format_version": r.format_version} for r in rows]})


@admin_router.patch("/problems/{problem_id}", dependencies=[Depends(require_admin)], summary="Activate or deactivate a problem")
async def admin_set_problem_status(problem_id: str, body: ProblemStatusRequest,
                                   db: AsyncSession = Depends(get_db_session, scope="function")):
    from sqlalchemy import update

    from app.core import database as db_module
    from app.data.catalog import load_catalog, set_catalog
    from app.models.catalog import CodingProblem

    res = await db.execute(update(CodingProblem).where(CodingProblem.id == problem_id).values(status=body.status))
    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Unknown problem.")
    await db.commit()
    source = "local_sqlite" if str(db_module.db_url).startswith("sqlite") else "database"
    set_catalog(await load_catalog(db_module.engine, source))
    return success_response({"problem_id": problem_id, "status": body.status})


@admin_router.get("/roles/{role_id}/blueprint", dependencies=[Depends(require_admin)], summary="Role coding blueprint")
async def admin_get_blueprint(role_id: str):
    from app.data.catalog import get_catalog

    catalog = get_catalog()
    if role_id not in catalog.roles:
        raise HTTPException(status_code=404, detail="Unknown role.")
    return success_response({"role_id": role_id, "topics": catalog.role_coding_topics.get(role_id, {})})


@admin_router.put("/roles/{role_id}/blueprint", dependencies=[Depends(require_admin)],
                  summary="Replace a role's coding blueprint (role-to-topic mapping)")
async def admin_put_blueprint(role_id: str, body: BlueprintRequest,
                              db: AsyncSession = Depends(get_db_session, scope="function")):
    from sqlalchemy import delete

    from app.core import database as db_module
    from app.data.catalog import get_catalog, load_catalog, set_catalog
    from app.models.catalog import RoleCodingTopic

    catalog = get_catalog()
    if role_id not in catalog.roles:
        raise HTTPException(status_code=404, detail="Unknown role.")
    unknown = [t.topic_id for t in body.topics if t.topic_id not in catalog.coding_topics]
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown topics: {unknown}")
    await db.execute(delete(RoleCodingTopic).where(RoleCodingTopic.role_id == role_id))
    for t in body.topics:
        db.add(RoleCodingTopic(role_id=role_id, topic_id=t.topic_id, weight=t.weight, requirement=t.requirement,
                               proficiency=t.proficiency, source="admin_api"))
    await db.commit()
    source = "local_sqlite" if str(db_module.db_url).startswith("sqlite") else "database"
    set_catalog(await load_catalog(db_module.engine, source))
    return success_response({"role_id": role_id, "topics": len(body.topics)})
