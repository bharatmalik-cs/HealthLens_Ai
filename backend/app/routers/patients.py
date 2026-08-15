import secrets

from fastapi import APIRouter, Depends, HTTPException

from app.db import get_pool
from app.dependencies import require_approved_admin, require_patient_access
from app.models import PatientCreate, PatientOut, SocioEconomicUpdate
from app.services.qr import generate_qr_base64

router = APIRouter(prefix="/api/patients", tags=["patients"])


@router.post("", response_model=PatientOut, status_code=201)
async def create_patient(payload: PatientCreate, user: dict = Depends(require_approved_admin)):
    pool = get_pool()
    public_token = secrets.token_urlsafe(12)
    row = await pool.fetchrow(
        """
        INSERT INTO patients (
            public_token, name, gender, birth_date, blood_group, phone, district, village,
            emergency_contact_name, emergency_contact_phone,
            category, occupation, has_kutcha_house, is_income_tax_payer, is_govt_employee
        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)
        RETURNING id, public_token, name, gender, birth_date, blood_group, phone, district,
                  village, emergency_contact_name, emergency_contact_phone, created_at
        """,
        public_token, payload.name, payload.gender, payload.birth_date, payload.blood_group,
        payload.phone, payload.district, payload.village, payload.emergency_contact_name,
        payload.emergency_contact_phone, payload.category, payload.occupation,
        payload.has_kutcha_house, payload.is_income_tax_payer, payload.is_govt_employee,
    )
    return dict(row) | {"id": str(row["id"])}


@router.patch("/{patient_id}/socioeconomic")
async def update_socioeconomic(patient_id: str, payload: SocioEconomicUpdate, user: dict = Depends(require_patient_access)):
    """Separate from the main patient record since this data is specifically
    collected for scheme-eligibility purposes, not core medical identity."""
    pool = get_pool()
    patient = await pool.fetchrow("SELECT id FROM patients WHERE id = $1", patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")

    await pool.execute(
        """UPDATE patients SET category = $1, occupation = $2, has_kutcha_house = $3,
           is_income_tax_payer = $4, is_govt_employee = $5 WHERE id = $6""",
        payload.category, payload.occupation, payload.has_kutcha_house,
        payload.is_income_tax_payer, payload.is_govt_employee, patient_id,
    )
    return {"success": True}


@router.get("", response_model=list[PatientOut])
async def list_patients(user: dict = Depends(require_approved_admin)):
    pool = get_pool()
    rows = await pool.fetch(
        """SELECT id, public_token, name, gender, birth_date, blood_group, phone, district,
                  village, emergency_contact_name, emergency_contact_phone, created_at
           FROM patients ORDER BY name ASC"""
    )
    return [dict(r) | {"id": str(r["id"])} for r in rows]


@router.get("/{patient_id}")
async def get_patient_timeline(patient_id: str, user: dict = Depends(require_patient_access)):
    pool = get_pool()
    patient = await pool.fetchrow("SELECT * FROM patients WHERE id = $1", patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")

    documents = await pool.fetch(
        "SELECT * FROM documents WHERE patient_id = $1 ORDER BY uploaded_at DESC", patient_id
    )
    records = await pool.fetch(
        "SELECT * FROM extracted_records WHERE patient_id = $1 ORDER BY recorded_date DESC", patient_id
    )

    records_by_doc: dict[str, list[dict]] = {}
    for r in records:
        doc_id = str(r["document_id"])
        records_by_doc.setdefault(doc_id, []).append(
            dict(r) | {"id": str(r["id"]), "document_id": doc_id, "patient_id": str(r["patient_id"])}
        )

    doc_list = []
    for d in documents:
        doc_id = str(d["id"])
        doc_list.append(dict(d) | {
            "id": doc_id,
            "patient_id": str(d["patient_id"]),
            "records": records_by_doc.get(doc_id, []),
        })

    return {
        "patient": dict(patient) | {"id": str(patient["id"])},
        "documents": doc_list,
    }


@router.get("/{patient_id}/summary")
async def doctor_summary(patient_id: str, user: dict = Depends(require_patient_access)):
    """One-click pre-appointment summary: diseases, allergies, current meds,
    last labs, and a plain-language generated summary line."""
    pool = get_pool()
    patient = await pool.fetchrow("SELECT * FROM patients WHERE id = $1", patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")

    diagnoses = await pool.fetch(
        """SELECT DISTINCT label, icd10_code FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'diagnosis' ORDER BY label""",
        patient_id,
    )
    allergies = await pool.fetch(
        """SELECT DISTINCT label FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'allergy' ORDER BY label""",
        patient_id,
    )
    medications = await pool.fetch(
        """SELECT DISTINCT ON (label) label, value_text, recorded_date FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'medication'
           ORDER BY label, recorded_date DESC""",
        patient_id,
    )
    recent_labs = await pool.fetch(
        """SELECT label, value_text, value_numeric, unit, recorded_date FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'lab_value'
           ORDER BY recorded_date DESC LIMIT 8""",
        patient_id,
    )

    diag_names = [d["label"] for d in diagnoses]
    allergy_names = [a["label"] for a in allergies]

    summary_line = f"{patient['name']}"
    if diag_names:
        summary_line += f" has a history of {', '.join(diag_names)}."
    else:
        summary_line += " has no diagnosed chronic conditions on record."
    if allergy_names:
        summary_line += f" Known allergies: {', '.join(allergy_names)}."
    if medications:
        summary_line += f" Currently on {len(medications)} tracked medication(s)."

    return {
        "patient_name": patient["name"],
        "blood_group": patient["blood_group"],
        "diagnoses": [dict(d) for d in diagnoses],
        "allergies": allergy_names,
        "current_medications": [dict(m) for m in medications],
        "recent_labs": [dict(l) for l in recent_labs],
        "summary": summary_line,
    }


@router.get("/{patient_id}/emergency-qr")
async def get_emergency_qr(patient_id: str, base_url: str = "http://localhost:5173", user: dict = Depends(require_patient_access)):
    pool = get_pool()
    patient = await pool.fetchrow("SELECT public_token FROM patients WHERE id = $1", patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")
    url = f"{base_url}/emergency/{patient['public_token']}"
    return {"url": url, "qr_image": generate_qr_base64(url)}
