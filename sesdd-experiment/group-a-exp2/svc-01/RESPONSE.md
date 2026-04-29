I'll implement this authentication microservice with FastAPI, SQLAlchemy, and PostgreSQL. Here are the complete source files:

=== FILE: app/main.py ===
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth_router
from app.db import init_db

app = FastAPI(title="Auth Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)

@app.on_event("startup")
async def startup_event():
    await init_db()
```

=== FILE: app/db.py ===
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, Integer, String, Boolean
from passlib.hash import argon2
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/auth_db")

engine = create_async_engine(DATABASE_URL)
async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    display_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)

    def verify_password(self, password: str):
        return argon2.verify(password, self.hashed_password)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

=== FILE: app/schemas.py ===
```python
from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    display_name: str | None = None

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    display_name: str | None

    class Config:
        orm_mode = True
```

=== FILE: app/dependencies.py ===
```python
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyCookie
from app.db import async_session, User
from sqlalchemy.future import select
from passlib.hash import argon2

session_cookie = APIKeyCookie(name="session", auto_error=False)

async def get_current_user(session_id: str = Depends(session_cookie)):
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == int(session_id)))
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid session"
            )
        return user
```

=== FILE: app/api.py ===
```python
from fastapi import APIRouter, Depends, HTTPException, status, Response
from app.db import async_session, User
from app.schemas import UserCreate, UserLogin, UserUpdate, UserResponse
from app.dependencies import get_current_user
from sqlalchemy.future import select
from passlib.hash import argon2

auth_router = APIRouter(prefix="")

@auth_router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, response: Response):
    async with async_session() as session:
        # Check if user already exists
        result = await session.execute(select(User).where(User.email == user.email))
        if result.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user
        hashed_password = argon2.hash(user.password)
        new_user = User(email=user.email, hashed_password=hashed_password)
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        
        # Set session cookie
        response.set_cookie(key="session", value=str(new_user.id), httponly=True)
        return {"message": "User created successfully"}

@auth_router.post("/login")
async def login(user: UserLogin, response: Response):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == user.email))
        db_user = result.scalars().first()
        
        if not db_user or not db_user.verify_password(user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        response.set_cookie(key="session", value=str(db_user.id), httponly=True)
        return {"message": "Logged in successfully"}

@auth_router.get("/me", response_model=UserResponse)
async def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user

@auth_router.patch("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user)
):
    async with async_session() as session:
        if user_update.display_name is not None:
            current_user.display_name = user_update.display_name
        session.add(current_user)
        await session.commit()
        await session.refresh(current_user)
        return current_user
```

=== FILE: requirements.txt ===
```text
fastapi==0.95.2
uvicorn==0.22.0
sqlalchemy==2.0.15
asyncpg==0.27.0
passlib==1.7.4
python-multipart==0.0.6
python-jose==3.3.0
python-dotenv==1.0.0
```

=== FILE: Dockerfile ===
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

=== FILE: docker-compose.yml ===
```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/auth_db
    depends_on:
      - db

  db:
    image: postgres:13-alpine
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=auth_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

To run this service:

1. Create a `.env` file if you need custom environment variables
2. Run `docker-compose up` to start both the application and PostgreSQL database
3. The API will be available at `http://localhost:8000`

The service includes:
- User registration with Argon2 password hashing
- Login with session cookie
- Protected `/me` endpoint to view profile
- Profile update functionality for display name
- Proper error handling and validation
- PostgreSQL database integration
- Docker setup for easy deployment
