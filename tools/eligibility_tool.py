from typing import Any

from models import EligibilityResponse, ProcedureType
from utils.helpers import normalize_documents
from utils.logger import get_logger


class EligibilityTool:
    """Rule-based demo eligibility checks for common citizen procedures."""

    REQUIRED_DOCUMENTS: dict[ProcedureType, list[str]] = {
        ProcedureType.PASSPORT: [
            "identity proof",
            "address proof",
            "date of birth proof",
            "passport photo",
        ],
        ProcedureType.DRIVING_LICENSE: [
            "age proof",
            "address proof",
            "identity proof",
            "passport photo",
        ],
        ProcedureType.PAN: [
            "identity proof",
            "address proof",
            "date of birth proof",
        ],
        ProcedureType.AADHAAR: [
            "identity proof",
            "address proof",
        ],
        ProcedureType.BIRTH_CERTIFICATE: [
            "hospital birth record",
            "parent identity proof",
        ],
        ProcedureType.INCOME_CERTIFICATE: [
            "identity proof",
            "address proof",
            "income proof",
        ],
        ProcedureType.COMMUNITY_CERTIFICATE: [
            "identity proof",
            "address proof",
            "community proof",
        ],
        ProcedureType.PENSION: [
            "identity proof",
            "age proof",
            "address proof",
            "employment proof",
            "bank account details",
        ],
        ProcedureType.PROPERTY_REGISTRATION: [
            "property title deed",
            "identity proof",
            "address proof",
            "encumbrance certificate",
            "no objection certificate",
        ],
        ProcedureType.GOVERNMENT_SCHEME: [
            "identity proof",
            "address proof",
            "income proof",
        ],
    }

    MIN_AGE: dict[ProcedureType, int] = {
        ProcedureType.PASSPORT: 0,
        ProcedureType.DRIVING_LICENSE: 18,
        ProcedureType.PAN: 0,
        ProcedureType.AADHAAR: 0,
        ProcedureType.BIRTH_CERTIFICATE: 0,
        ProcedureType.INCOME_CERTIFICATE: 18,
        ProcedureType.COMMUNITY_CERTIFICATE: 18,
        ProcedureType.PENSION: 60,
        ProcedureType.PROPERTY_REGISTRATION: 18,
        ProcedureType.GOVERNMENT_SCHEME: 0,
    }

    PROCEDURE_NOTES: dict[ProcedureType, list[str]] = {
        ProcedureType.PASSPORT: [
            "Apply online at passportindia.gov.in or visit your nearest Passport Seva Kendra.",
            "Tatkal service is available for urgent applications at an additional fee.",
        ],
        ProcedureType.DRIVING_LICENSE: [
            "A learner's license must be held for at least 30 days before applying for a permanent license.",
            "A driving test is mandatory for a permanent license.",
        ],
        ProcedureType.PAN: [
            "Apply online at incometax.gov.in or through NSDL/UTIITSL portals.",
            "PAN is mandatory for income tax filing and financial transactions above ₹50,000.",
        ],
        ProcedureType.AADHAAR: [
            "Visit the nearest Aadhaar enrollment center with original documents.",
            "Biometric data (fingerprints and iris scan) will be collected at the center.",
        ],
        ProcedureType.BIRTH_CERTIFICATE: [
            "Birth must be registered within 21 days at the local municipal office.",
            "Late registration requires an affidavit and additional documents.",
        ],
        ProcedureType.INCOME_CERTIFICATE: [
            "Income certificate is issued by the Tehsildar or Revenue Officer.",
            "Valid for one year from the date of issue.",
        ],
        ProcedureType.COMMUNITY_CERTIFICATE: [
            "Community certificate is issued by the Revenue Divisional Officer (RDO).",
            "Required for OBC/SC/ST reservations in education and government jobs.",
        ],
        ProcedureType.PENSION: [
            "Pension eligibility varies by scheme (EPS, NPS, Old Age Pension, etc.).",
            "Apply through your employer's HR department or the nearest pension office.",
        ],
        ProcedureType.PROPERTY_REGISTRATION: [
            "Stamp duty and registration fees vary by state and property value.",
            "Both buyer and seller must be present at the Sub-Registrar's office.",
        ],
        ProcedureType.GOVERNMENT_SCHEME: [
            "Eligibility criteria vary by scheme. Check the official scheme portal for details.",
            "Many schemes require Aadhaar-linked bank accounts for direct benefit transfer.",
        ],
    }

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)

    def check(
        self,
        procedure: ProcedureType,
        country: str | None = None,
        age: int | None = None,
        profile: dict[str, Any] | None = None,
        documents: list[str] | None = None,
    ) -> EligibilityResponse:
        self.logger.info("Running eligibility check for %s", procedure.value)
        profile = profile or {}
        country = country or profile.get("country")
        age = age if age is not None else profile.get("age")
        provided_documents = normalize_documents(documents or profile.get("documents", []))

        missing_information: list[str] = []
        if not country:
            missing_information.append("country")
        if age is None and procedure in self.MIN_AGE:
            missing_information.append("age")

        required_documents = self.REQUIRED_DOCUMENTS.get(
            procedure,
            ["identity proof", "address proof", "supporting document"],
        )
        missing_documents = [
            required
            for required in required_documents
            if not any(required in provided for provided in provided_documents)
        ]

        notes: list[str] = list(self.PROCEDURE_NOTES.get(procedure, []))
        eligible = not missing_information
        min_age = self.MIN_AGE.get(procedure)
        if min_age is not None and age is not None and age < min_age:
            eligible = False
            notes.insert(0, f"Applicant must be at least {min_age} years old for this procedure.")
        if missing_documents:
            notes.append("Eligibility is provisional until all required documents are verified.")

        return EligibilityResponse(
            procedure=procedure,
            eligible=eligible,
            missing_information=missing_information,
            missing_documents=missing_documents,
            notes=notes,
        )
