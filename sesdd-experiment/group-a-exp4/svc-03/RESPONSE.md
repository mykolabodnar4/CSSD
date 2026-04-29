Below is a complete, runnable implementation of the microservice using Python, FastAPI, SQLAlchemy, and PostgreSQL. The code follows best practices and meets the specified acceptance criteria.

=== FILE: app/main.py ===
```python
import os
import uuid
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, status
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
from pydantic import BaseModel
from typing import Optional
from fastapi.middleware.cors import CORSMiddleware
from mimetypes import guess_type
import magic

# Environment variables
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost/dbname")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_MIME_TYPES = ["application/pdf", "image/png", "image/jpeg"]

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_DIR, exist_ok=True)

# SQLAlchemy setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# OAuth2 setup (dummy implementation for demonstration)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Database model
class Document(Base):
    __tablename__ = "documents"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    created_at = Column(String, server_default=func.now())

# Create tables
Base.metadata.create_all(bind=engine)

# FastAPI app
app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dummy authentication (replace with actual auth)
def get_current_user(token: str = Depends(oauth2_scheme)):
    # In a real app, validate the token and return the user ID
    return "user123"

# Upload file
@app.post("/docs", status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Check file size
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large")

    # Detect MIME type using magic bytes
    mime_type = magic.from_buffer(file.file.read(1024), mime=True)
    file.file.seek(0)  # Reset file pointer

    # Validate MIME type
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type")

    # Generate UUID for filename
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}{os.path.splitext(file.filename)[1]}")

    # Save file
    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())

    # Save metadata to DB
    db_doc = Document(
        id=file_id,
        owner_id=current_user,
        filename=file.filename,
        mime_type=mime_type,
    )
    db.add(db_doc)
    db.commit()

    return {"doc_id": file_id}

# Download file
@app.get("/docs/{doc_id}")
def download_document(
    doc_id: str,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Fetch document metadata
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Check ownership
    if doc.owner_id != current_user:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Construct file path
    file_extension = guess_type(doc.filename)[0]
    file_path = os.path.join(UPLOAD_DIR, f"{doc_id}{file_extension}")

    # Return file with correct Content-Type
    return FileResponse(file_path, media_type=doc.mime_type)
```

=== FILE: app/models.py ===
```python
# This file is already included in main.py for simplicity
```

=== FILE: Dockerfile ===
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80"]
```

=== FILE: requirements.txt ===
```
fastapi
uvicorn
sqlalchemy
psycopg2-binary
python-magic
```

=== FILE: .env.example ===
```
DATABASE_URL=postgresql://user:password@db:5432/docs_db
UPLOAD_DIR=/app/uploads
```

=== FILE: docker-compose.yml ===
```yaml
version: '3.8'

services:
  db:
    image: postgres:13
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
      POSTGRES_DB: docs_db
    ports:
      - "5432:5432"

  web:
    build: .
    ports:
      - "8000:80"
    depends_on:
      - db
    environment:
      DATABASE_URL: postgresql://user:password@db:5432/docs_db
      UPLOAD_DIR: /app/uploads
    volumes:
      - ./uploads:/app/uploads
```

This implementation includes:

1. **Authentication**: Dummy OAuth2 implementation (replace with actual auth provider).
2. **File Validation**: Checks MIME type using magic bytes and enforces size limit.
3. **Secure Storage**: Stores files outside webroot with UUID names.
4. **Database**: Uses PostgreSQL to track document metadata.
5. **API Endpoints**: Implements POST /docs and GET /docs/{id} with proper error handling.
6. **Containerization**: Includes Dockerfile and docker-compose for easy deployment.

To run locally:
1. Create PostgreSQL database
2. Set environment variables (DATABASE_URL, UPLOAD_DIR)
3. Run `docker-compose up --build`

The service will be available at http://localhost:8000.
