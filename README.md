# HealthLens AI — Health Intelligence Platform

Turns scattered medical records (PDFs, photos, handwritten prescriptions) into a structured, searchable health timeline — with a population-level disease intelligence dashboard as the flagship feature.

Built for the "Inclusive Innovation for Bharat" hackathon track. Team: Bhavya, Bharat Malik, Parakh Tripathi, Parth Bindal (KIET Group of Institutions).

---

## Two ways to run this — pick one

### Option A: Docker Compose (one command, if Docker is set up)

```bash
docker compose up --build
```

This starts Postgres, the backend, and the frontend together, wired to talk to each other automatically. First run also needs the schema + seed data (Docker doesn't run this automatically — see "First-time database setup" below, run those two commands once against the containerized Postgres).

**Note:** this Docker setup wasn't tested in the sandboxed environment this was built in (no Docker daemon available there) — the configuration follows standard, correct patterns, but test it once on your machine before relying on it for the hackathon and fix any environment-specific hiccups (e.g. port conflicts) if they come up.

### Option B: Run backend and frontend manually (tested, known-working)

This is the path that was actually tested end-to-end while building this.

**1. Start Postgres** (however you normally do — Homebrew, Postgres.app, etc.)

**2. Backend:**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# edit .env — set DATABASE_URL to your local Postgres connection string, and set
# JWT_SECRET to any long random string (signs login tokens)
```

**Install Tesseract** (system dependency, not a pip package):
```bash
# Mac
brew install tesseract
# Ubuntu/Debian
sudo apt-get install tesseract-ocr
```

**First-time database setup:**
```bash
createdb health_platform
python3 -c "
import asyncio, asyncpg
async def apply():
    conn = await asyncpg.connect('YOUR_DATABASE_URL_HERE')
    with open('app/schema.sql') as f:
        await conn.execute(f.read())
    print('Schema applied.')
    await conn.close()
asyncio.run(apply())
"
python3 -m app.seed
```

**Run the backend:**
```bash
uvicorn app.main:app --reload --port 8000
```

Verify: `curl localhost:8000/health`

**3. Frontend** (separate terminal):
```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_URL defaults to localhost:8000, fine as-is
npm run dev
```

Open `http://localhost:5173`.

---

## Architecture

```
backend/                      FastAPI + PostgreSQL + Tesseract OCR
  app/
    main.py                   App entry point, wires all routers
    config.py                 Settings from environment variables
    db.py                     Async Postgres connection pool
    schema.sql                Full database schema
    seed.py                   Demo data generator (see "About the demo data" below)
    models.py                 Pydantic request/response schemas
    services/
      ocr.py                  Real Tesseract OCR (images + PDFs)
      extraction.py           Rule-based medical entity extraction (+ optional LLM path)
      diagnosis_coding.py     ICD-10 code lookup
      scheme_eligibility.py   PM-JAY (Ayushman Bharat) eligibility engine
      distance.py             Haversine distance for nearest-facility
      qr.py                   QR code generation for emergency cards
      population_stats.py     Aggregation queries — powers the dashboard
    routers/                  One file per feature area (see API reference below)

frontend/                     React + TypeScript + Tailwind + Recharts
  src/
    api.ts                    Single client covering every backend endpoint
    theme.ts                  Shared design tokens
    components/ui.tsx         Shared UI primitives (Card, Button, Field, etc.)
    pages/
      PatientsListPage.tsx
      PatientDetailPage.tsx   Upload / Timeline / Search / Trends / Summary / Emergency QR tabs
      PopulationDashboardPage.tsx   The hero feature
      EligibilityPage.tsx
      FacilityPage.tsx
      EmergencyCardPage.tsx   Public, no-login route (/#/emergency/:token)
```

**How a document becomes dashboard data, end to end:**
```
Upload (image/PDF)
  → Tesseract OCR (real, tested — ~95% confidence on typed text)
  → Rule-based entity extraction (diagnosis, medication, allergy, lab value, etc.)
  → ICD-10 coding for diagnoses (so "high bp" and "hypertension" become the same trackable condition)
  → Stored in extracted_records, linked to patient + document
  → Powers: patient timeline, AI search, trend charts, doctor summary, emergency card
  → Aggregated (anonymized) across patients in a district
  → Powers: population health dashboard, disease trend alerts
```

---

## API reference

| Area | Endpoint |
|---|---|
| Auth | `POST /api/auth/signup/patient`, `POST /api/auth/signup/admin`, `POST /api/auth/login`, `GET /api/auth/me` |
| Admin | `GET /api/admin/pending-approvals`, `POST /api/admin/approve/{user_id}`, `GET /api/admin/list-approved` |
| Patients | `POST /api/patients` (admin only), `GET /api/patients` (admin only), `GET /api/patients/{id}` |
| Socio-economic | `PATCH /api/patients/{id}/socioeconomic` |
| Documents | `POST /api/patients/{id}/documents` (multipart file upload — runs OCR + extraction) |
| Search | `GET /api/patients/{id}/search?q=...` (natural-language-ish query over structured records) |
| Trends | `GET /api/patients/{id}/trends` (numeric lab values over time, abnormal-flagged) |
| Doctor summary | `GET /api/patients/{id}/summary` |
| Scheme applications | `POST /api/patients/{id}/scheme-applications/pmjay/prepare`, `POST .../confirm`, `POST .../mark-submitted`, `GET /api/patients/{id}/scheme-applications` |
| Emergency QR | `GET /api/patients/{id}/emergency-qr` |
| Emergency card | `GET /api/emergency/{public_token}` (public, no auth — includes `national_ambulance_number: "108"`) |
| Eligibility (quick check, no login) | `POST /api/eligibility/pmjay` |
| Facilities | `GET /api/facilities/nearest?lat=..&lng=..&limit=..` (includes `phone` where publicly listed) |
| Population dashboard | `GET /api/population/districts`, `GET /api/population/{district}/summary`, `GET /api/population/{district}/trend?label=..`, `GET /api/population/{district}/alerts` |

Almost every route above requires `Authorization: Bearer <token>` (obtained from login/signup) except `/api/eligibility/pmjay`, `/api/facilities/nearest`, `/api/emergency/{token}`, and `/api/population/*` — those stay open since they're either genuinely public-use (emergency card, quick eligibility check) or already anonymized (population stats).

Full interactive docs once the backend is running: `http://localhost:8000/docs` (FastAPI auto-generates this).

---

## Roles & access control

- **Patient accounts** — self-signup, see and manage only their own record. Created via `/api/auth/signup/patient`, which creates both the login and the underlying patient record in one step.
- **Admin accounts** (hospital/health-worker staff) — signup via `/api/auth/signup/admin`. New admins start **unapproved** and cannot upload documents as `hospital_upload` until an existing approved admin approves them (`/api/admin/approve/{user_id}`). The very first admin account ever created is auto-approved (bootstrap case — otherwise no one could approve the first one). Approved admins can also view/manage any patient's record, and are the only role that can list all patients or create a patient record directly (e.g. for someone without their own device/account).

---

## Honesty notes — read before demoing

**About the PM-JAY application agent:** `/scheme-applications/pmjay/prepare` genuinely auto-fills a real application package from the patient's own stored data using the same real eligibility rules described above — but it stops at `confirmed_ready_for_submission`, honestly, because there's no official PM-JAY government API to actually submit to. `mark-submitted` lets the patient/hospital record that *they* manually completed the real submission on pmjay.gov.in — it's a bookkeeping status, not a claim that this platform submitted anything on the government's behalf.

**About authentication:** patient and admin accounts are real (bcrypt-hashed passwords, JWT sessions, route-level access control tested end-to-end — a patient genuinely cannot see another patient's data, an unapproved admin genuinely cannot upload as hospital staff). What this is **not** yet: production-hardened. Before any real person's health data touches this, budget time for HTTPS everywhere, a real secrets-management story for `JWT_SECRET` (currently a plain `.env` value), rate limiting on login/signup, and — since this is health data — actual compliance work under India's DPDP Act 2023, not just an auth system. Auth is the technical foundation; compliance is a separate, larger commitment your team should consciously take on before real patients use it.

**Password hashing uses `bcrypt` directly, not `passlib`** — an earlier version of this backend used `passlib[bcrypt]`, which breaks with newer `bcrypt` releases (a known compatibility bug: passlib's internal self-test crashes with `bcrypt>=4.1`). If a fresh `pip install` ever resurfaces this error (`password cannot be longer than 72 bytes`), it means something pulled `passlib` back in — don't add it back, `bcrypt` alone is all `services/auth.py` needs.

**About emergency ambulance/facility calling:** **108 is India's real, free, nationwide ambulance number** — the "call ambulance" button on the emergency card is a real `tel:` link, not a placeholder. Facility calling only shows a number where Google Places has one publicly listed for that hospital (currently true for 1 of the 8 seeded facilities) — every other facility honestly shows "no listed number" rather than a fabricated one, since a wrong emergency phone number is actively harmful, not just a cosmetic gap. Real ambulance *dispatch* (booking a specific vehicle with live tracking) would need a partnership with a provider like 108's own state operator or a private service — out of scope without that relationship.

**About the demo data:** `app/seed.py` generates 180 synthetic patients across 3 real UP districts (Meerut, Ghaziabad, Fatehpur) with **deterministic** month-by-month diagnosis quotas — not random — so the population dashboard reliably shows a real rising-trend story (Meerut hypertension: 9→15 cases over 6 months) and a flu spike alert every time you seed it, instead of leaving that to chance. This is clearly synthetic data for demo purposes, not real patient records — say so if a judge asks. The 8 seeded facilities (hospital names, addresses, coordinates) are real, sourced from Google Places.

**About OCR + extraction accuracy:** Tesseract OCR was tested against a clean typed prescription and got ~95% confidence with fully correct entity extraction. Real handwritten prescriptions will be much messier — expect lower confidence and missed entities on genuinely messy handwriting. The `ocr_confidence` score is surfaced in the API specifically so the UI can flag low-confidence uploads for manual review rather than silently trusting bad OCR.

**About the LLM extraction path:** `services/extraction.py` has an optional higher-recall extraction path via Claude, used only if `ANTHROPIC_API_KEY` is set in `backend/.env`. Without a key, the platform runs entirely on the rule-based extractor — this was a deliberate choice so the whole demo works even with no wifi or API quota at the venue. If you have a key, set it before the hackathon and test it once — the code path exists but wasn't exercised in this build (no key was available while building).

**About PM-JAY eligibility:** the eligibility engine implements real, published PM-JAY criteria (SECC 2011 deprivation rules, 11 urban occupational categories, the 70+ universal rule, hard exclusions) — but it's a good-faith pre-check based on self-reported fields, not a live connection to the government's SECC database. Every response includes a `disclaimer` field saying this — always show it in the UI, never hide it.

**About the emergency QR card:** genuinely no-login — the public token in the URL is the only "auth," which is the same trade-off real emergency-card products make (optimizing for speed of access in a crisis over strict security). Worth having an honest one-liner ready if a judge asks about this trade-off.

---

## What's tested vs. not

**Tested end-to-end in this build**, against a real Postgres instance and real Tesseract OCR:
- Patient creation, timeline, doctor summary
- Document upload → real OCR → real entity extraction → structured records (verified with an actual generated prescription image)
- Natural-language search over structured records
- Trend charts with abnormal-value flagging
- Emergency QR generation + the public no-login emergency card page, including real 108 click-to-call and geolocated nearest-facility calling
- PM-JAY eligibility engine
- PM-JAY application prepare → confirm → mark-submitted flow, including the "no socio-economic data yet" guard rail
- Nearest-facility lookup (real Haversine distance against real hospital coordinates, real phone number where publicly listed)
- Population dashboard: district summary, monthly trend, spike/alert detection — all verified to produce the intended demo story
- Patient signup/login, admin signup/login, admin approval workflow (bootstrap first-admin, second admin requiring approval, access denied until approved) — all tested via both direct API calls and the actual browser UI
- Route-level access control: patient cannot list all patients or access another patient's record; unapproved admin cannot upload as hospital staff or approve other admins
- **Full hospital-side workflow**: approved admin creates a new patient record, uploads a document tagged `hospital_upload` on that patient's behalf, OCR + extraction runs identically to the patient-upload path (95%+ confidence, correct entity extraction) — this is the actual "hospital pushes patient data" flow from the original team discussion, tested end-to-end through the real browser UI

**Not tested / needs your own verification before the hackathon:**
- Docker Compose setup (no Docker available in the build sandbox)
- OCR on real handwritten prescriptions (only tested against clean typed text)
- The optional LLM extraction path (no API key available while building)
- Deployment to a public URL (see "Going live" below)

---

## Going live for the hackathon

This was built and tested in a sandboxed environment without access to hosting platforms, so no public URL exists yet. To deploy:

- **Backend + Postgres** → Railway or Render (both give you Postgres + Python hosting together, free tier is enough for a demo)
- **Frontend** → Vercel or Netlify (two-click Vite deploy, set `VITE_API_URL` to your deployed backend's URL)

Run the schema-setup and seed script once against the deployed database (via the platform's shell/console) after deploying the backend.
