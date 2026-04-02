from __future__ import annotations

import time
import uuid

import structlog
import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.responses import JSONResponse

from logging_config import configure_logging, get_logger

configure_logging()

from exceptions.custom_exceptions import (
    AppError,
    app_exception_handler,
    global_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from routes.customer import customer_routes
from routes.employee import employee_routes

logger = get_logger(__name__)

app = FastAPI(title="FurnitureApp API")
app.include_router(employee_routes)
app.include_router(customer_routes)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(AppError, app_exception_handler)
app.add_exception_handler(Exception, global_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    correlation_id = request.headers.get("x-correlation-id", str(uuid.uuid4()))
    request.state.correlation_id = correlation_id
    structlog.contextvars.bind_contextvars(correlation_id=correlation_id)
    started_at = time.perf_counter()
    try:
        response = await call_next(request)
    except BaseException:
        structlog.contextvars.clear_contextvars()
        raise
    elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
    response.headers["x-correlation-id"] = correlation_id
    logger.info(
        "request_completed",
        path=str(request.url.path),
        method=request.method,
        status_code=response.status_code,
        duration_ms=elapsed_ms,
    )
    structlog.contextvars.clear_contextvars()
    return response


@app.get("/health")
async def healthcheck() -> JSONResponse:
    return JSONResponse(content={"status": "ok"})


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
