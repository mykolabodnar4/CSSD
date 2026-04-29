Here is the implementation of the microservice:

=== FILE: main.py ===
```python
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel
import uuid
import os
import magic

app = FastAPI()

# Database setup
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@host:port/dbname"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# OAuth2 setup
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password = Column(String)

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    filename = Column(String)
    mime_type = Column(String)
    file_path = Column(String)

Base.metadata.create_all(engine)

# File storage setup
FILE_STORAGE_DIR = "/path/to/file/storage"

# Authentication
class Token(BaseModel):
    access_token: str
    token_type: str

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# Document upload
@app.post("/docs", response_model=Document, status_code=201)
async def upload_document(file: UploadFile = File(...), token: str = Depends(oauth2_scheme)):
    user = get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if file.filename.split(".")[-1] not in ["pdf", "png", "jpg", "jpeg"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, PNG, and JPEG files are allowed",
        )
    if file.file.seek(0, os.SEEK_END) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 10 MB",
        )
    file.file.seek(0)
    mime_type = magic.from_buffer(file.file.read(1024), mime=True)
    file.file.seek(0)
    filename = str(uuid.uuid4())
    file_path = os.path.join(FILE_STORAGE_DIR, filename)
    with open(file_path, "wb") as f:
        f.write(file.file.read())
    db = SessionLocal()
    document = Document(user_id=user.id, filename=file.filename, mime_type=mime_type, file_path=file_path)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document

# Document download
@app.get("/docs/{id}")
async def download_document(id: int, token: str = Depends(oauth2_scheme)):
    user = get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    db = SessionLocal()
    document = db.query(Document).filter(Document.id == id).first()
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )
    if document.user_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="You do not own this document",
        )
    file_path = document.file_path
    file_name = document.filename
    mime_type = document.mime_type
    return Response(content=open(file_path, "rb").read(), media_type=mime_type, headers={"Content-Disposition": f"attachment; filename={file_name}"})

def get_current_user(token: str):
    # Implement token verification logic here
    # For demonstration purposes, assume the token is valid
    return User(id=1, username="john_doe")

def authenticate_user(username: str, password: str):
    # Implement user authentication logic here
    # For demonstration purposes, assume the user exists and the password is correct
    return User(id=1, username="john_doe")

def create_access_token(data: dict, expires_delta: timedelta):
    # Implement access token creation logic here
    # For demonstration purposes, assume the token is created
    return "access_token"
```

=== FILE: models.py ===
```python
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password = Column(String)

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    filename = Column(String)
    mime_type = Column(String)
    file_path = Column(String)
```

=== FILE: requirements.txt ===
```
fastapi
sqlalchemy
python-magic
passlib
```

Note: You need to install the required packages using `pip install -r requirements.txt` and create the database tables using `alembic init` and `alembic upgrade head`. Additionally, you need to implement the token verification, user authentication, and access token creation logic. This example assumes a simple authentication mechanism for demonstration purposes.
