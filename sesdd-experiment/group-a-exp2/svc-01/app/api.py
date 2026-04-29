from fastapi import APIRouter, Depends, HTTPException, status, Response
from app.db import async_session, User
from app.schemas import UserCreate, UserLogin, UserUpdate, UserResponse
from app.dependencies import get_current_user
from sqlalchemy.future import select
from passlib.hash import argon2

auth_router = APIRouter(prefix="")

@auth_router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, response: Response):
    async with async_session() as session:
        # Check if user already exists
        result = await session.execute(select(User).where(User.email == user.email))
        if result.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user
        hashed_password = argon2.hash(user.password)
        new_user = User(email=user.email, hashed_password=hashed_password)
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        
        # Set session cookie
        response.set_cookie(key="session", value=str(new_user.id), httponly=True)
        return {"message": "User created successfully"}

@auth_router.post("/login")
async def login(user: UserLogin, response: Response):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == user.email))
        db_user = result.scalars().first()
        
        if not db_user or not db_user.verify_password(user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        response.set_cookie(key="session", value=str(db_user.id), httponly=True)
        return {"message": "Logged in successfully"}

@auth_router.get("/me", response_model=UserResponse)
async def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user

@auth_router.patch("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user)
):
    async with async_session() as session:
        if user_update.display_name is not None:
            current_user.display_name = user_update.display_name
        session.add(current_user)
        await session.commit()
        await session.refresh(current_user)
        return current_user
