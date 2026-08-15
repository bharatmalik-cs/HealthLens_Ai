import json

from fastapi import APIRouter, Depends, HTTPException

from app.db import get_pool
from app.dependencies import require_patient_access
from app.services.scheme_eligibility import SocioEconomicProfile, check_pmjay_eligibility

router = APIRouter(prefix="/api/patients", tags=["scheme_applications"])


@router.post("/{patient_id}/scheme-applications/pmjay/prepare")
async def prepare_pmjay_application(patient_id: str, user: dict = Depends(require_patient_access)):
    """
    The "agent" step: pulls the patient's own stored data (demographics +
    socio-economic fields already on file — no re-typing), runs the real
    eligibility engine, and if eligible, auto-fills an application-ready
    JSON snapshot. This does NOT submit to the government — there's no
    official PM-JAY API access available — so the result is a
    ready-to-review package, not a live submission. See the 'status' field
    for exactly what stage this is at.
    """
    pool = get_pool()
    patient = await pool.fetchrow("SELECT * FROM patients WHERE id = $1", patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")
    if patient["category"] is None:
        raise HTTPException(
            400,
            "Socio-economic details (category, occupation, etc.) are not on file for this patient yet — "
            "add them first via PATCH /api/patients/{id}/socioeconomic before preparing an application.",
        )

    age = _calculate_age(patient["birth_date"])
    profile = SocioEconomicProfile(
        age=age,
        category=patient["category"],
        occupation=patient["occupation"],
        has_kutcha_house=patient["has_kutcha_house"],
        is_income_tax_payer=patient["is_income_tax_payer"],
        is_govt_employee=patient["is_govt_employee"],
    )
    result = check_pmjay_eligibility(profile)

    if not result.eligible:
        return {
            "eligible": False,
            "reason": result.reason,
            "disclaimer": result.disclaimer,
            "message": "Not eligible under the checked criteria — no application prepared.",
        }

    # Pull any diagnosed conditions to attach as supporting context —
    # real PM-JAY applications don't require this, but it's useful
    # context for the patient/hospital reviewing the prepared package.
    diagnoses = await pool.fetch(
        "SELECT DISTINCT label, icd10_code FROM extracted_records WHERE patient_id = $1 AND record_type = 'diagnosis'",
        patient_id,
    )

    application_snapshot = {
        "applicant_name": patient["name"],
        "gender": patient["gender"],
        "birth_date": patient["birth_date"].isoformat(),
        "age": age,
        "district": patient["district"],
        "village": patient["village"],
        "category": patient["category"],
        "occupation": patient["occupation"],
        "phone": patient["phone"],
        "matched_rule": result.matched_rule,
        "known_conditions": [dict(d) for d in diagnoses],
    }

    row = await pool.fetchrow(
        """INSERT INTO scheme_applications (patient_id, scheme_id, status, application_snapshot, eligibility_reason)
           VALUES ($1, 'pmjay', 'prepared', $2, $3)
           RETURNING id, status, created_at""",
        patient_id, json.dumps(application_snapshot), result.reason,
    )

    return {
        "eligible": True,
        "application_id": str(row["id"]),
        "status": row["status"],
        "application_snapshot": application_snapshot,
        "eligibility_reason": result.reason,
        "disclaimer": result.disclaimer,
        "next_step": "Review the application below, then confirm it via POST .../confirm to mark it ready — "
                     "final submission to pmjay.gov.in still needs to be done manually, or by your hospital's "
                     "PM-JAY desk, since no official government API access is available to this platform.",
    }


@router.post("/{patient_id}/scheme-applications/{application_id}/confirm")
async def confirm_application(patient_id: str, application_id: str, user: dict = Depends(require_patient_access)):
    pool = get_pool()
    app_row = await pool.fetchrow(
        "SELECT id FROM scheme_applications WHERE id = $1 AND patient_id = $2", application_id, patient_id
    )
    if not app_row:
        raise HTTPException(404, "Application not found")

    await pool.execute(
        "UPDATE scheme_applications SET status = 'confirmed_ready_for_submission', updated_at = now() WHERE id = $1",
        application_id,
    )
    return {"success": True, "status": "confirmed_ready_for_submission"}


@router.post("/{patient_id}/scheme-applications/{application_id}/mark-submitted")
async def mark_submitted(patient_id: str, application_id: str, user: dict = Depends(require_patient_access)):
    """Lets the patient/hospital record that THEY manually submitted this
    to the real government portal — an honest status, not a claim that we
    submitted it on their behalf."""
    pool = get_pool()
    app_row = await pool.fetchrow(
        "SELECT id FROM scheme_applications WHERE id = $1 AND patient_id = $2", application_id, patient_id
    )
    if not app_row:
        raise HTTPException(404, "Application not found")

    await pool.execute(
        "UPDATE scheme_applications SET status = 'marked_submitted_by_user', updated_at = now() WHERE id = $1",
        application_id,
    )
    return {"success": True, "status": "marked_submitted_by_user"}


@router.get("/{patient_id}/scheme-applications")
async def list_applications(patient_id: str, user: dict = Depends(require_patient_access)):
    pool = get_pool()
    rows = await pool.fetch(
        "SELECT * FROM scheme_applications WHERE patient_id = $1 ORDER BY created_at DESC", patient_id
    )
    return [
        dict(r) | {
            "id": str(r["id"]),
            "patient_id": str(r["patient_id"]),
            "application_snapshot": json.loads(r["application_snapshot"]) if isinstance(r["application_snapshot"], str) else r["application_snapshot"],
        }
        for r in rows
    ]


def _calculate_age(birth_date) -> int:
    from datetime import date
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
