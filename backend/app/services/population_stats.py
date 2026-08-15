"""
Aggregation queries powering the population health dashboard.

Everything here works on anonymized, aggregated counts — no query in this
file ever returns individual patient identity alongside a district/date
grouping. This is the genuinely unclaimed layer none of the consumer PHR
apps offer, because it requires cross-patient aggregation that a
single-user record app structurally can't do.
"""

import asyncpg


async def district_summary(pool: asyncpg.Pool, district: str) -> list[dict]:
    """Current-quarter case counts per diagnosis label for a district,
    compared against the prior quarter — this is what powers the
    '+18% this quarter' style stat cards."""
    rows = await pool.fetch(
        """
        WITH current_q AS (
            SELECT r.label, COUNT(*) AS current_count
            FROM extracted_records r
            JOIN patients p ON p.id = r.patient_id
            WHERE r.record_type = 'diagnosis'
              AND p.district = $1
              AND r.recorded_date >= (CURRENT_DATE - INTERVAL '90 days')
            GROUP BY r.label
        ),
        prior_q AS (
            SELECT r.label, COUNT(*) AS prior_count
            FROM extracted_records r
            JOIN patients p ON p.id = r.patient_id
            WHERE r.record_type = 'diagnosis'
              AND p.district = $1
              AND r.recorded_date >= (CURRENT_DATE - INTERVAL '180 days')
              AND r.recorded_date < (CURRENT_DATE - INTERVAL '90 days')
            GROUP BY r.label
        )
        SELECT
            COALESCE(c.label, p.label) AS label,
            COALESCE(c.current_count, 0) AS current_count,
            COALESCE(p.prior_count, 0) AS prior_count
        FROM current_q c
        FULL OUTER JOIN prior_q p ON c.label = p.label
        ORDER BY current_count DESC
        """,
        district,
    )
    results = []
    for row in rows:
        current, prior = row["current_count"], row["prior_count"]
        pct_change = None
        if prior > 0:
            pct_change = round(((current - prior) / prior) * 100, 1)
        elif current > 0:
            pct_change = 100.0
        results.append({
            "label": row["label"],
            "current_count": current,
            "prior_count": prior,
            "pct_change": pct_change,
        })
    return results


async def monthly_trend(pool: asyncpg.Pool, district: str, diagnosis_label: str, months: int = 6) -> list[dict]:
    rows = await pool.fetch(
        """
        SELECT
            to_char(date_trunc('month', r.recorded_date), 'YYYY-MM') AS month,
            COUNT(*) AS case_count
        FROM extracted_records r
        JOIN patients p ON p.id = r.patient_id
        WHERE r.record_type = 'diagnosis'
          AND r.label = $1
          AND p.district = $2
          AND r.recorded_date >= (CURRENT_DATE - ($3 || ' months')::INTERVAL)
        GROUP BY month
        ORDER BY month ASC
        """,
        diagnosis_label, district, str(months),
    )
    return [{"month": r["month"], "case_count": r["case_count"]} for r in rows]


async def detect_spikes(pool: asyncpg.Pool, district: str, threshold_pct: float = 20.0) -> list[dict]:
    """Flags diagnoses whose case count this month is up sharply vs. the
    trailing 3-month average — a simple, explainable outbreak signal."""
    rows = await pool.fetch(
        """
        WITH this_month AS (
            SELECT r.label, COUNT(*) AS count
            FROM extracted_records r
            JOIN patients p ON p.id = r.patient_id
            WHERE r.record_type = 'diagnosis'
              AND p.district = $1
              AND r.recorded_date >= date_trunc('month', CURRENT_DATE)
            GROUP BY r.label
        ),
        trailing_avg AS (
            SELECT r.label, COUNT(*) / 3.0 AS avg_count
            FROM extracted_records r
            JOIN patients p ON p.id = r.patient_id
            WHERE r.record_type = 'diagnosis'
              AND p.district = $1
              AND r.recorded_date >= (date_trunc('month', CURRENT_DATE) - INTERVAL '3 months')
              AND r.recorded_date < date_trunc('month', CURRENT_DATE)
            GROUP BY r.label
        )
        SELECT t.label, t.count AS this_month_count, COALESCE(a.avg_count, 0) AS trailing_avg
        FROM this_month t
        LEFT JOIN trailing_avg a ON a.label = t.label
        """,
        district,
    )
    spikes = []
    for row in rows:
        avg = float(row["trailing_avg"])
        current = row["this_month_count"]
        if avg > 0:
            pct_above = ((current - avg) / avg) * 100
            if pct_above >= threshold_pct:
                spikes.append({
                    "label": row["label"],
                    "this_month_count": current,
                    "trailing_avg": round(avg, 1),
                    "pct_above_baseline": round(pct_above, 1),
                })
        elif current >= 3:  # new-condition signal with no prior baseline
            spikes.append({
                "label": row["label"],
                "this_month_count": current,
                "trailing_avg": 0,
                "pct_above_baseline": None,
            })
    return sorted(spikes, key=lambda s: s["this_month_count"], reverse=True)


async def list_districts(pool: asyncpg.Pool) -> list[str]:
    rows = await pool.fetch(
        "SELECT DISTINCT district FROM patients WHERE district IS NOT NULL ORDER BY district"
    )
    return [r["district"] for r in rows]
