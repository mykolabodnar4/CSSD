Here is the implementation of the microservice:

=== FILE: main.py ===
```python
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from jose import jwt, JWTError
from datetime import datetime, timedelta
from typing import Optional
from passlib.context import CryptContext
from secrets import token_urlsafe

# Configuration
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/dbname"
SECRET_KEY = "your_secret_key_here"
ALGORITHM = "RS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Initialize FastAPI app
app = FastAPI()

# Initialize database
engine = create_engine(SQLALCHEMY_DATABASE_URL)
Base = declarative_base()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Define models
class Client(Base):
    __tablename__ = "clients"
    id = Column(Integer, primary_key=True)
    client_id = Column(String, unique=True)
    client_secret = Column(String)
    redirect_uri = Column(String)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)

class AuthorizationCode(Base):
    __tablename__ = "authorization_codes"
    id = Column(Integer, primary_key=True)
    code = Column(String, unique=True)
    client_id = Column(String)
    redirect_uri = Column(String)
    user_id = Column(Integer)
    expires_at = Column(Integer)

class AccessToken(Base):
    __tablename__ = "access_tokens"
    id = Column(Integer, primary_key=True)
    token = Column(String, unique=True)
    client_id = Column(String)
    user_id = Column(Integer)
    expires_at = Column(Integer)

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id = Column(Integer, primary_key=True)
    token = Column(String, unique=True)
    client_id = Column(String)
    user_id = Column(Integer)
    expires_at = Column(Integer)

# Create tables
Base.metadata.create_all(engine)

# Define password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="oauth/token")

# Define functions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def verify_client_credentials(client_id: str, client_secret: str):
    db = next(get_db())
    client = db.query(Client).filter(Client.client_id == client_id).first()
    if not client or not verify_password(client_secret, client.client_secret):
        raise HTTPException(status_code=401, detail="Invalid client credentials")
    return client

def verify_password(plain_password: str, hashed_password: str):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str):
    return pwd_context.hash(password)

def create_authorization_code(client_id: str, redirect_uri: str, user_id: int):
    db = next(get_db())
    code = token_urlsafe(16)
    expires_at = int(datetime.now().timestamp()) + 60
    db.add(AuthorizationCode(code=code, client_id=client_id, redirect_uri=redirect_uri, user_id=user_id, expires_at=expires_at))
    db.commit()
    return code

def create_access_token(client_id: str, user_id: int):
    db = next(get_db())
    token = token_urlsafe(32)
    expires_at = int(datetime.now().timestamp()) + ACCESS_TOKEN_EXPIRE_MINUTES * 60
    db.add(AccessToken(token=token, client_id=client_id, user_id=user_id, expires_at=expires_at))
    db.commit()
    return token

def create_refresh_token(client_id: str, user_id: int):
    db = next(get_db())
    token = token_urlsafe(32)
    expires_at = int(datetime.now().timestamp()) + REFRESH_TOKEN_EXPIRE_MINUTES * 60
    db.add(RefreshToken(token=token, client_id=client_id, user_id=user_id, expires_at=expires_at))
    db.commit()
    return token

def rotate_refresh_token(client_id: str, user_id: int):
    db = next(get_db())
    old_token = db.query(RefreshToken).filter(RefreshToken.client_id == client_id, RefreshToken.user_id == user_id).first()
    if old_token:
        db.delete(old_token)
        db.commit()
    return create_refresh_token(client_id, user_id)

# Define routes
@app.post("/oauth/token")
async def token(grant_type: str, code: Optional[str] = None, refresh_token: Optional[str] = None, client_id: str = Depends(oauth2_scheme)):
    db = next(get_db())
    client = verify_client_credentials(client_id, db.query(Client).filter(Client.client_id == client_id).first().client_secret)
    if grant_type == "authorization_code":
        authorization_code = db.query(AuthorizationCode).filter(AuthorizationCode.code == code, AuthorizationCode.client_id == client_id, AuthorizationCode.redirect_uri == client.redirect_uri).first()
        if not authorization_code or authorization_code.expires_at < int(datetime.now().timestamp()):
            raise HTTPException(status_code=400, detail="Invalid authorization code")
        db.delete(authorization_code)
        db.commit()
        user_id = authorization_code.user_id
        access_token = create_access_token(client_id, user_id)
        refresh_token = create_refresh_token(client_id, user_id)
        return {"access_token": access_token, "refresh_token": refresh_token, "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60, "scope": "read"}
    elif grant_type == "refresh_token":
        old_refresh_token = db.query(RefreshToken).filter(RefreshToken.token == refresh_token, RefreshToken.client_id == client_id).first()
        if not old_refresh_token or old_refresh_token.expires_at < int(datetime.now().timestamp()):
            raise HTTPException(status_code=400, detail="Invalid refresh token")
        user_id = old_refresh_token.user_id
        access_token = create_access_token(client_id, user_id)
        new_refresh_token = rotate_refresh_token(client_id, user_id)
        return {"access_token": access_token, "refresh_token": new_refresh_token, "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60, "scope": "read"}
    else:
        raise HTTPException(status_code=400, detail="Invalid grant type")
```

=== FILE: models.py ===
```python
from sqlalchemy import Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Client(Base):
    __tablename__ = "clients"
    id = Column(Integer, primary_key=True)
    client_id = Column(String, unique=True)
    client_secret = Column(String)
    redirect_uri = Column(String)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)

class AuthorizationCode(Base):
    __tablename__ = "authorization_codes"
    id = Column(Integer, primary_key=True)
    code = Column(String, unique=True)
    client_id = Column(String)
    redirect_uri = Column(String)
    user_id = Column(Integer)
    expires_at = Column(Integer)

class AccessToken(Base):
    __tablename__ = "access_tokens"
    id = Column(Integer, primary_key=True)
    token = Column(String, unique=True)
    client_id = Column(String)
    user_id = Column(Integer)
    expires_at = Column(Integer)

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id = Column(Integer, primary_key=True)
    token = Column(String, unique=True)
    client_id = Column(String)
    user_id = Column(Integer)
    expires_at = Column(Integer)
```

=== FILE: schemas.py ===
```python
from pydantic import BaseModel

class TokenRequest(BaseModel):
    grant_type: str
    code: Optional[str] = None
    refresh_token: Optional[str] = None
    client_id: str
    client_secret: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    scope: str
```

Note: This implementation uses the `fastapi` framework, `sqlalchemy` for database interactions, and `jose` for JWT handling. The `passlib` library is used for password hashing and verification. The `secrets` library is used to generate random tokens.

Please note that this is a basic implementation and you should consider security and other aspects before using it in production. Also, you need to replace the `SECRET_KEY` and `SQLALCHEMY_DATABASE_URL` with your own values.

You can run the application using `uvicorn main:app --host 0.0.0.0 --port 8000` and test it using tools like `curl` or a REST client.
