from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class PatientCreate(BaseModel):
    name: str
    gender: str  # male | female | other
    birth_date: date
    blood_group: Optional[str] = None
    phone: Optional[str] = None
    district: Optional[str] = None
    village: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    category: Optional[str] = None
    occupation: Optional[str] = None
    has_kutcha_house: bool = False
    is_income_tax_payer: bool = False
    is_govt_employee: bool = False


class PatientOut(BaseModel):
    id: str
    public_token: str
    name: str
    gender: str
    birth_date: date
    blood_group: Optional[str]
    phone: Optional[str]
    district: Optional[str]
    village: Optional[str]
    emergency_contact_name: Optional[str]
    emergency_contact_phone: Optional[str]
    created_at: datetime


class ExtractedRecordOut(BaseModel):
    id: str
    document_id: str
    record_type: str
    label: str
    icd10_code: Optional[str]
    value_text: Optional[str]
    value_numeric: Optional[float]
    unit: Optional[str]
    doctor_name: Optional[str]
    hospital_name: Optional[str]
    recorded_date: date
    extraction_method: str
    extraction_confidence: Optional[float]


class DocumentOut(BaseModel):
    id: str
    filename: str
    document_type: str
    source: str
    ocr_confidence: Optional[float]
    uploaded_at: datetime
    records: list[ExtractedRecordOut]


class SocioEconomicUpdate(BaseModel):
    category: Optional[str] = None
    occupation: Optional[str] = None
    has_kutcha_house: bool = False
    is_income_tax_payer: bool = False
    is_govt_employee: bool = False


class PmjayCheckRequest(BaseModel):
    age: int
    category: str
    occupation: Optional[str] = None
    has_kutcha_house: bool = False
    is_income_tax_payer: bool = False
    is_govt_employee: bool = False
