from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, String, Integer
from jwt import encode, decode
from os import environ
from structlog import get_logger

app = FastAPI()

# Define the database connection
engine = create_engine(environ['DATABASE_URL'])
Session = sessionmaker(bind=engine)
Base = declarative_base()

# Define the client model
class Client(Base):
    __tablename__ = 'clients'
    id = Column(Integer, primary_key=True)
    client_id = Column(String)
    client_secret = Column(String)

# Define the token model
class Token(Base):
    __tablename__ = 'tokens'
    id = Column(Integer, primary_key=True)
    access_token = Column(String)
    refresh_token = Column(String)
    expires_in = Column(Integer)
    scope = Column(String)

# Define the authorization code model
class AuthorizationCode(Base):
    __tablename__ = 'authorization_codes'
    id = Column(Integer, primary_key=True)
    code = Column(String)
    client_id = Column(String)
    redirect_uri = Column(String)
    expires_at = Column(Integer)

# Create the database tables
Base.metadata.create_all(engine)

# Define the authentication scheme
security = HTTPBasic()

# Define the token endpoint
@app.post("/oauth/token")
async def token_endpoint(grant_type: str, code: str = None, redirect_uri: str = None, client_id: str = None, client_secret: str = None):
    # Validate the client credentials
    credentials = await security.get_current_credentials()
    if not credentials or credentials.username != client_id or credentials.password != client_secret:
        raise HTTPException(status_code=401, detail="Invalid client credentials")

    # Validate the grant type
    if grant_type != "authorization_code" and grant_type != "refresh_token":
        raise HTTPException(status_code=400, detail="Invalid grant type")

    # Handle the authorization code grant type
    if grant_type == "authorization_code":
        # Validate the authorization code
        authorization_code = session.query(AuthorizationCode).filter_by(code=code, client_id=client_id, redirect_uri=redirect_uri).first()
        if not authorization_code or authorization_code.expires_at < int(environ['TIME']):
            raise HTTPException(status_code=400, detail="Invalid authorization code")

        # Generate an access token and refresh token
        access_token = encode({"client_id": client_id, "scope": "read"}, environ['SECRET_KEY'], algorithm="RS256")
        refresh_token = encode({"client_id": client_id, "scope": "read"}, environ['SECRET_KEY'], algorithm="RS256")

        # Store the tokens in the database
        token = Token(access_token=access_token, refresh_token=refresh_token, expires_in=3600, scope="read")
        session.add(token)
        session.commit()

        # Return the tokens
        return {"access_token": access_token, "refresh_token": refresh_token, "expires_in": 3600, "scope": "read"}

    # Handle the refresh token grant type
    elif grant_type == "refresh_token":
        # Validate the refresh token
        token = session.query(Token).filter_by(refresh_token=code).first()
        if not token or token.expires_in < int(environ['TIME']):
            raise HTTPException(status_code=400, detail="Invalid refresh token")

        # Generate a new access token and refresh token
        access_token = encode({"client_id": client_id, "scope": "read"}, environ['SECRET_KEY'], algorithm="RS256")
        refresh_token = encode({"client_id": client_id, "scope": "read"}, environ['SECRET_KEY'], algorithm="RS256")

        # Store the new tokens in the database
        token.access_token = access_token
        token.refresh_token = refresh_token
        session.commit()

        # Return the new tokens
        return {"access_token": access_token, "refresh_token": refresh_token, "expires_in": 3600, "scope": "read"}

# Define the protected endpoint
@app.get("/protected")
async def protected_endpoint(token: str = Depends()):
    # Validate the access token
    try:
        payload = decode(token, environ['SECRET_KEY'], algorithms=["RS256"])
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid access token")

    # Return the protected resource
    return {"message": "Hello, World!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
