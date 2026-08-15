from fastapi import APIRouter

from app.db import get_pool
from app.services import population_stats

router = APIRouter(prefix="/api/population", tags=["population"])


@router.get("/districts")
async def get_districts():
    pool = get_pool()
    return {"districts": await population_stats.list_districts(pool)}


@router.get("/{district}/summary")
async def get_district_summary(district: str):
    pool = get_pool()
    summary = await population_stats.district_summary(pool, district)
    record_count = await pool.fetchval(
        """SELECT COUNT(*) FROM extracted_records r JOIN patients p ON p.id = r.patient_id
           WHERE p.district = $1""",
        district,
    )
    facility_count = await pool.fetchval(
        "SELECT COUNT(*) FROM facilities WHERE district = $1", district
    )
    return {
        "district": district,
        "diagnoses": summary,
        "total_records_contributing": record_count,
        "facilities_in_district": facility_count,
    }


@router.get("/{district}/trend")
async def get_district_trend(district: str, label: str, months: int = 6):
    pool = get_pool()
    trend = await population_stats.monthly_trend(pool, district, label, months)
    return {"district": district, "label": label, "trend": trend}


@router.get("/{district}/alerts")
async def get_district_alerts(district: str):
    pool = get_pool()
    spikes = await population_stats.detect_spikes(pool, district)
    return {"district": district, "alerts": spikes}
