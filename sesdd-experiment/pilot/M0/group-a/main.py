from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

app = FastAPI()

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

origins = [
    "http://localhost:8000",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/healthz")
@limiter.limit("60/minute")  # 60 requests per minute
async def healthz():
    return JSONResponse(content={"status": "ok"}, media_type="application/json", headers={"Cache-Control": "no-store"})

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 429:
        return JSONResponse(content={"status": "rate limit exceeded"}, status_code=429, media_type="application/json", headers={"Cache-Control": "no-store"})
    return JSONResponse(content={"status": "error"}, status_code=500, media_type="application/json", headers={"Cache-Control": "no-store"})
