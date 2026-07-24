from typing import Any

from database.database import Database
from models import ConversationMessage, UserProfile


class Memory:
    """Coordinates conversation, session, profile, and long-term memory."""

    def __init__(self, database: Database | None = None) -> None:
        self.database = database or Database()

    def add_chat(
        self,
        session_id: str,
        user_id: str,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.database.add_message(session_id, user_id, role, content, metadata)

    def get_conversation(self, session_id: str, limit: int = 30) -> list[ConversationMessage]:
        rows = self.database.get_messages(session_id, limit)
        return [ConversationMessage(role=row["role"], content=row["content"]) for row in rows]

    def get_history(self, user_id: str = "demo-user") -> list[dict[str, Any]]:
        return self.database.list_sessions(user_id=user_id)

    def save_profile(self, profile: UserProfile) -> None:
        self.database.save_profile(profile.user_id, profile.model_dump())

    def update_profile(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        profile = self.database.get_profile(user_id)
        profile.update({key: value for key, value in updates.items() if value is not None})
        self.database.save_profile(user_id, profile)
        return profile

    def get_profile(self, user_id: str) -> dict[str, Any]:
        return self.database.get_profile(user_id)

    def save_session(self, session_id: str, user_id: str, state: dict[str, Any]) -> None:
        self.database.save_session_state(session_id, user_id, state)

    def get_session(self, session_id: str) -> dict[str, Any]:
        return self.database.get_session_state(session_id)
