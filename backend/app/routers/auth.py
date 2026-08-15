import secrets

from fastapi import APIRouter, Depends, HTTPException

from app.auth_models import AdminSignup, LoginRequest, PatientSignup, TokenResponse
from app.db import get_pool
from app.dependencies import get_current_user
from app.services.auth import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup/patient", response_model=TokenResponse, status_code=201)
async def signup_patient(payload: PatientSignup):
    """
    Creates both a patients row (the medical record) and a users row (the
    login) in one step, linked together — this is the self-service path
    for an individual signing up for their own account. No approval
    needed: a patient managing their own data doesn't need anyone's
    permission, unlike an admin who can act on OTHER people's data.
    """
    pool = get_pool()

    existing = await pool.fetchrow("SELECT id FROM users WHERE email = $1", payload.email)
    if existing:
        raise HTTPException(409, "An account with this email already exists")

    async with pool.acquire() as conn:
        async with conn.transaction():
            public_token = secrets.token_urlsafe(12)
            patient = await conn.fetchrow(
                """INSERT INTO patients (public_token, name, gender, birth_date, district)
                   VALUES ($1,$2,$3,$4,$5) RETURNING id""",
                public_token, payload.name, payload.gender, payload.birth_date, payload.district,
            )
            user = await conn.fetchrow(
                """INSERT INTO users (email, password_hash, role, patient_id, is_approved)
                   VALUES ($1,$2,'patient',$3,TRUE) RETURNING id""",
                payload.email, hash_password(payload.password), patient["id"],
            )

    token = create_access_token(str(user["id"]), "patient")
    return TokenResponse(access_token=token, role="patient", patient_id=str(patient["id"]), is_approved=True)


@router.post("/signup/admin", response_model=TokenResponse, status_code=201)
async def signup_admin(payload: AdminSignup):
    """
    Hospital/health-worker signup. Starts UNAPPROVED — cannot upload
    documents on a patient's behalf until an existing approved admin
    approves them (see routers/admin.py). The very first admin ever
    created is auto-approved (bootstrap case — otherwise no one could
    ever approve the first one).
    """
    pool = get_pool()

    existing = await pool.fetchrow("SELECT id FROM users WHERE email = $1", payload.email)
    if existing:
        raise HTTPException(409, "An account with this email already exists")

    admin_count = await pool.fetchval("SELECT COUNT(*) FROM users WHERE role = 'admin'")
    is_first_admin = admin_count == 0

    user = await pool.fetchrow(
        """INSERT INTO users (email, password_hash, role, hospital_name, is_approved)
           VALUES ($1,$2,'admin',$3,$4) RETURNING id, is_approved""",
        payload.email, hash_password(payload.password), payload.hospital_name, is_first_admin,
    )

    token = create_access_token(str(user["id"]), "admin")
    return TokenResponse(access_token=token, role="admin", is_approved=user["is_approved"])


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest):
    pool = get_pool()
    user = await pool.fetchrow("SELECT * FROM users WHERE email = $1", payload.email)
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(401, "Incorrect email or password")

    token = create_access_token(str(user["id"]), user["role"])
    return TokenResponse(
        access_token=token,
        role=user["role"],
        patient_id=str(user["patient_id"]) if user["patient_id"] else None,
        is_approved=user["is_approved"],
    )


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {
        "id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "patient_id": user["patient_id"],
        "hospital_name": user["hospital_name"],
        "is_approved": user["is_approved"],
    }
