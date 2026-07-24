from typing import Any

from utils.logger import get_logger


class GovernmentAPITool:
    """Connector shell for future official government API integrations."""

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)

    def call(self, service_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("Government API connector invoked for %s", service_name)
        return {
            "service": service_name,
            "submitted": False,
            "message": "No official API credentials are configured for this service. Use generated forms and official links.",
            "payload_preview": payload,
        }
