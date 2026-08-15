from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.db import get_pool
from app.dependencies import require_patient_access
from app.services.extraction import extract_records
from app.services.ocr import run_ocr

router = APIRouter(prefix="/api/patients", tags=["documents"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/jpg", "application/pdf"}


@router.post("/{patient_id}/documents")
async def upload_document(
    patient_id: str,
    file: UploadFile = File(...),
    document_type: str = Form("other"),
    source: str = Form("user_upload"),
    user: dict = Depends(require_patient_access),
):
    """
    The core pipeline: upload -> OCR -> entity extraction -> structured
    rows in extracted_records. This is what turns a photographed
    prescription into searchable, chartable, aggregatable data.
    """
    pool = get_pool()

    if source == "hospital_upload" and not (user["role"] == "admin" and user["is_approved"]):
        raise HTTPException(403, "Only an approved hospital/admin account can upload as 'hospital_upload'")

    patient = await pool.fetchrow("SELECT id FROM patients WHERE id = $1", patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}. Use JPEG, PNG, or PDF.")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(400, "Uploaded file is empty")

    try:
        ocr_result = run_ocr(file_bytes, file.content_type)
    except Exception as e:
        raise HTTPException(500, f"OCR failed: {e}")

    document_row = await pool.fetchrow(
        """INSERT INTO documents (patient_id, filename, document_type, source, raw_text, ocr_confidence)
           VALUES ($1,$2,$3,$4,$5,$6) RETURNING id""",
        patient_id, file.filename, document_type, source, ocr_result.text, ocr_result.confidence,
    )
    document_id = document_row["id"]

    extracted = await extract_records(ocr_result.text)

    inserted_records = []
    for rec in extracted:
        row = await pool.fetchrow(
            """INSERT INTO extracted_records (
                document_id, patient_id, record_type, label, icd10_code, value_text,
                value_numeric, unit, doctor_name, hospital_name, recorded_date,
                extraction_method, extraction_confidence
            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
            RETURNING id""",
            document_id, patient_id, rec.record_type, rec.label, rec.icd10_code, rec.value_text,
            rec.value_numeric, rec.unit, rec.doctor_name, rec.hospital_name, rec.recorded_date,
            rec.extraction_method, rec.extraction_confidence,
        )
        inserted_records.append({"id": str(row["id"]), "record_type": rec.record_type, "label": rec.label})

    return {
        "document_id": str(document_id),
        "ocr_confidence": ocr_result.confidence,
        "raw_text_preview": ocr_result.text[:300],
        "extracted_records": inserted_records,
        "extraction_count": len(inserted_records),
    }
