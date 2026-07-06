"""Data Transfer Objects for the Identity API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterUserRequest(BaseModel):
    """Request model for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)
    phone_number: str | None = Field(default=None, max_length=20)


class RegisterUserResponse(BaseModel):
    """Response model for user registration."""

    user_id: str
    email: str


class CurrentUserResponse(BaseModel):
    """Response model for the current user's profile."""

    model_config = ConfigDict(from_attributes=True)

    user_id: str
    email: str
    is_active: bool
    roles: list[str]
    created_at: datetime
