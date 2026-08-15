"""
Seed script.

Facilities are real (same government hospitals/PHCs used in the earlier
reference build, sourced from Google Places). Patients, documents, and
extracted_records are SYNTHETIC — clearly demo data, not real health
records. Say so if asked, and swap for real uploaded documents once the
platform is actually used with real patients.

Diagnosis case counts per month are DETERMINISTIC quotas, not randomly
sampled — a first version of this script used per-patient random chance,
which produced an unreliable trend (sometimes rising, sometimes not,
depending on the random draw). For a hackathon demo you want the story to
be right every single time, not "usually" — so each district gets an
explicit target count per diagnosis per month, and patients are drawn to
fill that exact quota.

Run with: python -m app.seed
"""

import asyncio
import random
import secrets
from datetime import date, timedelta
from uuid import uuid4

import asyncpg

from app.config import settings

random.seed(42)

FACILITIES = [
    ("f1", "Government Hospital, Rajpura", "2Q69+VM4, Rajpura, Meerut, Uttar Pradesh 250001", 29.012142, 77.769199, "government-hospital", "Meerut", None),
    ("f2", "Urban Primary Health Center, Zakir Colony", "WPWC+7CM, Hapur Rd, Zakir Colony, Meerut, Uttar Pradesh 250002", 28.945707, 77.721046, "phc", "Meerut", None),
    ("f3", "District Women Hospital Meerut", "Ahmed Rd, Khair Nagar, Meerut, Uttar Pradesh 250002", 28.98317, 77.70116, "government-hospital", "Meerut", None),
    ("f4", "Meerut Cantt General Hospital", "XPV3+HQ7, Begambagh, Meerut, Uttar Pradesh 250001", 28.993916, 77.704421, "government-hospital", "Meerut", None),
    ("f5", "CHC Dasna", "MGJH+3C3, Ikla - Inayatpur Rd, Dasna, Ghaziabad, Uttar Pradesh 201015", 28.680136, 77.528551, "chc", "Ghaziabad", None),
    ("f6", "Government Hospital, Sanjay Nagar", "170, P Block, Sector 23, Sanjay Nagar, Ghaziabad, Uttar Pradesh 201017", 28.686548, 77.453431, "government-hospital", "Ghaziabad", "+91 96233 96233"),
    ("f7", "Government Hospital Bamheta", "JFQ7+CMJ, Krishna Vihar Colony, Lal Kuan, Ghaziabad, Uttar Pradesh 201002", 28.6373, 77.465351, "government-hospital", "Ghaziabad", None),
    ("f8", "Government Hospital Fatehpur (Sadar)", "WRP7+76X, Abu Nagar, Fatehpur, Uttar Pradesh 212601", 25.935726, 80.813119, "government-hospital", "Fatehpur", None),
]

FIRST_NAMES = ["Ravi", "Sunita", "Anil", "Kavita", "Rajesh", "Meena", "Suresh", "Pooja",
               "Vijay", "Rekha", "Manoj", "Geeta", "Ashok", "Nisha", "Deepak", "Anju",
               "Sanjay", "Priya", "Ramesh", "Sarita"]
LAST_NAMES = ["Kumar", "Sharma", "Singh", "Verma", "Gupta", "Yadav", "Devi", "Prasad"]

PATIENTS_PER_DISTRICT = 60

# Diagnosis -> (icd10, per-district monthly quota schedule, oldest to newest, 6 months)
# Meerut tells the "steadily rising hypertension, flu spike this month" story
# from the pitch. Other districts get different shapes so the dashboard
# doesn't look identical everywhere (more realistic, and shows the tool
# generalizes rather than being hardcoded to one story).
DISTRICT_SCHEDULES = {
    "Meerut": {
        "Essential (primary) hypertension": ("I10", [9, 10, 11, 12, 13, 15]),   # ~20% qtr-over-qtr rise
        "Type 2 diabetes mellitus": ("E11", [4, 4, 5, 5, 6, 6]),
    },
    "Ghaziabad": {
        "Essential (primary) hypertension": ("I10", [8, 8, 9, 8, 9, 9]),        # flat
        "Type 2 diabetes mellitus": ("E11", [3, 4, 5, 7, 9, 11]),               # diabetes rising instead
    },
    "Fatehpur": {
        "Essential (primary) hypertension": ("I10", [6, 6, 5, 6, 5, 6]),        # stable
        "Type 2 diabetes mellitus": ("E11", [3, 3, 4, 3, 4, 3]),
    },
}

# Flu spike this month only, per district — well above each district's
# trailing baseline so detect_spikes() reliably fires.
FLU_SPIKE_THIS_MONTH = {"Meerut": 7, "Ghaziabad": 3, "Fatehpur": 2}
FLU_BASELINE_PER_MONTH = {"Meerut": 1, "Ghaziabad": 1, "Fatehpur": 0}


def random_name() -> str:
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


def month_anchor(months_ago: int) -> date:
    """Returns a date roughly `months_ago` months before today, safely
    within that calendar month (day 10) so date arithmetic never drifts
    across a month boundary."""
    today = date.today()
    total_month_index = today.year * 12 + (today.month - 1) - months_ago
    year = total_month_index // 12
    month = total_month_index % 12 + 1
    return date(year, month, 10)


async def insert_patient(pool: asyncpg.Pool, district: str, idx: int) -> tuple:
    patient_id = uuid4()
    doc_id = uuid4()
    public_token = secrets.token_urlsafe(12)
    name = random_name()
    gender = random.choice(["male", "female"])
    birth_year = random.randint(1945, 2005)
    blood_group = random.choice(["A+", "B+", "O+", "AB+", "A-", "O-", "B-"])

    await pool.execute(
        """INSERT INTO patients (id, public_token, name, gender, birth_date, blood_group,
            district, village, emergency_contact_name, emergency_contact_phone)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)""",
        patient_id, public_token, name, gender,
        date(birth_year, random.randint(1, 12), random.randint(1, 28)),
        blood_group, district, f"{district} Village {idx % 5 + 1}",
        random_name(), f"9{random.randint(100000000, 999999999)}",
    )
    await pool.execute(
        """INSERT INTO documents (id, patient_id, filename, document_type, source, raw_text, ocr_confidence)
           VALUES ($1,$2,$3,$4,$5,$6,$7)""",
        doc_id, patient_id, f"seed_doc_{idx}.pdf", "lab_report", "hospital_upload",
        "synthetic seed document", 95.0,
    )
    return patient_id, doc_id


async def seed():
    pool = await asyncpg.create_pool(settings.database_url)

    for fid, name, address, lat, lng, ftype, district, phone in FACILITIES:
        await pool.execute(
            """INSERT INTO facilities (id, name, address, latitude, longitude, type, district, phone)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8) ON CONFLICT (id) DO NOTHING""",
            fid, name, address, lat, lng, ftype, district, phone,
        )
    print(f"Seeded {len(FACILITIES)} facilities.")

    total_patients = 0
    total_records = 0

    for district, schedules in DISTRICT_SCHEDULES.items():
        patients = [await insert_patient(pool, district, i) for i in range(PATIENTS_PER_DISTRICT)]
        total_patients += len(patients)

        # Deterministic diagnosis quotas, month by month
        for label, (icd10, monthly_quota) in schedules.items():
            for months_ago, quota in zip(range(5, -1, -1), monthly_quota):
                month_date = month_anchor(months_ago)
                chosen = random.sample(patients, k=min(quota, len(patients)))
                for patient_id, doc_id in chosen:
                    recorded = month_date + timedelta(days=random.randint(0, 18))
                    await pool.execute(
                        """INSERT INTO extracted_records
                           (document_id, patient_id, record_type, label, icd10_code, recorded_date, extraction_method)
                           VALUES ($1,$2,'diagnosis',$3,$4,$5,'rule_based')""",
                        doc_id, patient_id, label, icd10, recorded,
                    )
                    total_records += 1

        # Flu: flat baseline for the last 3 trailing months, spike this month
        baseline = FLU_BASELINE_PER_MONTH[district]
        for months_ago in (3, 2, 1):
            month_date = month_anchor(months_ago)
            chosen = random.sample(patients, k=min(baseline, len(patients)))
            for patient_id, doc_id in chosen:
                recorded = month_date + timedelta(days=random.randint(0, 18))
                await pool.execute(
                    """INSERT INTO extracted_records
                       (document_id, patient_id, record_type, label, icd10_code, recorded_date, extraction_method)
                       VALUES ($1,$2,'diagnosis','Influenza, virus not identified','J11',$3,'rule_based')""",
                    doc_id, patient_id, recorded,
                )
                total_records += 1

        spike_count = FLU_SPIKE_THIS_MONTH[district]
        chosen = random.sample(patients, k=min(spike_count, len(patients)))
        today = date.today()
        for patient_id, doc_id in chosen:
            recorded = today - timedelta(days=random.randint(0, min(7, today.day - 1) if today.day > 1 else 0))
            await pool.execute(
                """INSERT INTO extracted_records
                   (document_id, patient_id, record_type, label, icd10_code, recorded_date, extraction_method)
                   VALUES ($1,$2,'diagnosis','Influenza, virus not identified','J11',$3,'rule_based')""",
                doc_id, patient_id, recorded,
            )
            total_records += 1

        # Lab value series (blood sugar) for trend charts on individual patient timelines
        for patient_id, doc_id in patients:
            base_sugar = random.uniform(85, 130)
            for months_ago in range(5, -1, -1):
                month_date = month_anchor(months_ago)
                value = round(base_sugar + random.uniform(-6, 6), 1)
                recorded = month_date + timedelta(days=random.randint(0, 18))
                await pool.execute(
                    """INSERT INTO extracted_records
                       (document_id, patient_id, record_type, label, value_numeric, unit, recorded_date, extraction_method)
                       VALUES ($1,$2,'lab_value','Blood sugar',$3,'mg/dL',$4,'rule_based')""",
                    doc_id, patient_id, value, recorded,
                )
                total_records += 1

        print(f"Seeded {district}: {len(patients)} patients.")

    print(f"Done. {total_patients} synthetic patients, {total_records} extracted records.")
    await pool.close()


if __name__ == "__main__":
    asyncio.run(seed())
