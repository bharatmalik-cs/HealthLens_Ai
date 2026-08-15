from datetime import date

from pydantic import BaseModel, EmailStr


class PatientSignup(BaseModel):
    email: EmailStr
    password: str
    name: str
    gender: str
    birth_date: date
    district: str | None = None


class AdminSignup(BaseModel):
    email: EmailStr
    password: str
    hospital_name: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    role: str
    patient_id: str | None = None
    is_approved: bool | None = None
