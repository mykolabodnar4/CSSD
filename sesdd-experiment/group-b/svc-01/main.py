from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPOnly, Secure, SameSite
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String
from sqlalchemy.exc import IntegrityError
from pyjwt import JWT
from passlib.context import CryptContext
from structlog import get_logger
from secure import SecureHeaders

# Initialize the FastAPI application
app = FastAPI()

# Define the Pydantic models for input validation
class User(BaseModel):
    email: str
    password: str

class Profile(BaseModel):
    display_name: str

# Define the database models
Base = declarative_base()

class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    password = Column(String)

# Initialize the database engine and session maker
engine = create_engine("postgresql://user:password@host:port/dbname")
Session = sessionmaker(bind=engine)

# Define the authentication and authorization functions
def authenticate_user(email: str, password: str):
    session = Session()
    user = session.query(UserDB).filter_by(email=email).first()
    if user and verify_password(password, user.password):
        return user
    return None

def verify_password(password: str, hashed_password: str):
    pwd_context = CryptContext(schemes=["argon2"], default="argon2")
    return pwd_context.verify(password, hashed_password)

def get_current_user(token: str):
    try:
        payload = JWT().decode(token, "secret_key", algorithms=["HS256"])
        return payload["sub"]
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

# Define the routes
@app.post("/register")
async def register(user: User):
    session = Session()
    try:
        new_user = UserDB(email=user.email, password=hash_password(user.password))
        session.add(new_user)
        session.commit()
        return JSONResponse(content={"message": "User created successfully"}, status_code=201)
    except IntegrityError:
        raise HTTPException(status_code=400, detail="Email already exists")

@app.post("/login")
async def login(user: User):
    authenticated_user = authenticate_user(user.email, user.password)
    if authenticated_user:
        token = JWT().encode({"sub": authenticated_user.email}, "secret_key", algorithm="HS256")
        refresh_token = generate_refresh_token()
        return JSONResponse(content={"token": token, "refresh_token": refresh_token}, status_code=200)
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/me")
async def get_profile(current_user: str = Depends(get_current_user)):
    session = Session()
    user = session.query(UserDB).filter_by(email=current_user).first()
    return JSONResponse(content={"display_name": user.display_name}, status_code=200)

@app.patch("/me")
async def update_profile(profile: Profile, current_user: str = Depends(get_current_user)):
    session = Session()
    user = session.query(UserDB).filter_by(email=current_user).first()
    user.display_name = profile.display_name
    session.commit()
    return JSONResponse(content={"message": "Profile updated successfully"}, status_code=200)

# Define the error handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(content={"error": "Internal Server Error"}, status_code=500)

# Define the logging configuration
logger = get_logger(__name__)

# Define the security headers
secure_headers = SecureHeaders()

# Set the security headers
@app.middleware("http")
async def set_security_headers(request: Request, call_next):
    response = await call_next(request)
    secure_headers.set_headers(response)
    return response
