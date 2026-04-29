from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyCookie
from app.db import async_session, User
from sqlalchemy.future import select
from passlib.hash import argon2

session_cookie = APIKeyCookie(name="session", auto_error=False)

async def get_current_user(session_id: str = Depends(session_cookie)):
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == int(session_id)))
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid session"
            )
        return user
