from __future__ import annotations

from typing import List, Dict, Tuple

from loguru import logger

from app.agents.sales_agent import run_sales_agent
from app.agents.support_agent import run_support_agent
from app.models.request_models import BotType, ChatRequest
from app.models.response_models import RetrievedDocument


class AgentService:
    """
    High-level orchestration service for routing chat requests to the appropriate
    bot agent and consolidating responses, tools, and retrieved documents.

    This layer is where you would integrate Amazon Bedrock Agents if you prefer
    to author the tool orchestration logic on the AWS side instead of in Python.
    """

    async def handle_chat(
        self,
        chat_request: ChatRequest,
    ) -> Tuple[str, List[RetrievedDocument], List[Dict[str, object]]]:
        """Route chat to the correct bot and execute its workflow."""

        logger.info(
            "Handling chat request",
            extra={"bot_type": chat_request.bot_type, "session_id": chat_request.session_id},
        )

        if chat_request.bot_type == BotType.SALES:
            return await run_sales_agent(chat_request)
        if chat_request.bot_type == BotType.SUPPORT:
            return await run_support_agent(chat_request)

        raise ValueError(f"Unsupported bot type: {chat_request.bot_type}")


agent_service = AgentService()

