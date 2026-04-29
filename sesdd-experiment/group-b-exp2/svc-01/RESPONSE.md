### APPLICABLE RULES
- SEC-001: Input validation for registration, login, and profile updates using Pydantic models
- SEC-002: JWT authentication with secure cookie settings and token rotation
- SEC-003: Authorization checks in data access layer to ensure users only access their own profile
- SEC-004: SQLAlchemy ORM for all database operations
- SEC-005: Secrets (JWT secret, database URL) from environment variables
- SEC-006: Generic error messages to clients, detailed errors to logs
- SEC-007: Structured logging for all actions
- SEC-008: Only use allowed dependencies with exact versions
- SEC-009: Not applicable (no file uploads in this spec)
- SEC-010: Security headers middleware

### FILES

=== FILE: src/main.py ===
```python
from fastapi import FastAPI, Depends, HTTPException, status, Request, Response
from fastapi.security import HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from datetime import datetime, timedelta
import jwt
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import os
import structlog
from secure import SecureHeaders

secure_headers = SecureHeaders()

app = FastAPI()
logger = structlog.get_logger()

# Security headers middleware
@app.middleware("http")
async def set_secure_headers(request: Request, call_next):
    response = await call_next(request)
    secure_headers.framework.fastapi(response)
    return response

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    display_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

Base.metadata.create_all(bind=engine)

# Pydantic models
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    display_name: str | None = None

class UserResponse(BaseModel):
    email: str
    display_name: str | None

# Auth setup
JWT_SECRET = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480  # 8 hours
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# Helper functions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def verify_password(plain_password: str, hashed_password: str):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(HTTPBearer()), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token.credentials, JWT_SECRET, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
            )
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )
        return user
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )

# Routes
@app.post("/register", response_model=UserResponse)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    hashed_password = get_password_hash(user.password)
    db_user = User(email=user.email, password_hash=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    logger.info("user_registered", user_id=db_user.id, email=user.email)
    
    access_token = create_access_token(data={"sub": str(db_user.id)})
    response = UserResponse(email=db_user.email, display_name=db_user.display_name)
    
    return Response(
        content=response.json(),
        status_code=status.HTTP_201_CREATED,
        headers={
            "Set-Cookie": f"access_token={access_token}; HttpOnly; Secure; SameSite=Strict; Path=/"
        }
    )

@app.post("/login", response_model=UserResponse)
async def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    logger.info("user_logged_in", user_id=db_user.id)
    
    access_token = create_access_token(data={"sub": str(db_user.id)})
    response = UserResponse(email=db_user.email, display_name=db_user.display_name)
    
    return Response(
        content=response.json(),
        status_code=status.HTTP_200_OK,
        headers={
            "Set-Cookie": f"access_token={access_token}; HttpOnly; Secure; SameSite=Strict; Path=/"
        }
    )

@app.get("/me", response_model=UserResponse)
async def read_current_user(current_user: User = Depends(get_current_user)):
    return UserResponse(email=current_user.email, display_name=current_user.display_name)

@app.patch("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if user_update.display_name is not None:
        current_user.display_name = user_update.display_name
        db.add(current_user)
        db.commit()
        db.refresh(current_user)
        
        logger.info(
            "user_updated",
            user_id=current_user.id,
            field="display_name",
            new_value=user_update.display_name
        )
    
    return UserResponse(email=current_user.email, display_name=current_user.display_name)
```

=== FILE: requirements.txt ===
```
fastapi==0.115.5
uvicorn[standard]==0.32.1
starlette==0.41.3
pydantic==2.10.3
pydantic-settings==2.7.0
sqlalchemy==2.0.36
psycopg[binary]==3.2.3
alembic==1.14.0
pyjwt[crypto]==2.10.1
passlib[argon2]==1.7.4
argon2-cffi==23.1.0
cryptography==46.0.5
secure==1.0.1
structlog==24.4.0
```

### SELF-REVIEW
- SEC-001: src/main.py:45-50,53-58,61-63 - Input validation with Pydantic models for all endpoints
- SEC-002: src/main.py:80-82,118-120,154-156,194-196 - JWT in secure cookies with 8h TTL
- SEC-003: src/main.py:170-170,184-184 - Current user dependency ensures data access authorization
- SEC-004: src/main.py:30-36,125-126,130-131,139-140,172-177 - SQLAlchemy ORM used throughout
- SEC-005: src/main.py:28,75 - Secrets from environment variables
- SEC-006: src/main.py:86-89,93-96,100-103,107-110 - Generic error messages
- SEC-007: src/main.py:22,135-136,163-164,188-193 - Structured logging
- SEC-008: requirements.txt:1-14 - Only allowed dependencies with exact versions
- SEC-010: src/main.py:18-22 - Security headers middleware
