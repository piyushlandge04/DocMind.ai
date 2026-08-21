import logging
from typing import Optional
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import AuthenticationException, ConflictException, NotFoundException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import TokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse
from app.services.base import BaseService

logger = logging.getLogger("rag_chatbot.auth_service")


class AuthService(BaseService):
    """
    Handles user registration, authentication, JWT generation, and identity management.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def register_user(self, request: UserRegisterRequest) -> TokenResponse:
        """Registers a new tenant user with hashed password and generates JWT token."""
        # 1. Check for existing email
        query = select(User).where(User.email == request.email.lower().strip())
        res = await self.db.execute(query)
        existing = res.scalars().first()

        if existing:
            raise ConflictException(f"User with email '{request.email}' already exists")

        # 2. Hash password securely
        pwd_hash = hash_password(request.password)

        # 3. Create user in PostgreSQL
        user = User(
            email=request.email.lower().strip(),
            hashed_password=pwd_hash,
            full_name=request.full_name,
            is_active=True,
            is_superuser=False,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)

        logger.info("Successfully registered new user: %s (id: %s)", user.email, user.id)

        # 4. Generate JWT access token
        token = create_access_token(
            data={"sub": str(user.id), "email": user.email}
        )

        user_resp = UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            is_active=user.is_active,
            created_at=user.created_at,
        )

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            user=user_resp,
        )

    async def login_user(self, request: UserLoginRequest) -> TokenResponse:
        """Authenticates user credentials and issues JWT access token."""
        query = select(User).where(User.email == request.email.lower().strip())
        res = await self.db.execute(query)
        user = res.scalars().first()

        if not user:
            raise AuthenticationException("Invalid email or password")

        if not verify_password(request.password, user.hashed_password):
            raise AuthenticationException("Invalid email or password")

        if not user.is_active:
            raise AuthenticationException("User account is inactive")

        # Generate JWT access token
        token = create_access_token(
            data={"sub": str(user.id), "email": user.email}
        )

        user_resp = UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            is_active=user.is_active,
            created_at=user.created_at,
        )

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            user=user_resp,
        )

    async def get_user_by_id(self, user_id: uuid.UUID) -> User:
        """Retrieves user by UUID."""
        query = select(User).where(User.id == user_id)
        res = await self.db.execute(query)
        user = res.scalars().first()

        if not user:
            raise NotFoundException(f"User {user_id} not found")

        return user
