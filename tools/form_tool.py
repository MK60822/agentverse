from typing import Any

from models import FormField, FormResponse, ProcedureType
from utils.logger import get_logger


class FormTool:
    """Creates structured JSON government form drafts."""

    # (field_name, label, field_type)
    FIELD_TEMPLATES: dict[ProcedureType, list[tuple[str, str, str]]] = {
        ProcedureType.PASSPORT: [
            ("full_name", "Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("country", "Country Applying From", "text"),
            ("address", "Current Address", "textarea"),
            ("identity_proof", "Identity Proof Type", "text"),
            ("address_proof", "Address Proof Type", "text"),
            ("birth_proof", "Date of Birth Proof Type", "text"),
        ],
        ProcedureType.DRIVING_LICENSE: [
            ("full_name", "Full Name", "text"),
            ("age", "Age", "number"),
            ("date_of_birth", "Date of Birth", "date"),
            ("state", "State / Province", "text"),
            ("license_type", "License Type (Learner / Permanent)", "text"),
            ("address", "Current Address", "textarea"),
            ("age_proof", "Age Proof Type", "text"),
            ("address_proof", "Address Proof Type", "text"),
        ],
        ProcedureType.PAN: [
            ("full_name", "Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("father_name", "Father's Name", "text"),
            ("address", "Current Address", "textarea"),
            ("email", "Email Address", "email"),
            ("phone", "Mobile Number", "text"),
            ("identity_proof", "Identity Proof Type", "text"),
        ],
        ProcedureType.AADHAAR: [
            ("full_name", "Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("gender", "Gender", "text"),
            ("address", "Current Address", "textarea"),
            ("phone", "Mobile Number", "text"),
            ("identity_proof", "Identity Proof Type", "text"),
            ("address_proof", "Address Proof Type", "text"),
        ],
        ProcedureType.BIRTH_CERTIFICATE: [
            ("child_name", "Child's Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("place_of_birth", "Place of Birth (Hospital / Location)", "text"),
            ("father_name", "Father's Full Name", "text"),
            ("mother_name", "Mother's Full Name", "text"),
            ("parent_address", "Parent's Address", "textarea"),
            ("hospital_record", "Hospital Birth Record Available", "text"),
        ],
        ProcedureType.INCOME_CERTIFICATE: [
            ("full_name", "Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("address", "Current Address", "textarea"),
            ("occupation", "Occupation", "text"),
            ("annual_income", "Annual Income (₹)", "number"),
            ("state", "State", "text"),
            ("district", "District", "text"),
            ("identity_proof", "Identity Proof Type", "text"),
        ],
        ProcedureType.COMMUNITY_CERTIFICATE: [
            ("full_name", "Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("community", "Community / Caste", "text"),
            ("religion", "Religion", "text"),
            ("address", "Current Address", "textarea"),
            ("state", "State", "text"),
            ("district", "District", "text"),
            ("identity_proof", "Identity Proof Type", "text"),
        ],
        ProcedureType.PENSION: [
            ("full_name", "Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("age", "Age", "number"),
            ("pension_scheme", "Pension Scheme Name", "text"),
            ("employment_type", "Employment Type (Govt / Private / Self)", "text"),
            ("years_of_service", "Years of Service", "number"),
            ("bank_account", "Bank Account Number", "text"),
            ("ifsc_code", "IFSC Code", "text"),
            ("address", "Current Address", "textarea"),
        ],
        ProcedureType.PROPERTY_REGISTRATION: [
            ("buyer_name", "Buyer's Full Name", "text"),
            ("seller_name", "Seller's Full Name", "text"),
            ("property_address", "Property Address", "textarea"),
            ("property_area", "Property Area (sq ft)", "number"),
            ("property_value", "Property Value (₹)", "number"),
            ("state", "State", "text"),
            ("district", "District", "text"),
            ("title_deed_number", "Title Deed Number", "text"),
            ("identity_proof", "Identity Proof Type", "text"),
        ],
        ProcedureType.GOVERNMENT_SCHEME: [
            ("full_name", "Full Name", "text"),
            ("date_of_birth", "Date of Birth", "date"),
            ("scheme_name", "Scheme Name", "text"),
            ("state", "State", "text"),
            ("district", "District", "text"),
            ("annual_income", "Annual Income (₹)", "number"),
            ("occupation", "Occupation", "text"),
            ("aadhaar_number", "Aadhaar Number", "text"),
            ("bank_account", "Bank Account Number", "text"),
        ],
    }

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)

    def generate(self, procedure: ProcedureType, profile: dict[str, Any] | None = None) -> FormResponse:
        self.logger.info("Generating form draft for %s", procedure.value)
        profile = profile or {}
        fields = self.FIELD_TEMPLATES.get(
            procedure,
            [
                ("full_name", "Full Name", "text"),
                ("country", "Country", "text"),
                ("state", "State / Province", "text"),
                ("purpose", "Purpose", "textarea"),
            ],
        )
        return FormResponse(
            procedure=procedure,
            title=f"{procedure.value.replace('_', ' ').title()} Application Draft",
            fields=[
                FormField(
                    name=name,
                    label=label,
                    field_type=field_type,
                    value=profile.get(name),
                    required=True,
                )
                for name, label, field_type in fields
            ],
        )
