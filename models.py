from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ProcedureType(str, Enum):
    PASSPORT = "passport"
    DRIVING_LICENSE = "driving_license"
    PAN = "pan"
    AADHAAR = "aadhaar"
    BIRTH_CERTIFICATE = "birth_certificate"
    INCOME_CERTIFICATE = "income_certificate"
    COMMUNITY_CERTIFICATE = "community_certificate"
    PENSION = "pension"
    PROPERTY_REGISTRATION = "property_registration"
    GOVERNMENT_SCHEME = "government_scheme"
    UNKNOWN = "unknown"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class AgentStatus(str, Enum):
    IDLE = "idle"
    PLANNING = "planning"
    RUNNING = "running"
    WAITING_FOR_USER = "waiting_for_user"
    COMPLETED = "completed"
    ERROR = "error"


class ReasonerDecision(str, Enum):
    CONTINUE = "continue"
    RETRY = "retry"
    STOP = "stop"
    REPLAN = "replan"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None
    user_id: str = "demo-user"
    profile: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    session_id: str
    message: str
    procedure: ProcedureType
    status: AgentStatus
    tasks: list["TaskItem"] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    results: dict[str, Any] = Field(default_factory=dict)


class EligibilityRequest(BaseModel):
    procedure: ProcedureType
    country: str | None = None
    age: int | None = None
    profile: dict[str, Any] = Field(default_factory=dict)
    documents: list[str] = Field(default_factory=list)


class EligibilityResponse(BaseModel):
    procedure: ProcedureType
    eligible: bool
    missing_information: list[str] = Field(default_factory=list)
    missing_documents: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str
    max_results: int = Field(default=5, ge=1, le=10)


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str = ""


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult] = Field(default_factory=list)
    source: str = "duckduckgo"
    error: str | None = None


class PdfRequest(BaseModel):
    title: str
    content: dict[str, Any] = Field(default_factory=dict)
    filename: str | None = None


class PdfResponse(BaseModel):
    path: str
    filename: str
    title: str


class RagRequest(BaseModel):
    question: str
    collection_name: str = "bureaucracy_docs"
    top_k: int = Field(default=4, ge=1, le=8)


class RagResponse(BaseModel):
    answer: str
    chunks: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    error: str | None = None


class UploadResponse(BaseModel):
    filename: str
    saved_path: str
    extracted_text: str | None = None
    error: str | None = None


class FormRequest(BaseModel):
    procedure: ProcedureType
    profile: dict[str, Any] = Field(default_factory=dict)


class FormField(BaseModel):
    name: str
    label: str
    required: bool = True
    value: Any = None
    field_type: str = "text"


class FormResponse(BaseModel):
    procedure: ProcedureType
    title: str
    fields: list[FormField]


class TaskItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str
    tool_name: str | None = None
    status: TaskStatus = TaskStatus.PENDING
    result: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class ToolResult(BaseModel):
    tool_name: str
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    needs_user_input: list[str] = Field(default_factory=list)


class ConversationMessage(BaseModel):
    role: str
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UserProfile(BaseModel):
    user_id: str = "demo-user"
    full_name: str | None = None
    country: str | None = None
    state: str | None = None
    district: str | None = None
    age: int | None = None
    phone: str | None = None
    email: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)
