from fastapi import APIRouter, Depends

from app.db import get_pool
from app.dependencies import require_patient_access

router = APIRouter(prefix="/api/patients", tags=["trends"])

# label -> (low, high) normal range, used only for flagging out-of-range points
NORMAL_RANGES = {
    "Blood sugar": (70, 140),
    "Cholesterol": (0, 200),
    "Hemoglobin": (12, 17),
    "Weight": (0, 100),
}


@router.get("/{patient_id}/trends")
async def all_trends(patient_id: str, user: dict = Depends(require_patient_access)):
    """Time series for every numeric lab value this patient has, each
    point flagged in/out of normal range — this is what the frontend
    renders as the trend charts (BP, sugar, cholesterol, weight, etc)."""
    pool = get_pool()
    rows = await pool.fetch(
        """SELECT label, value_numeric, value_text, unit, recorded_date
           FROM extracted_records
           WHERE patient_id = $1 AND record_type = 'lab_value'
           ORDER BY label, recorded_date ASC""",
        patient_id,
    )

    by_label: dict[str, list[dict]] = {}
    for r in rows:
        label = r["label"]
        point = {
            "recorded_date": r["recorded_date"].isoformat(),
            "value_numeric": float(r["value_numeric"]) if r["value_numeric"] is not None else None,
            "value_text": r["value_text"],
            "unit": r["unit"],
        }
        if r["value_numeric"] is not None and label in NORMAL_RANGES:
            low, high = NORMAL_RANGES[label]
            point["abnormal"] = not (low <= float(r["value_numeric"]) <= high)
        else:
            point["abnormal"] = None
        by_label.setdefault(label, []).append(point)

    return {"trends": by_label}
