from fastapi import Depends, HTTPException, Header

from app.db import get_pool
from app.services.auth import decode_access_token


async def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    """
    Reads the Bearer token, validates it, and loads the current user row
    from the database (not just the JWT claims) — this way a deleted or
    since-changed account is caught immediately rather than trusting a
    stale token until it expires.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing or invalid Authorization header")

    token = authorization.removeprefix("Bearer ").strip()
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(401, "Invalid or expired token")

    pool = get_pool()
    user = await pool.fetchrow("SELECT * FROM users WHERE id = $1", payload["sub"])
    if not user:
        raise HTTPException(401, "User no longer exists")

    return dict(user) | {"id": str(user["id"]), "patient_id": str(user["patient_id"]) if user["patient_id"] else None}


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "Admin access required")
    return user


async def require_approved_admin(user: dict = Depends(require_admin)) -> dict:
    if not user["is_approved"]:
        raise HTTPException(403, "Your admin account is pending approval by an existing approved admin")
    return user


async def require_patient_access(patient_id: str, user: dict = Depends(get_current_user)) -> dict:
    """
    Allows access if the caller is the patient themselves, or an approved
    admin (hospital staff can view/manage patients they treat). Anyone
    else — including a different patient — is rejected.
    """
    if user["role"] == "admin" and user["is_approved"]:
        return user
    if user["role"] == "patient" and user["patient_id"] == patient_id:
        return user
    raise HTTPException(403, "You do not have access to this patient's records")
