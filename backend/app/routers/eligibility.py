from fastapi import APIRouter

from app.models import PmjayCheckRequest
from app.services.scheme_eligibility import SocioEconomicProfile, check_pmjay_eligibility

router = APIRouter(prefix="/api/eligibility", tags=["eligibility"])


@router.post("/pmjay")
async def check_pmjay(payload: PmjayCheckRequest):
    profile = SocioEconomicProfile(
        age=payload.age,
        category=payload.category,
        occupation=payload.occupation,
        has_kutcha_house=payload.has_kutcha_house,
        is_income_tax_payer=payload.is_income_tax_payer,
        is_govt_employee=payload.is_govt_employee,
    )
    result = check_pmjay_eligibility(profile)
    return {
        "eligible": result.eligible,
        "reason": result.reason,
        "disclaimer": result.disclaimer,
        "matched_rule": result.matched_rule,
    }
