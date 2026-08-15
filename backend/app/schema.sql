-- Health Intelligence Platform — schema
-- Order matters: patients -> documents -> extracted_records (foreign keys)

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS patients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    public_token TEXT UNIQUE NOT NULL,          -- used for the no-login emergency QR URL
    name TEXT NOT NULL,
    gender TEXT NOT NULL CHECK (gender IN ('male', 'female', 'other')),
    birth_date DATE NOT NULL,
    blood_group TEXT,                            -- e.g. "O+", "B-", filled once known
    phone TEXT,
    district TEXT,                                -- used to group population-health stats
    village TEXT,
    emergency_contact_name TEXT,
    emergency_contact_phone TEXT,

    -- socio-economic fields, used only for the PM-JAY eligibility pre-check
    category TEXT CHECK (category IN ('SC', 'ST', 'OBC', 'general')),
    occupation TEXT,
    has_kutcha_house BOOLEAN DEFAULT FALSE,
    is_income_tax_payer BOOLEAN DEFAULT FALSE,
    is_govt_employee BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    document_type TEXT NOT NULL CHECK (document_type IN ('prescription', 'lab_report', 'discharge_summary', 'vaccination_record', 'other')),
    source TEXT NOT NULL DEFAULT 'user_upload' CHECK (source IN ('user_upload', 'hospital_upload')),
    raw_text TEXT,                                 -- full OCR output, kept for search/audit
    ocr_confidence NUMERIC,                        -- average Tesseract confidence, 0-100
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One row per extracted medical fact. This is the structured layer that
-- makes search, trends, and the population dashboard possible — the raw
-- OCR text alone can't answer "show my abnormal reports" or "hypertension
-- cases this quarter", but this table can.
CREATE TABLE IF NOT EXISTS extracted_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,

    record_type TEXT NOT NULL CHECK (record_type IN (
        'diagnosis', 'medication', 'allergy', 'lab_value',
        'vaccination', 'surgery', 'blood_group'
    )),

    label TEXT NOT NULL,                           -- e.g. "Hypertension", "Metformin", "Blood sugar"
    icd10_code TEXT,                                -- populated for diagnosis records where matched
    value_text TEXT,                                -- e.g. "160/100" for BP, drug dosage text
    value_numeric NUMERIC,                          -- e.g. 145 for blood sugar — enables trend charts + flags
    unit TEXT,

    doctor_name TEXT,
    hospital_name TEXT,
    recorded_date DATE NOT NULL,                    -- date on the report/prescription, not upload date

    extraction_method TEXT NOT NULL DEFAULT 'rule_based' CHECK (extraction_method IN ('rule_based', 'llm')),
    extraction_confidence NUMERIC,                  -- 0-1, lets the UI flag low-confidence extractions for review

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS facilities (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    latitude NUMERIC NOT NULL,
    longitude NUMERIC NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('government-hospital', 'phc', 'chc', 'private-hospital')),
    district TEXT NOT NULL,
    phone TEXT                                     -- real number where publicly listed; NULL otherwise (never fabricated)
);

-- Accounts. Two roles:
--   patient -> a normal user, linked to exactly one patients row (their own record)
--   admin   -> hospital/health-worker staff who can upload documents on a patient's
--              behalf (source='hospital_upload'). New admin signups start unapproved
--              and can't upload until an existing approved admin approves them —
--              this is the "who gets to claim hospital-uploader privilege" control.
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('patient', 'admin')),
    patient_id UUID REFERENCES patients(id) ON DELETE CASCADE,  -- set only for role='patient'
    hospital_name TEXT,                             -- set only for role='admin', for display/audit
    is_approved BOOLEAN NOT NULL DEFAULT FALSE,      -- patients: irrelevant (always usable). admins: gate on hospital uploads
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_users_patient_id ON users(patient_id);

-- One row per prepared scheme application. We generate the filled
-- application from the patient's stored data and let them review/confirm
-- it — we do NOT submit to the real government portal (no official API
-- access), so status stops at 'ready_for_manual_submission' honestly
-- rather than pretending a real submission happened.
CREATE TABLE IF NOT EXISTS scheme_applications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    scheme_id TEXT NOT NULL DEFAULT 'pmjay',
    status TEXT NOT NULL DEFAULT 'prepared' CHECK (status IN (
        'prepared', 'confirmed_ready_for_submission', 'marked_submitted_by_user'
    )),
    application_snapshot JSONB NOT NULL,             -- the filled form data at prepare time
    eligibility_reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scheme_applications_patient_id ON scheme_applications(patient_id);

CREATE INDEX IF NOT EXISTS idx_documents_patient_id ON documents(patient_id);
CREATE INDEX IF NOT EXISTS idx_records_patient_id ON extracted_records(patient_id);
CREATE INDEX IF NOT EXISTS idx_records_document_id ON extracted_records(document_id);
CREATE INDEX IF NOT EXISTS idx_records_type ON extracted_records(record_type);
CREATE INDEX IF NOT EXISTS idx_records_recorded_date ON extracted_records(recorded_date);
CREATE INDEX IF NOT EXISTS idx_records_label ON extracted_records(label);
CREATE INDEX IF NOT EXISTS idx_patients_district ON patients(district);
