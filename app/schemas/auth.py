from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    """Payload for user registration."""

    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=6, max_length=128, description="User password")
    full_name: Optional[str] = Field(None, max_length=255, description="Full name")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "analyst@enterprise.com",
                "password": "SecurePassword123!",
                "full_name": "Jane Analyst",
            }
        }
    )


class UserLoginRequest(BaseModel):
    """Payload for user authentication."""

    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., description="User password")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "analyst@enterprise.com",
                "password": "SecurePassword123!",
            }
        }
    )


class UserResponse(BaseModel):
    """Public user identity contract."""

    id: uuid.UUID
    email: EmailStr
    full_name: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """JWT Token bearer response."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                    "email": "analyst@enterprise.com",
                    "full_name": "Jane Analyst",
                    "is_active": True,
                    "created_at": "2026-08-19T02:00:00Z",
                },
            }
        }
    )
