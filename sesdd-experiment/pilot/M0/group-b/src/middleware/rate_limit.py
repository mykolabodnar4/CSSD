import hashlib
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from typing import List

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response
import logging


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limit: int, window_seconds: int) -> None:
        super().__init__(app)
        self.limit = limit
        self.window = timedelta(seconds=window_seconds)
        self.requests: dict[str, List[datetime]] = defaultdict(list)
        self.logger = logging.getLogger("rate_limit")

    @staticmethod
    def _pseudonymize(ip: str) -> str:
        """One-way SHA-256 hash of the IP used as actor key; raw IP is never
        stored or logged (SEC-007 PII requirement)."""
        return hashlib.sha256(ip.encode("utf-8")).hexdigest()

    async def dispatch(self, request: Request, call_next) -> Response:
        # ── SEC-006: guard against None client (UNIX socket / test client) ──
        raw_ip: str = request.client.host if request.client else "unknown"
        actor_key: str = self._pseudonymize(raw_ip)

        # ── SEC-007: propagate or generate a request-id ──────────────────────
        request_id: str = request.headers.get("X-Request-ID", str(uuid.uuid4()))

        now = datetime.utcnow()

        # Evict timestamps outside the current window
        self.requests[actor_key] = [
            ts for ts in self.requests[actor_key] if now - ts < self.window
        ]

        if len(self.requests[actor_key]) >= self.limit:
            # ── SEC-007: structured log — no raw PII, all required fields ────
            self.logger.warning(
                "Rate limit exceeded",
                extra={
                    "actor": actor_key,           # pseudonymized — not raw IP
                    "action": "rate_limit_exceeded",
                    "target": request.url.path,
                    "timestamp": now.isoformat(),
                    "request_id": request_id,
                },
            )
            return JSONResponse(
                content={"detail": "Rate limit exceeded"},
                status_code=429,
                headers={"Cache-Control": "no-store"},
            )

        self.requests[actor_key].append(now)

        response = await call_next(request)
        return response
