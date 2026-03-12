from __future__ import annotations

from fastapi import APIRouter, HTTPException
from loguru import logger

from app.models.request_models import ChatRequest
from app.models.response_models import ChatResponse
from app.services.agent_service import agent_service


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat_endpoint(body: ChatRequest) -> ChatResponse:
    """
    Unified chat endpoint for both Sales and Support bots.

    The caller specifies which bot to use via `bot_type`. The agent service
    handles RAG retrieval, LLM invocation, and optional tool calls.
    """

    try:
        answer, retrieved_docs, tool_calls = await agent_service.handle_chat(body)
    except Exception as exc:
        logger.exception("Error processing chat request")
        raise HTTPException(status_code=500, detail=str(exc))

    return ChatResponse(
        answer=answer,
        bot_type=body.bot_type.value,
        session_id=body.session_id,
        retrieved_documents=retrieved_docs,
        tool_calls=tool_calls,
    )

