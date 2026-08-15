from fastapi import APIRouter, HTTPException

from app.db import get_pool

router = APIRouter(prefix="/api/emergency", tags=["emergency"])


@router.get("/{public_token}")
async def get_emergency_card(public_token: str):
    """
    No login, no patient_id in the URL — just the public token from the QR
    code. Deliberately returns only the minimum needed in an emergency:
    blood group, allergies, critical medicines, chronic diseases, emergency
    contacts. Never the full medical history — that's the whole point of
    this being a separate, narrower endpoint from the patient timeline.
    """
    pool = get_pool()
    patient = await pool.fetchrow(
        "SELECT id, name, blood_group, emergency_contact_name, emergency_contact_phone FROM patients WHERE public_token = $1",
        public_token,
    )
    if not patient:
        raise HTTPException(404, "Emergency card not found")

    allergies = await pool.fetch(
        """SELECT DISTINCT label FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'allergy'""",
        patient["id"],
    )
    chronic_diagnoses = await pool.fetch(
        """SELECT DISTINCT label FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'diagnosis'""",
        patient["id"],
    )
    critical_meds = await pool.fetch(
        """SELECT DISTINCT ON (label) label, value_text FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'medication'
           ORDER BY label, recorded_date DESC""",
        patient["id"],
    )

    return {
        "name": patient["name"],
        "blood_group": patient["blood_group"],
        "allergies": [a["label"] for a in allergies],
        "chronic_conditions": [d["label"] for d in chronic_diagnoses],
        "critical_medicines": [dict(m) for m in critical_meds],
        "emergency_contact_name": patient["emergency_contact_name"],
        "emergency_contact_phone": patient["emergency_contact_phone"],
        "national_ambulance_number": "108",  # India's real, free, nationwide ambulance number
    }
