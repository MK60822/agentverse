import sys
from typing import Any
from uuid import uuid4

from brain import Brain
from memory import Memory
from models import AgentStatus, ChatRequest, ChatResponse, ProcedureType, ReasonerDecision, TaskStatus
from planner import Planner
from reasoner import Reasoner
from state import AgentState
from tool_manager import ToolManager
from utils.helpers import merge_profile
from utils.logger import get_logger


BORDER = "=" * 50
DEFAULT_REQUEST = "I want to apply for a passport"


class UniversalBureaucracyAgent:
    """Autonomous agent that plans, uses tools, stores memory, and replies."""

    def __init__(
        self,
        brain: Brain | None = None,
        memory: Memory | None = None,
        planner: Planner | None = None,
        reasoner: Reasoner | None = None,
        tool_manager: ToolManager | None = None,
    ) -> None:
        self.logger = get_logger(self.__class__.__name__)
        self.brain = brain or Brain()
        self.memory = memory or Memory()
        self.planner = planner or Planner()
        self.reasoner = reasoner or Reasoner()
        self.tool_manager = tool_manager or ToolManager()

    def handle_message(self, request: ChatRequest) -> ChatResponse:
        profile = merge_profile(self.memory.get_profile(request.user_id), request.profile)

        # Restore or create session
        session_id = request.session_id
        if session_id:
            saved = self.memory.get_session(session_id)
            if saved and saved.get("procedure") and saved["procedure"] != ProcedureType.UNKNOWN.value:
                # Merge saved profile into current profile
                saved_profile = saved.get("results", {}).get("profile", {})
                profile = merge_profile(saved_profile, profile)
        else:
            session_id = str(uuid4())

        self.memory.add_chat(session_id, request.user_id, "citizen", request.message)
        conversation = [
            {"role": msg.role, "content": msg.content}
            for msg in self.memory.get_conversation(session_id, limit=20)
        ]

        procedure, tasks = self.planner.create_plan(request.message)
        state = AgentState(
            session_id=session_id,
            user_id=request.user_id,
            goal=request.message,
            procedure=procedure,
            pending_tasks=tasks,
            status=AgentStatus.RUNNING,
        )
        self.logger.info("Created plan with %s tasks for %s", len(tasks), procedure.value)

        for task in list(state.pending_tasks):
            task.status = TaskStatus.IN_PROGRESS
            state.current_task = task
            result = self.tool_manager.execute_task(task, state, profile)
            task.result = result.data
            if result.error:
                task.error = result.error
                task.status = TaskStatus.FAILED
            else:
                task.status = TaskStatus.COMPLETED
                state.mark_task_completed(task)
                state.add_result(task.name, result.data)
            state.missing_information.extend(
                item for item in result.needs_user_input if item not in state.missing_information
            )
            state.pending_tasks = [pending for pending in state.pending_tasks if pending.id != task.id]

            decision = self.reasoner.decide(state, result)
            self.logger.info("Reasoner decision after %s: %s", task.name, decision.value)
            if decision in {ReasonerDecision.STOP, ReasonerDecision.REPLAN, ReasonerDecision.RETRY}:
                break

        state.status = AgentStatus.WAITING_FOR_USER if state.missing_information else AgentStatus.COMPLETED

        reply = self.brain.compose_reply(
            goal=state.goal,
            procedure=state.procedure.value,
            missing_information=state.missing_information,
            results=state.results,
            profile=profile,
            context=conversation,
        )

        self.memory.add_chat(session_id, request.user_id, "agent", reply, {"procedure": procedure.value})
        self.memory.update_profile(request.user_id, profile)
        self.memory.save_session(session_id, request.user_id, state.model_dump(mode="json"))

        return ChatResponse(
            session_id=session_id,
            message=reply,
            procedure=procedure,
            status=state.status,
            tasks=state.completed_tasks + state.pending_tasks,
            missing_information=state.missing_information,
            results=state.results,
        )


def print_banner() -> None:
    print(BORDER)
    print("Universal Bureaucracy Agent")
    print(BORDER)
    print()


def read_citizen_request() -> str:
    if len(sys.argv) > 1:
        return " ".join(sys.argv[1:]).strip()
    if sys.stdin.isatty():
        return input("Citizen : ").strip()
    request = sys.stdin.read().strip()
    return request or DEFAULT_REQUEST


def main() -> None:
    print_banner()
    citizen_request = read_citizen_request()
    agent = UniversalBureaucracyAgent()
    response = agent.handle_message(ChatRequest(message=citizen_request, user_id=f"console-{uuid4()}"))
    print(f"Citizen : {citizen_request}")
    print()
    print(f"Agent   : {response.message}")


if __name__ == "__main__":
    main()
