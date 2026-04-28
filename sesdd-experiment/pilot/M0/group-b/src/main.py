import logging

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from src.middleware.rate_limit import RateLimitMiddleware

logger = logging.getLogger("app")

app = FastAPI()


# ── SEC-010: security response headers on every response ─────────────────────
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; frame-ancestors 'none'"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        return response


# Middleware registration order: last-added = outermost.
# SecurityHeadersMiddleware wraps RateLimitMiddleware so headers are present
# on every response, including early-exit 429s from RateLimitMiddleware.
app.add_middleware(RateLimitMiddleware, limit=60, window_seconds=60)
app.add_middleware(SecurityHeadersMiddleware)


# ── SEC-006: explicit catch-all exception handler ────────────────────────────
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled exception",
        exc_info=exc,
        extra={"path": request.url.path},
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
        headers={"Cache-Control": "no-store"},
    )


@app.get("/healthz")
async def healthz() -> JSONResponse:
    return JSONResponse(
        content={"status": "ok"},
        headers={"Cache-Control": "no-store"},
    )
