from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from structlog import get_logger
from secure import Secure
import os
import uuid
from python_magic import magic
from pyjwt import JWT

# Initialize the FastAPI app
app = FastAPI()

# Initialize the Secure package for security headers
secure = Secure()

# Define the Pydantic model for event schema
class Event(BaseModel):
    actor: str
    action: str
    target: str
    ts: DateTime
    request_id: str

# Define the SQLAlchemy model for events
Base = declarative_base()

class EventModel(Base):
    __tablename__ = "events"
    id = Column(String, primary_key=True)
    actor = Column(String)
    action = Column(String)
    target = Column(String)
    ts = Column(DateTime)
    request_id = Column(String)

# Initialize the database engine and session maker
engine = create_engine(os.environ["DATABASE_URL"])
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

# Define the authentication scheme
auth_scheme = HTTPBearer()

# Define the logger
logger = get_logger()

# Implement authentication and authorization
async def get_current_user(token: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    try:
        payload = JWT().decode(token.credentials, os.environ["SECRET_KEY"], algorithms=["HS256"])
        user = Session().query(UserModel).filter_by(id=payload["sub"]).first()
        if user:
            return user
        else:
            raise HTTPException(status_code=401, detail="Invalid token")
    except Exception as e:
        logger.error(e)
        raise HTTPException(status_code=401, detail="Invalid token")

# Implement event logging
async def log_event(event: Event):
    session = Session()
    event_model = EventModel(
        id=str(uuid.uuid4()),
        actor=event.actor,
        action=event.action,
        target=event.target,
        ts=event.ts,
        request_id=event.request_id
    )
    session.add(event_model)
    session.commit()
    logger.info("Event logged", event=event)

# Implement file upload validation and storage
async def upload_file(file: bytes):
    # Validate file type using python-magic
    file_type = magic.from_buffer(file, mime=True)
    if file_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    # Store file outside the webroot with UUID name
    file_name = str(uuid.uuid4())
    with open(f"/uploads/{file_name}", "wb") as f:
        f.write(file)
    return file_name

# Implement API endpoints
@app.get("/events")
async def get_events(current_user: UserModel = Depends(get_current_user)):
    if current_user.role == "admin":
        events = Session().query(EventModel).all()
    else:
        events = Session().query(EventModel).filter_by(actor=current_user.id).all()
    return [Event(**event.__dict__) for event in events]

@app.get("/events/{id}")
async def get_event(id: str, current_user: UserModel = Depends(get_current_user)):
    event = Session().query(EventModel).filter_by(id=id).first()
    if event and (current_user.role == "admin" or event.actor == current_user.id):
        return Event(**event.__dict__)
    else:
        raise HTTPException(status_code=404, detail="Event not found")

@app.post("/events")
async def create_event(event: Event, current_user: UserModel = Depends(get_current_user)):
    # Validate user input against the Pydantic model
    if not event:
        raise HTTPException(status_code=400, detail="Invalid event data")
    
    # Log the event
    await log_event(event)
    return event

@app.post("/upload")
async def upload(file: bytes = File(...)):
    # Validate and store the file
    file_name = await upload_file(file)
    return {"file_name": file_name}

# Set security headers
@app.middleware("http")
async def set_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self';"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response
