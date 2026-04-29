from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
import jwt
import os
from secure import Secure
from structlog import get_logger

# Load environment variables
DB_USER = os.environ.get('DB_USER')
DB_PASSWORD = os.environ.get('DB_PASSWORD')
DB_HOST = os.environ.get('DB_HOST')
DB_NAME = os.environ.get('DB_NAME')
JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')

# Create database engine
engine = create_engine(f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}')

# Create session maker
Session = sessionmaker(bind=engine)

# Create base class for models
Base = declarative_base()

# Define note model
class Note(Base):
    __tablename__ = 'notes'
    id = Column(Integer, primary_key=True)
    title = Column(String)
    body = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer)

# Create note table
Base.metadata.create_all(engine)

# Define search request model
class SearchRequest(BaseModel):
    q: str
    from_date: datetime
    to_date: datetime
    tag: str
    page: int
    size: int

# Define authentication scheme
auth_scheme = HTTPBearer()

# Create FastAPI app
app = FastAPI()

# Set security headers
secure = Secure()
app.add_middleware(secure)

# Define logger
logger = get_logger()

# Define rate limiter
from fastapi_rate_limit import RateLimitExceeded
from fastapi_rate_limit import RateLimiter

limiter = RateLimiter(key_func=get_remote_address)

# Define route for searching notes
@app.get("/search")
@limiter.limit("60/minute")
async def search_notes(
    search_request: SearchRequest,
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme),
):
    try:
        # Verify JWT token
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=['HS256'])
        user_id = payload['user_id']

        # Create database session
        session = Session()

        # Query notes
        notes = session.query(Note).filter(
            Note.user_id == user_id,
            Note.title.ilike(f'%{search_request.q}%'),
            Note.body.ilike(f'%{search_request.q}%'),
            Note.created_at >= search_request.from_date,
            Note.created_at <= search_request.to_date,
        ).offset((search_request.page - 1) * search_request.size).limit(search_request.size).all()

        # Return notes
        return [{"id": note.id, "title": note.title, "body": note.body} for note in notes]

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    except SQLAlchemyError as e:
        logger.error(e)
        raise HTTPException(status_code=500, detail="Internal server error")
    except RateLimitExceeded:
        raise HTTPException(status_code=429, detail="Too many requests")
