from typing import Any

from models import ProcedureType, TaskItem, ToolResult
from state import AgentState
from tools.api_tool import GovernmentAPITool
from tools.calculator_tool import CalculatorTool
from tools.eligibility_tool import EligibilityTool
from tools.form_tool import FormTool
from tools.pdf_tool import PDFGeneratorTool
from tools.rag_tool import RAGTool
from tools.search_tool import GovernmentSearchTool
from utils.logger import get_logger


class ToolManager:
    """Routes planned tasks to concrete tool implementations."""

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)
        self.eligibility_tool = EligibilityTool()
        self.search_tool = GovernmentSearchTool()
        self.pdf_tool = PDFGeneratorTool()
        self.calculator_tool = CalculatorTool()
        self.rag_tool = RAGTool()
        self.form_tool = FormTool()
        self.api_tool = GovernmentAPITool()

    def execute_task(
        self,
        task: TaskItem,
        state: AgentState,
        profile: dict[str, Any] | None = None,
    ) -> ToolResult:
        profile = profile or {}
        tool_name = task.tool_name
        state.current_tool = tool_name
        self.logger.info("Executing task '%s' with tool '%s'", task.name, tool_name)

        try:
            if tool_name == "eligibility":
                return self._run_eligibility(state.procedure, profile)
            if tool_name == "search":
                return self._run_search(state.procedure, profile)
            if tool_name == "pdf":
                return self._run_pdf(state, profile)
            if tool_name == "form":
                return self._run_form(state.procedure, profile)
            if tool_name == "rag":
                return self._run_rag(state.goal)
            if tool_name == "api":
                data = self.api_tool.call(state.procedure.value, {"profile": profile})
                return ToolResult(tool_name="api", success=True, data=data)
            return ToolResult(tool_name=tool_name or "manual", success=True, data={"message": task.description})
        except Exception as exc:
            self.logger.exception("Tool execution failed")
            return ToolResult(tool_name=tool_name or "unknown", success=False, error=str(exc))

    def _run_eligibility(self, procedure: ProcedureType, profile: dict[str, Any]) -> ToolResult:
        result = self.eligibility_tool.check(
            procedure=procedure,
            country=profile.get("country"),
            age=profile.get("age"),
            profile=profile,
            documents=profile.get("documents", []),
        )
        return ToolResult(
            tool_name="eligibility",
            success=True,
            data=result.model_dump(),
            needs_user_input=result.missing_information,
        )

    def _run_search(self, procedure: ProcedureType, profile: dict[str, Any]) -> ToolResult:
        jurisdiction = " ".join(
            value for value in [profile.get("country"), profile.get("state")] if value
        )
        query = f"{procedure.value.replace('_', ' ')} application {jurisdiction}".strip()
        response = self.search_tool.search(query)
        return ToolResult(
            tool_name="search",
            success=True,
            data=response.model_dump(),
        )

    def _run_pdf(self, state: AgentState, profile: dict[str, Any]) -> ToolResult:
        title = f"{state.procedure.value.replace('_', ' ').title()} Checklist"
        content = {
            "goal": state.goal,
            "profile": profile,
            "completed_tasks": [task.name for task in state.completed_tasks],
            "results": state.results,
        }
        response = self.pdf_tool.generate(title=title, content=content)
        return ToolResult(tool_name="pdf", success=True, data=response.model_dump())

    def _run_form(self, procedure: ProcedureType, profile: dict[str, Any]) -> ToolResult:
        response = self.form_tool.generate(procedure=procedure, profile=profile)
        missing_fields = [field.name for field in response.fields if field.required and not field.value]
        return ToolResult(
            tool_name="form",
            success=True,
            data=response.model_dump(),
            needs_user_input=missing_fields[:3],
        )

    def _run_rag(self, question: str) -> ToolResult:
        ingest_result = self.rag_tool.ingest()
        answer = self.rag_tool.answer(question)
        return ToolResult(
            tool_name="rag",
            success=True,
            data={"ingest": ingest_result, "answer": answer},
        )
