"""
Ayushman Bharat PM-JAY eligibility check — ported from the reference build's
schemeEligibility.ts, same real-world rule sourcing:

- Universal eligibility for citizens aged 70+ (Ayushman Vaya Vandana, Sept 2024)
- Rural: SECC 2011 deprivation criteria (SC/ST household, kutcha house, etc.)
- Urban: 11 recognised occupational categories
- Hard exclusions: income-tax payers, government employees

NOTE: this is a good-faith pre-check based on self-reported fields, not a
connection to the government's actual SECC 2011 database. Every result
carries an explicit disclaimer — always surface it in the UI.
"""

from dataclasses import dataclass, field

URBAN_ELIGIBLE_OCCUPATIONS = {
    "construction-worker", "domestic-worker", "street-vendor", "rag-picker",
    "mason", "plumber", "painter", "welder", "coolie", "security-guard",
    "head-load-worker",
}

DISCLAIMER = (
    "This is a good-faith pre-check based on the information provided, not an official "
    "determination. Final eligibility is confirmed against the SECC 2011 database via the "
    "official PM-JAY 'Am I Eligible' tool (pmjay.gov.in)."
)


@dataclass
class SocioEconomicProfile:
    age: int
    category: str  # "SC" | "ST" | "OBC" | "general"
    occupation: str | None = None
    has_kutcha_house: bool = False
    is_income_tax_payer: bool = False
    is_govt_employee: bool = False


@dataclass
class EligibilityResult:
    eligible: bool
    reason: str
    disclaimer: str = DISCLAIMER
    matched_rule: str | None = None


def check_pmjay_eligibility(profile: SocioEconomicProfile) -> EligibilityResult:
    if profile.is_income_tax_payer:
        return EligibilityResult(False, "Households with an income-tax-paying member are excluded from PM-JAY.")
    if profile.is_govt_employee:
        return EligibilityResult(False, "Households with a regular government employee are excluded from PM-JAY.")

    if profile.age >= 70:
        return EligibilityResult(
            True,
            "All citizens aged 70 and above are eligible for PM-JAY, regardless of income (Ayushman Vaya Vandana).",
            matched_rule="age-70-plus-universal",
        )

    if profile.category in ("SC", "ST"):
        return EligibilityResult(
            True,
            f"{profile.category} households qualify under SECC 2011 deprivation criteria.",
            matched_rule="sc-st-household",
        )

    if profile.has_kutcha_house:
        return EligibilityResult(
            True,
            "Households living in a one-room kutcha house qualify under SECC 2011 deprivation criteria.",
            matched_rule="kutcha-house",
        )

    if profile.occupation and profile.occupation in URBAN_ELIGIBLE_OCCUPATIONS:
        return EligibilityResult(
            True,
            f'Occupation "{profile.occupation}" falls under one of the 11 PM-JAY urban eligible worker categories.',
            matched_rule="urban-occupation",
        )

    return EligibilityResult(False, "No matching PM-JAY deprivation or occupational criterion found.")
