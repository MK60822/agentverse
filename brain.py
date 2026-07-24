import json
from typing import Any

from config import get_settings
from prompts import PLANNING_PROMPT, SUMMARY_PROMPT, SYSTEM_PROMPT


class Brain:
    """LLM boundary for the Universal Bureaucracy Agent.

    All OpenAI calls live here. The rest of the application can run without an
    API key by using deterministic fallbacks for demos and local testing.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client = None

    @property
    def client(self):
        if self._client is None and self.settings.openai_api_key:
            from openai import OpenAI

            self._client = OpenAI(api_key=self.settings.openai_api_key)
        return self._client

    def _call_responses(self, prompt: str, instructions: str = SYSTEM_PROMPT) -> str:
        if not self.client:
            return self._offline_response(prompt)
        try:
            response = self.client.responses.create(
                model=self.settings.openai_model,
                instructions=instructions,
                input=prompt,
            )
            return response.output_text
        except Exception as exc:
            error_str = str(exc)
            if "insufficient_quota" in error_str or "429" in error_str:
                from utils.logger import get_logger
                get_logger("Brain").warning("OpenAI quota exceeded — using offline fallback.")
            else:
                from utils.logger import get_logger
                get_logger("Brain").warning("OpenAI call failed (%s) — using offline fallback.", exc)
            return self._offline_response(prompt)

    def _offline_response(self, prompt: str) -> str:
        lower_prompt = prompt.lower()
        if "passport" in lower_prompt:
            return (
                "I can help with the passport process. Please share the country you are applying from, "
                "your age, and whether you already have identity and address proof."
            )
        if "driving" in lower_prompt or "license" in lower_prompt:
            return (
                "I can help with the driving license process. Please share your country/state, age, "
                "and whether you need a learner or permanent license."
            )
        if "pan" in lower_prompt:
            return (
                "I can help with the PAN card application. Please share your full name, date of birth, "
                "father's name, and current address."
            )
        if "aadhaar" in lower_prompt or "aadhar" in lower_prompt:
            return (
                "I can help with Aadhaar enrollment. Please share your full name, date of birth, "
                "address, and mobile number."
            )
        if "birth" in lower_prompt:
            return (
                "I can help with the birth certificate application. Please share the child's name, "
                "date of birth, place of birth, and parent details."
            )
        if "income" in lower_prompt:
            return (
                "I can help with the income certificate application. Please share your name, "
                "address, occupation, and annual income details."
            )
        if "community" in lower_prompt or "caste" in lower_prompt:
            return (
                "I can help with the community certificate application. Please share your name, "
                "community/caste, and address proof."
            )
        if "pension" in lower_prompt:
            return (
                "I can help with the pension application. Please share your age, employment history, "
                "and the type of pension scheme you are applying for."
            )
        if "property" in lower_prompt or "registration" in lower_prompt:
            return (
                "I can help with property registration. Please share the property details, "
                "buyer and seller information, and the state where the property is located."
            )
        if "scheme" in lower_prompt or "subsidy" in lower_prompt:
            return (
                "I can help you find government schemes. Please share your state, income level, "
                "occupation, and the type of benefit you are looking for."
            )
        return (
            "I can help with this government procedure. Please share your country/state, age, "
            "and the exact service you want to complete."
        )

    def think(self, message: str, context: list[dict[str, Any]] | None = None) -> str:
        """Generate a conversational reply using full conversation context."""
        if context:
            history_lines = []
            for turn in context[-10:]:
                role = turn.get("role", "user")
                content = turn.get("content", "")
                history_lines.append(f"{role.upper()}: {content}")
            history_text = "\n".join(history_lines)
            prompt = f"Conversation so far:\n{history_text}\n\nLatest citizen message: {message}"
        else:
            prompt = f"Citizen request: {message}"
        return self._call_responses(prompt)

    def compose_reply(
        self,
        goal: str,
        procedure: str,
        missing_information: list[str],
        results: dict[str, Any],
        profile: dict[str, Any],
        context: list[dict[str, Any]] | None = None,
    ) -> str:
        """Ask the LLM to compose a final citizen-facing reply from agent results."""
        if not self.client:
            return self._build_offline_reply(procedure, missing_information, results, profile)

        summary = {
            "goal": goal,
            "procedure": procedure,
            "missing_information": missing_information,
            "profile": profile,
            "results_summary": {
                key: (
                    value if not isinstance(value, dict)
                    else {k: v for k, v in value.items() if k != "fields"}
                )
                for key, value in results.items()
            },
        }
        if context:
            summary["recent_history"] = [
                {"role": t.get("role"), "content": t.get("content", "")[:200]}
                for t in context[-6:]
            ]

        prompt = (
            "Based on the following agent execution summary, compose a helpful, "
            "structured reply for the citizen. Use bullet points. Be specific.\n\n"
            + json.dumps(summary, ensure_ascii=True, default=str)
        )
        return self._call_responses(prompt)

    def _build_offline_reply(
        self,
        procedure: str,
        missing_information: list[str],
        results: dict[str, Any],
        profile: dict[str, Any],
    ) -> str:
        procedure_label = procedure.replace("_", " ").title()
        if missing_information:
            fields = ", ".join(item.replace("_", " ") for item in missing_information[:4])
            return f"I can continue your {procedure_label} application.\nPlease provide: {fields}."

        lines = [f"Here is your {procedure_label} action plan:"]
        eligibility = results.get("Verify Eligibility", {})
        if isinstance(eligibility, dict):
            data = eligibility.get("data", eligibility)
            if isinstance(data, dict):
                missing_docs = data.get("missing_documents", [])
                if missing_docs:
                    lines.append("\nDocuments to prepare:")
                    lines.extend(f"  - {doc}" for doc in missing_docs)
                notes = data.get("notes", [])
                if notes:
                    lines.extend(f"  * {note}" for note in notes)

        search = results.get("Search Official Procedure", {})
        search_results = search.get("results", []) if isinstance(search, dict) else []
        if search_results:
            lines.append("\nOfficial links:")
            for item in search_results[:3]:
                lines.append(f"  - {item.get('title', 'Link')}: {item.get('url', '')}")

        pdf_result = results.get("Generate Checklist", {})
        if isinstance(pdf_result, dict) and pdf_result.get("path"):
            lines.append(f"\nGenerated checklist PDF: {pdf_result['path']}")

        if profile:
            lines.append("\nProfile details saved for this session.")
        return "\n".join(lines)

    def reason(self, prompt: str) -> str:
        return self._call_responses(prompt)

    def summarize(self, messages: list[dict[str, Any]]) -> str:
        return self._call_responses(
            json.dumps(messages, ensure_ascii=True),
            instructions=f"{SYSTEM_PROMPT}\n\n{SUMMARY_PROMPT}",
        )

    def classify(self, message: str) -> str:
        lower_message = message.lower()
        keywords = {
            "passport": ["passport"],
            "driving_license": ["driving", "license", "licence", "dl"],
            "pan": ["pan card", "pan number", "permanent account number"],
            "aadhaar": ["aadhaar", "aadhar", "uidai"],
            "birth_certificate": ["birth certificate", "birth cert"],
            "income_certificate": ["income certificate", "income cert"],
            "community_certificate": ["community certificate", "caste certificate", "community cert"],
            "pension": ["pension"],
            "property_registration": ["property registration", "property deed", "land registration"],
            "government_scheme": ["government scheme", "scheme", "subsidy", "benefit"],
        }
        for procedure, terms in keywords.items():
            if any(term in lower_message for term in terms):
                return procedure
        if self.client:
            result = self._call_responses(
                f"Classify this request into one procedure type only: {message}",
                instructions=SYSTEM_PROMPT,
            )
            return result.strip().lower().replace(" ", "_")
        return "unknown"

    def plan(self, message: str) -> list[str]:
        if self.client:
            result = self._call_responses(
                f"{PLANNING_PROMPT}\nCitizen request: {message}\nReturn one step per line.",
                instructions=SYSTEM_PROMPT,
            )
            return [line.strip("- 1234567890.").strip() for line in result.splitlines() if line.strip()]
        return [
            "Identify procedure and jurisdiction",
            "Verify eligibility",
            "Collect required documents",
            "Search official procedure",
            "Generate form draft",
            "Generate checklist PDF",
        ]
