from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class RegisterRequest(BaseModel):
    email: str
    password: str
    role: str = "job_seeker"


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    created_at: Optional[datetime] = None


class CompanySearchRequest(BaseModel):
    company_name: str
    mode: str = "quick"


class CompanyResponse(BaseModel):
    id: int
    name: str
    industry: Optional[str] = None
    founded_date: Optional[str] = None
    scale: Optional[str] = None
    operating_status: Optional[str] = None
