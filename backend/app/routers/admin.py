from fastapi import APIRouter, Depends, HTTPException

from app.db import get_pool
from app.dependencies import require_approved_admin

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/pending-approvals")
async def list_pending_admins(current: dict = Depends(require_approved_admin)):
    """Only an already-approved admin can see who's waiting for approval —
    prevents an unapproved account from even knowing who else is pending."""
    pool = get_pool()
    rows = await pool.fetch(
        "SELECT id, email, hospital_name, created_at FROM users WHERE role = 'admin' AND is_approved = FALSE ORDER BY created_at ASC"
    )
    return [dict(r) | {"id": str(r["id"])} for r in rows]


@router.post("/approve/{user_id}")
async def approve_admin(user_id: str, current: dict = Depends(require_approved_admin)):
    pool = get_pool()
    target = await pool.fetchrow("SELECT id, role FROM users WHERE id = $1", user_id)
    if not target:
        raise HTTPException(404, "User not found")
    if target["role"] != "admin":
        raise HTTPException(400, "Only admin accounts need approval")

    await pool.execute("UPDATE users SET is_approved = TRUE WHERE id = $1", user_id)
    return {"success": True, "message": "Admin approved"}


@router.get("/list-approved")
async def list_approved_admins(current: dict = Depends(require_approved_admin)):
    pool = get_pool()
    rows = await pool.fetch(
        "SELECT id, email, hospital_name, created_at FROM users WHERE role = 'admin' AND is_approved = TRUE ORDER BY created_at ASC"
    )
    return [dict(r) | {"id": str(r["id"])} for r in rows]
