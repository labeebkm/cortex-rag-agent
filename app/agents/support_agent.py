from __future__ import annotations

from typing import Any, Dict, List, Tuple

from loguru import logger

from app.models.request_models import ChatRequest, CreateTicketRequest
from app.models.response_models import RetrievedDocument
from app.services.bedrock_service import bedrock_client
from app.services.rag_service import rag_service
from app.tools.ticket_tool import ticket_tool


SUPPORT_SYSTEM_PROMPT = """
You are an expert technical support assistant for ACME Corp.

- Help customers troubleshoot issues with ACME products.
- Use the retrieved manuals and troubleshooting guides as your primary source.
- Provide clear, step-by-step instructions.
- If the issue appears complex or unresolved after initial troubleshooting,
  recommend opening a support ticket and summarise the problem clearly.
"""


async def maybe_create_ticket(
    chat_request: ChatRequest,
    llm_answer: str,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any] | None]:
    """
    Decide whether to open a support ticket using the external ticketing tool.
    """

    tool_calls: List[Dict[str, Any]] = []
    ticket_payload: Dict[str, Any] | None = None

    metadata = chat_request.metadata or {}
    auto_ticket = metadata.get("auto_create_ticket", True)
    user_email = metadata.get("user_email")
    user_name = metadata.get("user_name", "Unknown")
    product = metadata.get("product")

    if not auto_ticket or not user_email:
        return tool_calls, None

    if any(kw in llm_answer.lower() for kw in ["i'll create a ticket", "open a support ticket"]):
        ticket_request = CreateTicketRequest(
            customer_name=user_name,
            customer_email=user_email,
            subject=f"Chat support issue: {product or 'General'}",
            description=f"Customer issue from chat: {chat_request.message}\n\nAssistant summary:\n{llm_answer}",
            product=product,
            priority="medium",
        )
        logger.info(
            "Auto-creating support ticket from conversation",
            extra={"email": user_email},
        )
        ticket_response = await ticket_tool.create_ticket(ticket_request)

        ticket_payload = {
            "ticket_id": ticket_response.get("id") or ticket_response.get("ticket_id"),
            "status": ticket_response.get("status", "created"),
        }
        tool_calls.append(
            {
                "tool": "ticket.create_ticket",
                "request": ticket_request.model_dump(),
                "response": ticket_payload,
            }
        )

    return tool_calls, ticket_payload


async def run_support_agent(
    chat_request: ChatRequest,
) -> Tuple[str, List[RetrievedDocument], List[Dict[str, Any]]]:
    """
    Execute the Support Bot workflow:

    1) Retrieve context from the knowledge base (RAG).
    2) Build an augmented prompt and get an LLM answer.
    3) Optionally invoke the ticketing tool to open a ticket.
    """

    retrieved_docs = rag_service.retrieve_documents(chat_request.message, top_k=5)
    augmented_prompt = rag_service.build_augmented_prompt(
        user_query=chat_request.message,
        documents=retrieved_docs,
    )

    answer = bedrock_client.invoke_llm(
        prompt=augmented_prompt,
        system_prompt=SUPPORT_SYSTEM_PROMPT,
    )

    tool_calls, _ = await maybe_create_ticket(chat_request, answer)
    return answer, retrieved_docs, tool_calls

