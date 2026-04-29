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
