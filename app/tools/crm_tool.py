from __future__ import annotations

from typing import Any, Dict

import httpx
from loguru import logger

from app.config import settings
from app.models.request_models import CreateLeadRequest


class CRMTool:
    """
    Simple wrapper around an external CRM API used by the Sales Bot.

    In production this would map precisely to your CRM vendor's API; here it
    exposes a clean, testable abstraction for the agent orchestration layer.
    """

    def __init__(self) -> None:
        self.base_url = settings.crm_api_base_url.rstrip("/")
        self.api_key = settings.crm_api_key

    async def create_lead(self, payload: CreateLeadRequest) -> Dict[str, Any]:
        """Create a lead in the CRM system."""

        url = f"{self.base_url}/leads"
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        logger.info("Creating CRM lead", extra={"url": url, "name": payload.name})

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, json=payload.model_dump(), headers=headers)
            response.raise_for_status()
            return response.json()


crm_tool = CRMTool()
