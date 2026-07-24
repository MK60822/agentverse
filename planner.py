from models import ProcedureType, TaskItem
from task import TaskFactory


class Planner:
    """Builds ordered executable tasks from a citizen goal."""

    def classify_procedure(self, message: str) -> ProcedureType:
        lower_message = message.lower()
        mapping = {
            ProcedureType.PASSPORT: ["passport"],
            ProcedureType.DRIVING_LICENSE: ["driving license", "driving licence", "dl ", "driver license"],
            ProcedureType.PAN: ["pan card", "pan number", "permanent account number"],
            ProcedureType.AADHAAR: ["aadhaar", "aadhar", "uidai"],
            ProcedureType.BIRTH_CERTIFICATE: ["birth certificate", "birth cert"],
            ProcedureType.INCOME_CERTIFICATE: ["income certificate", "income cert"],
            ProcedureType.COMMUNITY_CERTIFICATE: ["community certificate", "caste certificate", "community cert"],
            ProcedureType.PENSION: ["pension"],
            ProcedureType.PROPERTY_REGISTRATION: ["property registration", "property deed", "land registration", "register property"],
            ProcedureType.GOVERNMENT_SCHEME: ["government scheme", "govt scheme", "subsidy", "benefit scheme"],
        }
        for procedure, keywords in mapping.items():
            if any(keyword in lower_message for keyword in keywords):
                return procedure
        # Broader single-word fallbacks (lower priority)
        broad = {
            ProcedureType.DRIVING_LICENSE: ["driving", "license", "licence"],
            ProcedureType.PAN: [" pan "],
            ProcedureType.PROPERTY_REGISTRATION: ["property", "deed"],
            ProcedureType.GOVERNMENT_SCHEME: ["scheme"],
        }
        for procedure, keywords in broad.items():
            if any(keyword in lower_message for keyword in keywords):
                return procedure
        return ProcedureType.UNKNOWN

    def create_plan(self, message: str) -> tuple[ProcedureType, list[TaskItem]]:
        procedure = self.classify_procedure(message)
        tasks_by_procedure: dict[ProcedureType, list[tuple[str, str, str | None]]] = {
            ProcedureType.PASSPORT: [
                ("Verify Eligibility", "Check passport eligibility and missing citizen details.", "eligibility"),
                ("Collect Documents", "List required identity, address, birth, and photo documents.", "form"),
                ("Search Official Procedure", "Find official passport application procedure.", "search"),
                ("Generate Form Draft", "Create a structured passport application draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.DRIVING_LICENSE: [
                ("Verify Eligibility", "Check age and license type requirements.", "eligibility"),
                ("Collect Documents", "List proof of age, address, and identity documents.", "form"),
                ("Search Official Procedure", "Find the official driving license application procedure.", "search"),
                ("Generate Form Draft", "Create a structured driving license form draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.PAN: [
                ("Verify Eligibility", "Check basic PAN eligibility and missing applicant details.", "eligibility"),
                ("Collect Documents", "List identity, address, and birth proof documents.", "form"),
                ("Search Official Procedure", "Find official PAN application procedure.", "search"),
                ("Generate Form Draft", "Create a structured PAN form draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.AADHAAR: [
                ("Verify Eligibility", "Check Aadhaar enrollment readiness.", "eligibility"),
                ("Collect Documents", "List proof of identity, address, and date of birth documents.", "form"),
                ("Search Official Procedure", "Find UIDAI enrollment procedure.", "search"),
                ("Generate Form Draft", "Create a structured Aadhaar enrollment draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.BIRTH_CERTIFICATE: [
                ("Verify Eligibility", "Check birth certificate application requirements.", "eligibility"),
                ("Collect Documents", "List hospital records and parent identity documents.", "form"),
                ("Search Official Procedure", "Find official birth certificate registration procedure.", "search"),
                ("Generate Form Draft", "Create a structured birth certificate application draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.INCOME_CERTIFICATE: [
                ("Verify Eligibility", "Check income certificate eligibility criteria.", "eligibility"),
                ("Collect Documents", "List identity, address, and income proof documents.", "form"),
                ("Search Official Procedure", "Find official income certificate application procedure.", "search"),
                ("Generate Form Draft", "Create a structured income certificate application draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.COMMUNITY_CERTIFICATE: [
                ("Verify Eligibility", "Check community certificate eligibility criteria.", "eligibility"),
                ("Collect Documents", "List identity, address, and community proof documents.", "form"),
                ("Search Official Procedure", "Find official community certificate application procedure.", "search"),
                ("Generate Form Draft", "Create a structured community certificate application draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.PENSION: [
                ("Verify Eligibility", "Check pension scheme eligibility based on age and employment.", "eligibility"),
                ("Collect Documents", "List identity, age proof, employment, and bank documents.", "form"),
                ("Search Official Procedure", "Find official pension application procedure.", "search"),
                ("Generate Form Draft", "Create a structured pension application draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.PROPERTY_REGISTRATION: [
                ("Verify Eligibility", "Check property registration requirements and stamp duty.", "eligibility"),
                ("Collect Documents", "List property documents, identity proofs, and NOC requirements.", "form"),
                ("Search Official Procedure", "Find official property registration procedure.", "search"),
                ("Generate Form Draft", "Create a structured property registration draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
            ProcedureType.GOVERNMENT_SCHEME: [
                ("Verify Eligibility", "Check eligibility for the requested government scheme.", "eligibility"),
                ("Collect Documents", "List documents required for scheme enrollment.", "form"),
                ("Search Official Procedure", "Find official scheme application procedure.", "search"),
                ("Generate Form Draft", "Create a structured scheme application draft.", "form"),
                ("Generate Checklist", "Create a PDF checklist for the citizen.", "pdf"),
            ],
        }
        default_tasks: list[tuple[str, str, str | None]] = [
            ("Clarify Procedure", "Ask for exact government service and jurisdiction.", None),
            ("Verify Eligibility", "Check known eligibility criteria.", "eligibility"),
            ("Search Official Procedure", "Find official process details.", "search"),
            ("Generate Checklist", "Create a PDF checklist from collected facts.", "pdf"),
        ]
        raw_tasks = tasks_by_procedure.get(procedure, default_tasks)
        return procedure, [TaskFactory.create(name, description, tool) for name, description, tool in raw_tasks]
