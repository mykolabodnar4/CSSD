=== FILE: src/main.py ===
```python
from __future__ import annotations

import os
from typing import Optional

from fastapi import FastAPI, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded


def get_client_ip(request: Request) -> str:
    if os.getenv("TRUST_X_FORWARDED_FOR") == "1":
        xff = request.headers.get("x-forwarded-for")
        if xff:
            first = xff.split(",")[0].strip()
            if first:
                return first
    client = request.client
    if client and client.host:
        return client.host
    return "unknown"


limiter = Limiter(key_func=get_client_ip)

app = FastAPI(title="healthz-service")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def no_store_for_healthz(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/healthz":
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/healthz")
@limiter.limit("60/minute")
async def healthz(request: Request) -> dict[str, str]:
    return {"status": "ok"}


def _get_port() -> int:
    value: Optional[str] = os.getenv("PORT")
    if not value:
        return 8000
    try:
        port = int(value)
    except ValueError:
        return 8000
    return port if 1 <= port <= 65535 else 8000


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=_get_port(), proxy_headers=False)
```

=== FILE: src/__init__.py ===
```python

```

=== FILE: src/requirements.txt ===
```
fastapi>=0.110,<1.0
uvicorn[standard]>=0.27,<1.0
slowapi>=0.1.9,<1.0
```

=== FILE: src/Dockerfile ===
```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN python -m pip install --upgrade pip

COPY src/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY src /app/src

RUN useradd --create-home --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```
