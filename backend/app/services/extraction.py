"""
Extracts structured medical entities (diagnoses, medications, allergies, lab
values, vaccinations, surgeries, blood group) from raw OCR text.

Two extraction paths:
1. Rule-based (default, always available) — regex + keyword matching tuned
   for Indian prescriptions/lab reports. Works completely offline, no API
   key needed. This is what keeps the platform demo-able even with no wifi
   or API quota at a hackathon venue.
2. LLM-enhanced (optional) — if ANTHROPIC_API_KEY is set, sends the OCR
   text to Claude for higher-recall extraction on messy/handwritten text
   the regex patterns miss. Falls back to rule-based silently if the call
   fails for any reason, so a bad network moment never breaks an upload.

Every extracted record is tagged with extraction_method so the UI can
show which path produced it and communicate confidence honestly.
"""

import json
import re
from dataclasses import dataclass
from datetime import date

import httpx

from app.config import settings
from app.services.diagnosis_coding import match_diagnosis_to_icd10

CURRENT_YEAR = date.today().year


@dataclass
class ExtractedRecord:
    record_type: str  # diagnosis | medication | allergy | lab_value | vaccination | surgery | blood_group
    label: str
    icd10_code: str | None = None
    value_text: str | None = None
    value_numeric: float | None = None
    unit: str | None = None
    doctor_name: str | None = None
    hospital_name: str | None = None
    recorded_date: date | None = None
    extraction_method: str = "rule_based"
    extraction_confidence: float = 0.7


COMMON_DRUGS = [
    "metformin", "amlodipine", "atorvastatin", "losartan", "telmisartan",
    "paracetamol", "azithromycin", "amoxicillin", "ibuprofen", "omeprazole",
    "pantoprazole", "insulin", "aspirin", "clopidogrel", "levothyroxine",
    "cetirizine", "montelukast", "salbutamol", "metronidazole", "ciprofloxacin",
    "glimepiride", "rosuvastatin", "enalapril", "furosemide", "dolo",
]

LAB_VALUE_PATTERNS = [
    (r"\bblood\s*pressure\D{0,10}(\d{2,3})\s*/\s*(\d{2,3})\b", "Blood pressure", "mmHg"),
    (r"\b(?:blood\s*sugar|glucose|fbs|rbs)\D{0,15}(\d{2,3}(?:\.\d+)?)\s*mg/?dl", "Blood sugar", "mg/dL"),
    (r"\bcholesterol\D{0,15}(\d{2,3}(?:\.\d+)?)\s*mg/?dl", "Cholesterol", "mg/dL"),
    (r"\b(?:hemoglobin|haemoglobin|hb)\D{0,10}(\d{1,2}(?:\.\d+)?)\s*g/?dl", "Hemoglobin", "g/dL"),
    (r"\bweight\D{0,10}(\d{2,3}(?:\.\d+)?)\s*kg", "Weight", "kg"),
]

BLOOD_GROUP_PATTERN = r"\b(A|B|AB|O)\s?([+-]|positive|negative)\b"

DATE_PATTERNS = [
    r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b",
    r"\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b",
]

DOCTOR_PATTERN = r"\bDr\.?\s+([A-Z][a-zA-Z.]+(?:\s+[A-Z][a-zA-Z.]+){0,2})"
HOSPITAL_KEYWORDS = ["hospital", "clinic", "medical center", "medical centre", "phc", "chc"]


def _find_date(text: str) -> date | None:
    for pattern in DATE_PATTERNS:
        match = re.search(pattern, text)
        if match:
            groups = match.groups()
            try:
                if len(groups[0]) == 4:
                    y, m, d = int(groups[0]), int(groups[1]), int(groups[2])
                else:
                    d, m, y = int(groups[0]), int(groups[1]), int(groups[2])
                if 1 <= m <= 12 and 1 <= d <= 31 and 2000 <= y <= CURRENT_YEAR:
                    return date(y, m, d)
            except ValueError:
                continue
    return None


def _find_doctor(text: str) -> str | None:
    match = re.search(DOCTOR_PATTERN, text)
    return match.group(0).strip() if match else None


def _find_hospital(text: str) -> str | None:
    lower = text.lower()
    for kw in HOSPITAL_KEYWORDS:
        idx = lower.find(kw)
        if idx != -1:
            start = max(0, idx - 40)
            snippet = text[start: idx + len(kw)].strip()
            return snippet.split("\n")[-1].strip()[:80]
    return None


def extract_rule_based(text: str) -> list[ExtractedRecord]:
    records: list[ExtractedRecord] = []
    lower = text.lower()
    recorded_date = _find_date(text) or date.today()
    doctor = _find_doctor(text)
    hospital = _find_hospital(text)

    seen_codes: set[str] = set()
    for window in re.findall(r"[a-zA-Z ,\-]{3,40}", text):
        match = match_diagnosis_to_icd10(window)
        if match and match.code not in seen_codes:
            seen_codes.add(match.code)
            records.append(ExtractedRecord(
                record_type="diagnosis", label=match.standard_name, icd10_code=match.code,
                doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
            ))

    for drug in COMMON_DRUGS:
        if drug in lower:
            dosage_match = re.search(rf"{drug}\D{{0,10}}(\d+\s?mg)", lower)
            records.append(ExtractedRecord(
                record_type="medication", label=drug.capitalize(),
                value_text=dosage_match.group(1) if dosage_match else None,
                doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
            ))

    for match in re.finditer(r"allerg(?:y|ic)\s*(?:to)?\s*[:\-]?\s*([a-zA-Z, ]{2,40})", lower):
        substance = match.group(1).strip().split(".")[0][:40]
        if substance:
            records.append(ExtractedRecord(
                record_type="allergy", label=substance.title(),
                doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
            ))

    for pattern, label, unit in LAB_VALUE_PATTERNS:
        match = re.search(pattern, lower)
        if match:
            if label == "Blood pressure":
                value_text = f"{match.group(1)}/{match.group(2)}"
                records.append(ExtractedRecord(
                    record_type="lab_value", label=label, value_text=value_text, unit=unit,
                    doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
                ))
            else:
                records.append(ExtractedRecord(
                    record_type="lab_value", label=label, value_numeric=float(match.group(1)), unit=unit,
                    doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
                ))

    bg_match = re.search(BLOOD_GROUP_PATTERN, text)
    if bg_match:
        sign = "+" if "positive" in bg_match.group(2).lower() or bg_match.group(2) == "+" else "-"
        records.append(ExtractedRecord(
            record_type="blood_group", label=f"{bg_match.group(1)}{sign}",
            doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
        ))

    if "vaccin" in lower:
        records.append(ExtractedRecord(
            record_type="vaccination", label="Vaccination record",
            doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
        ))
    if re.search(r"\bsurger(y|ies)\b|\boperation\b", lower):
        records.append(ExtractedRecord(
            record_type="surgery", label="Surgical record",
            doctor_name=doctor, hospital_name=hospital, recorded_date=recorded_date,
        ))

    return records


async def extract_with_llm(text: str) -> list[ExtractedRecord] | None:
    """
    Optional higher-recall extraction via Claude, used only when
    ANTHROPIC_API_KEY is configured. Returns None on any failure so the
    caller falls back to the rule-based extractor without crashing the
    upload flow.
    """
    if not settings.anthropic_api_key:
        return None

    prompt = (
        "Extract structured medical entities from this OCR'd document text as a JSON array. "
        "Each item must have: record_type (one of diagnosis, medication, allergy, lab_value, "
        "vaccination, surgery, blood_group), label, value_text (or null), value_numeric (or null), "
        "unit (or null). Return ONLY the JSON array, no other text.\n\n"
        f"Document text:\n{text[:4000]}"
    )

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-sonnet-4-6",
                    "max_tokens": 1500,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            content = resp.json()["content"][0]["text"]
            items = json.loads(content)
            recorded_date = date.today()
            return [
                ExtractedRecord(
                    record_type=item["record_type"],
                    label=item["label"],
                    value_text=item.get("value_text"),
                    value_numeric=item.get("value_numeric"),
                    unit=item.get("unit"),
                    recorded_date=recorded_date,
                    extraction_method="llm",
                    extraction_confidence=0.85,
                )
                for item in items
            ]
    except Exception:
        return None


async def extract_records(text: str) -> list[ExtractedRecord]:
    if settings.anthropic_api_key:
        llm_records = await extract_with_llm(text)
        if llm_records:
            return llm_records
    return extract_rule_based(text)
