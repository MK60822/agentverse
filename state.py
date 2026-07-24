from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from models import AgentStatus, ProcedureType, TaskItem


class AgentState(BaseModel):
    """Mutable state for a single citizen session."""

    session_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = "demo-user"
    goal: str = ""
    procedure: ProcedureType = ProcedureType.UNKNOWN
    current_task: TaskItem | None = None
    completed_tasks: list[TaskItem] = Field(default_factory=list)
    pending_tasks: list[TaskItem] = Field(default_factory=list)
    current_tool: str | None = None
    status: AgentStatus = AgentStatus.IDLE
    results: dict[str, Any] = Field(default_factory=dict)
    missing_information: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def set_status(self, status: AgentStatus) -> None:
        self.status = status
        self.updated_at = datetime.utcnow()

    def add_result(self, key: str, value: Any) -> None:
        self.results[key] = value
        self.updated_at = datetime.utcnow()

    def mark_task_completed(self, task: TaskItem) -> None:
        self.completed_tasks.append(task)
        self.updated_at = datetime.utcnow()
