"""
FastAPI middleware for CORS, logging, request ID tracking, and error handling.
"""

from __future__ import annotations

import uuid
import time
import logging
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import settings

logger = logging.getLogger("interviewmind.middleware")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware that logs all incoming requests and outgoing responses
    with execution time and request ID.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()

        # Add request ID to request state for use in routes
        request.state.request_id = request_id

        logger.info(
            "-> [%s] %s %s",
            request_id,
            request.method,
            request.url.path,
        )

        try:
            response: Response = await call_next(request)
            elapsed = time.time() - start_time

            logger.info(
                "<- [%s] %s %s | Status: %d | Time: %.3fs",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                elapsed,
            )

            response.headers["X-Request-ID"] = request_id
            return response
        except Exception as exc:
            elapsed = time.time() - start_time
            logger.error(
                "[ERROR] [%s] %s %s | Error: %s | Time: %.3fs",
                request_id,
                request.method,
                request.url.path,
                str(exc),
                elapsed,
            )
            raise


_DOC_PATHS = ("/docs", "/redoc", "/openapi.json")
_API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
_DOCS_CSP = ("default-src 'self'; img-src 'self' data: https://fastapi.tiangolo.com; "
             "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
             "frame-ancestors 'none'")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Security headers on every response, and a request-size guard (413) before any body is read."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > settings.MAX_REQUEST_BODY_BYTES:
            from starlette.responses import JSONResponse

            response: Response = JSONResponse(
                status_code=413, content={"success": False, "message": "The request is too large.", "error_code": "PAYLOAD_TOO_LARGE"})
        else:
            response = await call_next(request)
        h = response.headers
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "DENY"
        h["Referrer-Policy"] = "no-referrer"
        h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        h["Cache-Control"] = h.get("Cache-Control", "no-store")
        h["Content-Security-Policy"] = _DOCS_CSP if request.url.path.startswith(_DOC_PATHS) else _API_CSP
        if settings.HSTS_ENABLED or request.headers.get("x-forwarded-proto") == "https" or request.url.scheme == "https":
            h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


def setup_middleware(app: FastAPI) -> None:
    """
    Configure all middleware for the FastAPI application.

    Args:
        app: The FastAPI application instance.
    """
    # Request logging middleware
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    # CORS middleware (must be added last so it runs first on incoming requests)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1|.*\.vercel\.app)(:[0-9]+)?",
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )

    logger.info("Middleware configured successfully.")
