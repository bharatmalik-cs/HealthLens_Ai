import re
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query

from app.db import get_pool
from app.dependencies import require_patient_access

router = APIRouter(prefix="/api/patients", tags=["search"])

RECORD_TYPE_KEYWORDS = {
    "diagnosis": ["diagnos", "disease", "condition"],
    "medication": ["medicine", "medication", "drug", "prescri"],
    "allergy": ["allerg"],
    "lab_value": ["lab", "test", "blood test", "report"],
    "vaccination": ["vaccin"],
    "surgery": ["surgery", "operation"],
}

TIME_WINDOW_PATTERN = re.compile(r"last (\d+) (day|week|month|year)s?")


def _parse_time_window(query: str) -> date | None:
    match = TIME_WINDOW_PATTERN.search(query.lower())
    if not match:
        return None
    n, unit = int(match.group(1)), match.group(2)
    days = {"day": 1, "week": 7, "month": 30, "year": 365}[unit] * n
    return date.today() - timedelta(days=days)


@router.get("/{patient_id}/search")
async def search_records(patient_id: str, q: str = Query(..., min_length=2), user: dict = Depends(require_patient_access)):
    """
    Searches the *structured* extracted_records table, not just raw OCR
    text — this is the difference between "search my documents" and
    genuinely answering "when was my last blood test" or "show abnormal
    reports from the last 3 years", which need dates and values, not just
    keyword matches inside a PDF.
    """
    pool = get_pool()
    lower_q = q.lower()

    conditions = ["patient_id = $1"]
    params: list = [patient_id]
    param_idx = 2

    matched_type = None
    for record_type, keywords in RECORD_TYPE_KEYWORDS.items():
        if any(kw in lower_q for kw in keywords):
            matched_type = record_type
            break
    if matched_type:
        conditions.append(f"record_type = ${param_idx}")
        params.append(matched_type)
        param_idx += 1

    since_date = _parse_time_window(lower_q)
    if since_date:
        conditions.append(f"recorded_date >= ${param_idx}")
        params.append(since_date)
        param_idx += 1

    if "abnormal" in lower_q:
        conditions.append(
            "((label = 'Blood sugar' AND value_numeric > 140) "
            "OR (label = 'Cholesterol' AND value_numeric > 200) "
            "OR (label = 'Weight' AND value_numeric > 100) "
            "OR (label = 'Hemoglobin' AND value_numeric < 12))"
        )

    remaining_terms = [
        w for w in re.findall(r"[a-zA-Z]{3,}", lower_q)
        if w not in {"show", "the", "last", "from", "when", "was", "my", "which", "for", "all", "reports", "years", "months"}
    ]
    if remaining_terms and not matched_type:
        term_conditions = " OR ".join(f"label ILIKE ${param_idx + i}" for i in range(len(remaining_terms)))
        conditions.append(f"({term_conditions})")
        params.extend(f"%{t}%" for t in remaining_terms)
        param_idx += len(remaining_terms)

    sql = f"""
        SELECT * FROM extracted_records
        WHERE {' AND '.join(conditions)}
        ORDER BY recorded_date DESC
        LIMIT 50
    """
    rows = await pool.fetch(sql, *params)
    return {
        "query": q,
        "interpreted_filters": {
            "record_type": matched_type,
            "since_date": since_date.isoformat() if since_date else None,
            "abnormal_only": "abnormal" in lower_q,
        },
        "results": [dict(r) | {"id": str(r["id"]), "document_id": str(r["document_id"]), "patient_id": str(r["patient_id"])} for r in rows],
    }
