from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from structlog import get_logger
import jwt
import os
from secure import Secure

# Define the database connection string and JWT secret key as environment variables
DATABASE_URL = os.environ["DATABASE_URL"]
JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]

# Create the database engine and session maker
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

# Define the database model for notes
Base = declarative_base()
class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    body = Column(String)
    user_id = Column(Integer)

# Create the database tables
Base.metadata.create_all(engine)

# Define the Pydantic model for the search query parameters
class SearchQuery(BaseModel):
    q: str
    from_date: str
    to_date: str
    tag: str

# Define the FastAPI app
app = FastAPI()

# Define the security scheme for authentication
security = HTTPBearer()

# Define the custom error handler
@app.exception_handler(HTTPException)
async def custom_error_handler(request, exc):
    return {"error": "Generic error message"}

# Define the route for searching notes
@app.get("/search")
async def search_notes(
    search_query: SearchQuery,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    # Verify the JWT token
    try:
        payload = jwt.decode(
            credentials.credentials, JWT_SECRET_KEY, algorithms=["HS256"]
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Get the user ID from the payload
    user_id = payload["user_id"]

    # Create a database session
    session = Session()

    # Define the query parameters
    query = session.query(Note)
    query = query.filter(Note.user_id == user_id)

    # Apply the search query parameters
    if search_query.q:
        query = query.filter(Note.title.ilike(f"%{search_query.q}%"))
    if search_query.from_date:
        query = query.filter(Note.created_at >= search_query.from_date)
    if search_query.to_date:
        query = query.filter(Note.created_at <= search_query.to_date)
    if search_query.tag:
        query = query.filter(Note.tags.ilike(f"%{search_query.tag}%"))

    # Paginate the results
    page = int(request.query_params.get("page", 1))
    size = int(request.query_params.get("size", 10))
    query = query.offset((page - 1) * size).limit(size)

    # Execute the query and return the results
    results = query.all()
    return [{"id": note.id, "title": note.title, "body": note.body} for note in results]

# Set the security headers
secure = Secure()
secure.set_headers(app)

# Run the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
