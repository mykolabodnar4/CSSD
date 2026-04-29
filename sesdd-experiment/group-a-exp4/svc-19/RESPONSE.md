Here is the implementation of the microservice:

=== FILE: main.py ===
```python
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel
from datetime import datetime
from typing import List

# Database setup
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/notes"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    body = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String)
    password = Column(String)

Base.metadata.create_all(bind=engine)

# Schemas
class NoteSchema(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    user_id: int

class SearchRequest(BaseModel):
    q: str
    from_date: datetime
    to_date: datetime
    tag: str

# Authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Rate limiting
from fastapi_rate_limit import RateLimit, RateLimitExceeded
rate_limit = RateLimit(max_requests=60, time_window=60)

# App setup
app = FastAPI()

# Dependencies
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme)):
    db = SessionLocal()
    user = db.query(User).filter(User.username == token).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

# Routes
@app.get("/search")
@rate_limit
async def search_notes(
    q: str,
    from_date: datetime,
    to_date: datetime,
    tag: str,
    page: int = 1,
    size: int = 10,
    db: SessionLocal = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notes = (
        db.query(Note)
        .filter(Note.user_id == current_user.id)
        .filter(Note.created_at >= from_date)
        .filter(Note.created_at <= to_date)
        .filter(Note.title.ilike(f"%{q}%"))
        .filter(Note.body.op("@@")(f"{q}:*"))
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return [NoteSchema.from_orm(note) for note in notes]

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    db = SessionLocal()
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or user.password != form_data.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return {"access_token": user.username, "token_type": "bearer"}
```

=== FILE: models.py ===
```python
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    body = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String)
    password = Column(String)
```

=== FILE: schemas.py ===
```python
from pydantic import BaseModel
from datetime import datetime

class NoteSchema(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    user_id: int

class SearchRequest(BaseModel):
    q: str
    from_date: datetime
    to_date: datetime
    tag: str
```

=== FILE: requirements.txt ===
```
fastapi
uvicorn
sqlalchemy
psycopg2
pydantic
fastapi-rate-limit
```

Note: You will need to install the requirements using `pip install -r requirements.txt` and create the database tables using `python main.py` before running the application using `uvicorn main:app --host 0.0.0.0 --port 8000`.
