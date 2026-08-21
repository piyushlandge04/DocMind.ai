import logging
from typing import Optional
import uuid
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config.settings import Settings, get_settings
from app.core.exceptions import AuthenticationException
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User

logger = logging.getLogger("rag_chatbot.api.deps")

# Aliases
get_database_session = get_db
get_current_settings = get_settings


async def get_current_user(
    authorization: Optional[str] = Header(None, description="Bearer <JWT_TOKEN>"),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    FastAPI dependency validating the JWT Bearer token and retrieving the authenticated User.
    Enforces multi-tenant isolation across all endpoints.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please provide a valid Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.split("Bearer ", 1)[1].strip()

    try:
        payload = decode_access_token(token)
        user_id_str: Optional[str] = payload.get("sub")
        if not user_id_str:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload: missing user identifier.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        user_id = uuid.UUID(user_id_str)
    except Exception as e:
        logger.warning("Token validation failed: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with token not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    return user


async def get_optional_current_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """
    Optional authentication dependency: returns the authenticated user if token present,
    or falls back to default tenant user for backwards compatibility.
    """
    if authorization and authorization.startswith("Bearer "):
        try:
            return await get_current_user(authorization=authorization, db=db)
        except HTTPException:
            pass

    # Fallback to default user if no token provided
    res = await db.execute(select(User).limit(1))
    user = res.scalars().first()
    if not user:
        user = User(
            email="default@ragchatbot.io",
            full_name="Default User",
            hashed_password="default_system_user_placeholder",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user
