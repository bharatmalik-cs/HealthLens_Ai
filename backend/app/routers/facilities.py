from fastapi import APIRouter, HTTPException, Query

from app.db import get_pool
from app.services.distance import haversine_distance_km

router = APIRouter(prefix="/api/facilities", tags=["facilities"])


@router.get("/nearest")
async def nearest_facilities(
    lat: float = Query(...), lng: float = Query(...), limit: int = Query(3, ge=1, le=20)
):
    pool = get_pool()
    rows = await pool.fetch("SELECT * FROM facilities")
    if not rows:
        raise HTTPException(404, "No facilities seeded yet")

    ranked = sorted(
        (
            dict(r) | {"distance_km": round(haversine_distance_km(lat, lng, float(r["latitude"]), float(r["longitude"])), 2)}
            for r in rows
        ),
        key=lambda f: f["distance_km"],
    )
    return ranked[:limit]
