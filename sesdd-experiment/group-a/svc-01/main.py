from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, String, Integer
from pydantic import BaseModel
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from typing import Optional

# Initialize FastAPI app
app = FastAPI()

# Initialize PostgreSQL database
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/dbname"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Initialize Argon2 password hasher
ph = PasswordHasher()

# Define user model
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    password = Column(String)
    display_name = Column(String)

# Create all tables in the engine
Base.metadata.create_all(engine)

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Define Pydantic models
class UserCreate(BaseModel):
    email: str
    password: str

class UserPatch(BaseModel):
    display_name: Optional[str]

class UserResponse(BaseModel):
    id: int
    email: str
    display_name: str

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to get current user
async def get_current_user(token: str = Depends(oauth2_scheme), db: SessionLocal = Depends(get_db)):
    user = db.query(User).filter(User.email == token).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user

# Register endpoint
@app.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def register(user: UserCreate, db: SessionLocal = Depends(get_db)):
    hashed_password = ph.hash(user.password)
    db_user = User(email=user.email, password=hashed_password, display_name=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# Login endpoint
@app.post("/login", status_code=status.HTTP_200_OK)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: SessionLocal = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not ph.verify(user.password, form_data.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return {"access_token": user.email, "token_type": "bearer"}

# Get current user endpoint
@app.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# Update current user endpoint
@app.patch("/me", response_model=UserResponse)
async def update_me(user_patch: UserPatch, current_user: User = Depends(get_current_user), db: SessionLocal = Depends(get_db)):
    if user_patch.display_name:
        current_user.display_name = user_patch.display_name
    db.commit()
    db.refresh(current_user)
    return current_user
