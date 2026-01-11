"""
Pydantic schemas for User model validation
Provides request/response validation for user-related operations
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from app.models.user import UserRole


class UserBase(BaseModel):
    """
    Base user schema with common fields
    """
    email: str = Field(..., description="User email address", examples=["user@example.com"])
    username: str = Field(..., min_length=3, max_length=50, description="Unique username", examples=["johndoe"])


class UserCreate(UserBase):
    """
    Schema for user creation requests
    """
    password: str = Field(..., min_length=8, description="User password", examples=["SecurePass123"])
    role: UserRole = Field(default=UserRole.CUSTOMER, description="User role", examples=[UserRole.CUSTOMER])

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "email": "john.doe@example.com",
                    "username": "johndoe",
                    "password": "SecurePass123",
                    "role": "customer"
                }
            ]
        }
    }

    @field_validator('password')
    @classmethod
    def password_must_be_strong(cls, v):
        """
        Validate password strength requirements
        """
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')

        # Check for at least one uppercase letter
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')

        # Check for at least one lowercase letter
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')

        # Check for at least one digit
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')

        return v


class UserUpdate(BaseModel):
    """
    Schema for user update requests
    All fields are optional for partial updates
    """
    email: Optional[str] = Field(None, description="User email address")
    username: Optional[str] = Field(None, min_length=3, max_length=50, description="Unique username")
    password: Optional[str] = Field(None, min_length=8, description="User password")


class UserResponse(UserBase):
    """
    Schema for user response data
    """
    id: int
    role: UserRole
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserLogin(BaseModel):
    """
    Schema for user login requests
    """
    username: str = Field(..., description="Username or email", examples=["johndoe"])
    password: str = Field(..., description="User password", examples=["SecurePass123"])

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "username": "johndoe",
                    "password": "SecurePass123"
                }
            ]
        }
    }


class Token(BaseModel):
    """
    Schema for authentication token response
    """
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """
    Schema for token payload data
    """
    username: Optional[str] = None
    user_id: Optional[int] = None
    role: Optional[UserRole] = None