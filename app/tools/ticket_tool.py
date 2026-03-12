from __future__ import annotations

from typing import Any, Dict

import httpx
from loguru import logger

from app.config import settings
from app.models.request_models import CreateTicketRequest


class TicketTool:
    """
    Wrapper around an external support ticketing API used by the Support Bot.

    This abstraction keeps HTTP details away from the agent orchestration logic.
    """

    def __init__(self) -> None:
        self.base_url = settings.ticket_api_base_url.rstrip("/")
        self.api_key = settings.ticket_api_key

    async def create_ticket(self, payload: CreateTicketRequest) -> Dict[str, Any]:
        """Create a support ticket in the external system."""

        url = f"{self.base_url}/tickets"
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        logger.info(
            "Creating support ticket",
            extra={"url": url, "subject": payload.subject},
        )

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, json=payload.model_dump(), headers=headers)
            response.raise_for_status()
            return response.json()


ticket_tool = TicketTool()
