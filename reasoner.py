from models import ReasonerDecision, ToolResult
from state import AgentState


class Reasoner:
    """Decides what should happen after each task or tool execution."""

    def decide(self, state: AgentState, result: ToolResult) -> ReasonerDecision:
        if result.needs_user_input:
            return ReasonerDecision.STOP
        if not result.success and state.current_task and state.current_task.error:
            return ReasonerDecision.RETRY
        if not result.success:
            return ReasonerDecision.REPLAN
        if not state.pending_tasks:
            return ReasonerDecision.STOP
        return ReasonerDecision.CONTINUE
