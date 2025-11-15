"""
User Schemas.

Pydantic models for user-related data validation.

TODO:
- Define UserCreate schema
- Define UserLogin schema
- Define UserResponse schema
- Define Token schema
- Add validation rules
"""

# from pydantic import BaseModel, EmailStr, Field
# from typing import Optional
# from datetime import datetime

# class UserBase(BaseModel):
#     """Base user schema."""
#     email: EmailStr
#     username: str
#     role: str = "student"  # student or teacher

# class UserCreate(UserBase):
#     """Schema for user registration."""
#     password: str = Field(..., min_length=8)
#     full_name: str

# class UserLogin(BaseModel):
#     """Schema for user login."""
#     email: EmailStr
#     password: str

# class UserResponse(UserBase):
#     """Schema for user response."""
#     id: str
#     full_name: str
#     created_at: datetime
#     is_active: bool = True
    
#     class Config:
#         from_attributes = True

# class Token(BaseModel):
#     """Schema for JWT token."""
#     access_token: str
#     token_type: str = "bearer"

# class TokenData(BaseModel):
#     """Schema for token payload."""
#     user_id: Optional[str] = None
#     email: Optional[str] = None

# TODO: Add more user-related schemas as needed
# TODO: Add validation rules
# TODO: Add documentation strings
