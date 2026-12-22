"""
Interview API routes.
Handles all interview lifecycle operations: start, answer, get details, history, end, resume upload.
"""

from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Path, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db_session
from app.schemas.interview import (
    AnswerRequest,
    CodeSubmissionRequest,
    CodingProblemRequest,
    StartInterviewRequest,
)
from app.services.interview_service import InterviewService
from app.utils.response import success_response
from app.resume_processing import (
    Module1AnalysisRequest,
    Module1Output,
    get_resume_processing_service,
)
from app.resume_processing.config import normalize_role_name
from app.utils.resume import (
    ALLOWED_MIME_TYPES,
    MAX_RESUME_SIZE_BYTES,
    MAX_RESUME_TEXT_CHARS,
    extract_text_from_file,
    extract_text_from_pdf,
)

logger = logging.getLogger("interviewmind.routes.interview")
from app.core.auth import AuthUser, get_current_user
from app.core.ratelimit import rate_limit

router = APIRouter(prefix="/api/interview", tags=["Interview"])


async def get_interview_service(
    # scope="function": commit (or roll back) BEFORE the response is sent, so a client never receives a success
    # response for data that then fails to commit (FastAPI otherwise runs this cleanup after the response).
    db: AsyncSession = Depends(get_db_session, scope="function"),
) -> InterviewService:
    """Dependency that creates an InterviewService instance with an active DB session."""
    return InterviewService(session=db)


@router.get(
    "/roles",
    response_model=dict,
    summary="List configurable technical roles",
)
async def get_roles(
    service: InterviewService = Depends(get_interview_service),
) -> dict:
    """Return role requirements used by resume matching and question selection."""
    return success_response({"roles": service.available_roles()})


@router.get(
    "/roles/normalize",
    response_model=dict,
    summary="Normalize a role identifier",
)
async def get_normalized_role(
    role: str,
) -> dict:
    """Return the Phase 6 canonical normalized role name."""
    return success_response({"normalized_role": normalize_role_name(role)})


@router.post(
    "/start",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new interview",
    description="Creates a new interview session and returns the initial question.",
)
async def start_interview(
    request: StartInterviewRequest,
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
    _rl: None = Depends(rate_limit("start", 20, 60, by_user=True)),
) -> dict:
    """Start a new mock interview session (owned by the signed-in user)."""
    result = await service.start_interview(
        user_id=user.id,
        candidate_name=request.candidate_name,
        role=request.role,
        topic=request.topic,
        difficulty=request.difficulty,
        resume_text=request.resume_text,
    )
    logger.info(
        "Interview started: id=%s, candidate=%s, role=%s, topic=%s, resume_used=%s",
        result.get("interview_id"),
        request.candidate_name,
        request.role,
        request.topic,
        bool(request.resume_text),
    )
    return success_response(result, status_code=status.HTTP_201_CREATED)


@router.post(
    "/resume/upload",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Upload and parse a resume (PDF or DOCX)",
    description="Accepts a PDF or DOCX resume, extracts and cleans its text, and optionally performs Module 1 analysis if role is provided.",
)
async def upload_resume(
    file: UploadFile = File(...),
    user: AuthUser = Depends(get_current_user),
    _rl: None = Depends(rate_limit("upload", 10, 60, by_user=True)),
) -> dict:
    """Upload a PDF or DOCX resume and extract its text for personalized interviews."""
    filename = file.filename or "resume.pdf"
    lower_fn = filename.lower()
    # Legacy binary .doc is not supported by the DOCX parser, so it is rejected up front.
    is_valid_ext = lower_fn.endswith(".pdf") or lower_fn.endswith(".docx")
    
    if not is_valid_ext or file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Please upload a valid PDF or DOCX resume (legacy .doc is not supported).",
        )

    # Read at most one byte past the limit so oversized uploads are never fully buffered.
    content = await file.read(MAX_RESUME_SIZE_BYTES + 1)
    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty.",
        )

    if len(content) > MAX_RESUME_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail="The resume file is too large. Maximum size is 5 MB.",
        )

    resume_text = extract_text_from_pdf(content)
    if not resume_text:
        resume_text = extract_text_from_file(content, filename=filename)
    if not resume_text:
        raise HTTPException(
            status_code=400,
            detail="Unable to read this resume. Please upload a valid text-based PDF or DOCX file.",
        )

    if len(resume_text) > MAX_RESUME_TEXT_CHARS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"This resume contains {len(resume_text):,} characters of text; the maximum is "
                f"{MAX_RESUME_TEXT_CHARS:,}. Please upload a shorter resume."
            ),
        )

    logger.info(
        "Resume uploaded and parsed: filename=%s, chars=%d",
        filename,
        len(resume_text),
    )

    return success_response(
        {
            "filename": filename,
            "resume_text": resume_text,
            "char_count": len(resume_text),
        }
    )


@router.post(
    "/resume/analyze",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Analyze resume against selected technical role (Module 1)",
    description="Performs deterministic scoring, multi-level matching, evidence extraction, and interview context generation.",
)
async def analyze_resume(
    request: Module1AnalysisRequest,
    user: AuthUser = Depends(get_current_user),
    _rl: None = Depends(rate_limit("analyze", 30, 60, by_user=True)),
) -> dict:
    """Module 1 Endpoint: Analyze resume against a single selected role."""
    if not request.role or not request.role.strip():
        raise HTTPException(
            status_code=400,
            detail="Please select a target technical role.",
        )

    if not request.resume_text or not request.resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Resume text is required for analysis.",
        )

    from app.domain.roles import UnknownRoleError, analysis_role_name

    try:
        # Same role resolution (aliases included) as /start, so both endpoints accept and reject the same roles.
        role = analysis_role_name(request.role)
    except UnknownRoleError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    service = get_resume_processing_service()
    try:
        result = service.process(
            resume_data=request.resume_text,
            role=role,
            candidate_name=request.candidate_name,
        )
        res_dump = result.model_dump()
        return success_response(res_dump)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("Resume analysis failed: %s", type(exc).__name__, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Resume analysis failed on the server. Please try again; the error has been logged.",
        )


@router.post(
    "/{interview_id}/assessment/ai-explanation",
    response_model=dict,
    summary="Start (or reuse) the local-AI explanation of the final report",
)
async def start_assessment_explanation(
    interview_id: UUID,
    retry: bool = False,
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    from app.domain.ai_report import get_report_explainer
    from app.resume_processing.ai_insights import ai_mode

    if ai_mode() == "off":
        raise HTTPException(status_code=409, detail="AI explanations are turned off (RESUME_AI_MODE=off).")
    await service.ensure_access(interview_id, user)
    data = await service.get_final_assessment(interview_id)
    assessment = data.get("final_assessment")
    if not assessment:
        raise HTTPException(status_code=409, detail="The final report is not available yet.")
    role_id = assessment.get("role_id")
    try:
        from app.data.catalog import get_catalog

        role_skills = get_catalog().role_requirements(role_id)["required"] if role_id else []
    except Exception:
        role_skills = []
    return success_response(get_report_explainer().submit(
        assessment, assessment.get("selected_role") or "", role_skills, retry=retry))


@router.get(
    "/assessment/ai-explanation/{job_id}",
    response_model=dict,
    summary="Status and result of a final-report explanation job",
)
async def get_assessment_explanation(job_id: str, user: AuthUser = Depends(get_current_user)) -> dict:
    from app.domain.ai_report import get_report_explainer

    info = get_report_explainer().get(job_id)
    if info is None:
        raise HTTPException(status_code=404, detail="Unknown or expired explanation job. Open the report again.")
    return success_response(info)


@router.get(
    "/resume/ai-insights/{job_id}",
    response_model=dict,
    summary="Status and result of the AI resume insights job (local Ollama)",
)
async def get_resume_ai_insights(job_id: str, user: AuthUser = Depends(get_current_user)) -> dict:
    from app.resume_processing.ai_insights import get_insights_service

    info = get_insights_service().get(job_id)
    if info is None:
        raise HTTPException(status_code=404, detail="Unknown or expired AI insights job. Run the analysis again.")
    return success_response(info)


@router.post(
    "/resume/ai-insights/{job_id}/retry",
    response_model=dict,
    summary="Retry a failed AI resume insights job (no-op for running or finished jobs)",
)
async def retry_resume_ai_insights(job_id: str, user: AuthUser = Depends(get_current_user)) -> dict:
    from app.resume_processing.ai_insights import ai_mode, get_insights_service

    if ai_mode() == "off":
        raise HTTPException(status_code=409, detail="AI insights are turned off (RESUME_AI_MODE=off).")
    service = get_insights_service()
    if service.retry(job_id) is None:
        raise HTTPException(status_code=404, detail="Unknown or expired AI insights job. Run the analysis again.")
    return success_response(service.get(job_id))


@router.post(
    "/answer",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Submit an answer and get evaluation",
    description="Submit an answer for evaluation and receive score, feedback, and the next question.",
)
async def submit_answer(
    request: AnswerRequest,
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
    _rl: None = Depends(rate_limit("answer", 60, 60, by_user=True)),
) -> dict:
    """Submit an answer for AI evaluation and receive follow-up question."""
    await service.ensure_access(request.interview_id, user)
    result = await service.submit_answer(
        interview_id=request.interview_id,
        answer=request.answer,
        idempotency_key=request.idempotency_key,
    )
    logger.info(
        "Answer evaluated: interview_id=%s, score=%d",
        request.interview_id,
        result.get("score", 0),
    )
    return success_response(result)


@router.get(
    "/candidate/{candidate_name}/progress",
    response_model=dict,
    summary="Get completed assessment history for a candidate",
)
async def get_candidate_progress(
    candidate_name: str,
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    # The name never selects data: a normal user always gets their own completed assessments.
    return success_response(
        await service.get_candidate_progress(candidate_name=candidate_name, user=user)
    )


@router.get(
    "/{interview_id}/assessment",
    response_model=dict,
    summary="Get the stored final assessment",
)
async def get_final_assessment(
    interview_id: UUID = Path(..., description="UUID of the interview session"),
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    await service.ensure_access(interview_id, user)
    return success_response(
        await service.get_final_assessment(interview_id=interview_id)
    )


@router.post(
    "/{interview_id}/coding/problem",
    response_model=dict,
    summary="Get a role-specific coding assessment",
)
async def get_coding_problem(
    request: CodingProblemRequest,
    interview_id: UUID = Path(..., description="UUID of the completed interview"),
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    await service.ensure_access(interview_id, user)
    return success_response(
        await service.get_coding_problem(
            interview_id=interview_id,
            difficulty=request.difficulty,
            language=request.language,
        )
    )


@router.post(
    "/{interview_id}/coding/submit",
    response_model=dict,
    summary="Run and review a coding assessment submission",
)
async def submit_code(
    request: CodeSubmissionRequest,
    interview_id: UUID = Path(..., description="UUID of the completed interview"),
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    await service.ensure_access(interview_id, user)
    return success_response(
        await service.submit_code(
            interview_id=interview_id,
            problem_id=request.problem_id,
            source_code=request.source_code,
            language=request.language,
        )
    )


@router.get(
    "/{interview_id}",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Get interview details",
    description="Retrieve status and current state of a specific interview session by ID.",
)
async def get_interview(
    interview_id: UUID = Path(..., description="UUID of the interview session"),
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Get interview details by ID."""
    await service.ensure_access(interview_id, user)
    result = await service.get_interview(interview_id=interview_id)
    return success_response(result)


@router.get(
    "/{interview_id}/history",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Get interview history",
    description="Retrieve the complete transcript of Q&As for a specific interview session.",
)
async def get_interview_history(
    interview_id: UUID = Path(..., description="UUID of the interview session"),
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Get full interview Q&A history transcript."""
    await service.ensure_access(interview_id, user)
    result = await service.get_interview_history(interview_id=interview_id)
    return success_response(result)


@router.post(
    "/{interview_id}/end",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="End an interview",
    description="Conclude an active interview session.",
)
async def end_interview(
    interview_id: UUID = Path(..., description="UUID of the interview session to end"),
    service: InterviewService = Depends(get_interview_service),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """End an active interview session."""
    await service.ensure_access(interview_id, user)
    result = await service.end_interview(interview_id=interview_id)
    logger.info("Interview ended: id=%s", interview_id)
    return success_response(result)
