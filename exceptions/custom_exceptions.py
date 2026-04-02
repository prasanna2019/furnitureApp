from __future__ import annotations

from typing import Any

import structlog
from fastapi import Request
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.responses import JSONResponse

logger = structlog.get_logger(__name__)


class AppError(Exception):
    """Base application exception."""

    status_code: int = 500
    message: str = "Internal server error."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)
        self.message = message or self.message


class ResourceNotFoundError(AppError):
    status_code = 404
    message = "Resource not found."


class ConflictError(AppError):
    status_code = 409
    message = "Resource conflict."


class CustomerLimitExceededError(AppError):
    status_code = 400
    message = "Customer limit for this employee has been reached."


def _correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "unknown")


def _error_payload(error: Any, correlation_id: str) -> dict[str, Any]:
    return {"data": None, "error": str(error), "correlation_id": correlation_id}


def _log_context(request: Request) -> dict[str, Any]:
    return {
        "location": "exceptions.custom_exceptions",
        "path": str(request.url.path),
        "method": request.method,
        "query_params": dict(request.query_params),
        "correlation_id": _correlation_id(request),
    }


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    cid = _correlation_id(request)
    raw_errors = exc.errors()
    logger.warning(
        "request_validation_failed",
        **_log_context(request),
        validation_errors=raw_errors,
        body_fields=[e.get("loc") for e in raw_errors],
    )
    return JSONResponse(
        status_code=422,
        content=_error_payload(raw_errors, cid),
    )


async def app_exception_handler(request: Request, exc: AppError) -> JSONResponse:
    cid = _correlation_id(request)
    logger.info(
        "application_error",
        **_log_context(request),
        error_type=type(exc).__name__,
        message=exc.message,
        status_code=exc.status_code,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(exc.message, cid),
    )


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    cid = _correlation_id(request)
    logger.exception(
        "unhandled_exception",
        **_log_context(request),
        error_type=type(exc).__name__,
    )
    return JSONResponse(
        status_code=500,
        content=_error_payload("Something went wrong.", cid),
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    cid = _correlation_id(request)
    logger.warning(
        "http_exception",
        **_log_context(request),
        status_code=exc.status_code,
        detail=exc.detail,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(exc.detail, cid),
    )
