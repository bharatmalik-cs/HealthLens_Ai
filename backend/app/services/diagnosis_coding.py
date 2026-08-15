"""
ICD-10 code lookup for common diagnoses seen in Indian primary/general care.

Maps free text ("high bp", "sugar problem", "TB") to a standard ICD-10 code
so the same underlying condition is tracked consistently across patients —
this is what makes the population health dashboard's disease counts
meaningful instead of fragmented across a dozen text variants of the same
diagnosis.

Codes are standard, stable ICD-10 codes — not scheme/policy data, so they
don't go stale.
"""

from dataclasses import dataclass


@dataclass
class Icd10Entry:
    code: str
    standard_name: str
    aliases: list[str]


ICD10_LOOKUP: list[Icd10Entry] = [
    Icd10Entry("I10", "Essential (primary) hypertension",
               ["hypertension", "high bp", "high blood pressure", "htn", "bp problem"]),
    Icd10Entry("E11", "Type 2 diabetes mellitus",
               ["type 2 diabetes", "diabetes", "sugar problem", "high sugar", "t2dm"]),
    Icd10Entry("A15", "Respiratory tuberculosis",
               ["tb", "tuberculosis", "pulmonary tb"]),
    Icd10Entry("D50", "Iron deficiency anaemia",
               ["anemia", "anaemia", "low hemoglobin", "low hb"]),
    Icd10Entry("B54", "Malaria, unspecified", ["malaria"]),
    Icd10Entry("A09", "Infectious gastroenteritis and colitis (diarrhoeal disease)",
               ["diarrhea", "diarrhoea", "loose motion", "gastroenteritis"]),
    Icd10Entry("J45", "Asthma", ["asthma", "breathing problem"]),
    Icd10Entry("E66", "Obesity", ["obesity", "overweight"]),
    Icd10Entry("O26", "Pregnancy-related complication, unspecified",
               ["pregnancy complication", "anc issue"]),
    Icd10Entry("L30", "Dermatitis, unspecified", ["skin infection", "rash", "skin problem"]),
    Icd10Entry("J11", "Influenza, virus not identified",
               ["flu", "flu-like", "influenza", "viral fever"]),
    Icd10Entry("E78", "Disorders of lipoprotein metabolism (high cholesterol)",
               ["high cholesterol", "cholesterol", "lipid problem", "dyslipidemia"]),
]


def match_diagnosis_to_icd10(free_text: str) -> Icd10Entry | None:
    normalized = free_text.strip().lower()
    for entry in ICD10_LOOKUP:
        if entry.standard_name.lower() == normalized:
            return entry
        if any(alias in normalized for alias in entry.aliases):
            return entry
    return None
