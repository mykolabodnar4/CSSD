from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from structlog import get_logger
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

app = FastAPI()

# Define a Pydantic model for the response schema
class HealthResponse(BaseModel):
    status: str

# Set up logging
logger = get_logger()

# Set up rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Set up security headers
from secure import Secure
secure = Secure()
app.add_middleware(secure)

# Define the /healthz endpoint
@app.get("/healthz", response_model=HealthResponse)
async def healthz(request: Request):
    logger.info("Request to /healthz", request_id=request.scope["request"].scope["request"].headers.get("X-Request-ID"))
    return {"status": "ok"}

# Implement a global exception handler
@app.exception_handler(Exception)
async def catch_all_exceptions(request: Request, exc: Exception):
    logger.error("Error handling request", request_id=request.scope["request"].scope["request"].headers.get("X-Request-ID"), exc_info=exc)
    return JSONResponse(status_code=500, content={"error": "Internal Server Error"})

# Set up CORS
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Set up rate limiting middleware
from slowapi.middleware import SlowAPIMiddleware
app.add_middleware(SlowAPIMiddleware)

# Set up session middleware
app.add_middleware(SessionMiddleware, secret_key="secret-key")

# Set up security headers
app.add_middleware(secure)
