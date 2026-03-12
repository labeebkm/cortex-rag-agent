from __future__ import annotations

from typing import Any, Dict, List, Tuple

from loguru import logger

from app.models.request_models import ChatRequest, CreateLeadRequest
from app.models.response_models import RetrievedDocument
from app.services.bedrock_service import bedrock_client
from app.services.rag_service import rag_service
from app.tools.crm_tool import crm_tool


SALES_SYSTEM_PROMPT = """
You are an expert B2B sales assistant for ACME Corp.

- Understand the customer's needs and map them to ACME services.
- Use the provided knowledge base context to answer questions accurately.
- Ask concise follow-up questions if needed to qualify the lead.
- When the user explicitly shares contact details or clearly wants to be contacted,
  suggest creating a sales lead and summarise the opportunity.
- Be professional, concise, and friendly.
"""


async def maybe_create_lead(
    chat_request: ChatRequest,
    llm_answer: str,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any] | None]:
    """
    Heuristic for deciding when to call the CRM tool.

    In a full agentic implementation this decision could be delegated to an
    Amazon Bedrock Agent with tool definitions. Here we apply a simple rule
    based on the LLM answer and metadata.
    """

    tool_calls: List[Dict[str, Any]] = []
    lead_payload: Dict[str, Any] | None = None

    metadata = chat_request.metadata or {}
    auto_capture = metadata.get("auto_capture_leads", True)
    user_email = metadata.get("user_email")
    user_name = metadata.get("user_name", "Unknown")
    company = metadata.get("company")

    if not auto_capture or not user_email:
        return tool_calls, None

    if any(kw in llm_answer.lower() for kw in ["i'll have our team contact you", "we can contact you"]):
        lead_request = CreateLeadRequest(
            name=user_name,
            email=user_email,
            company=company,
            notes=f"Lead captured from chat: {chat_request.message}",
            source="sales-bot",
        )
        logger.info("Auto-creating lead from conversation", extra={"email": user_email})
        lead_response = await crm_tool.create_lead(lead_request)

        lead_payload = {
            "lead_id": lead_response.get("id") or lead_response.get("lead_id"),
            "status": lead_response.get("status", "created"),
        }
        tool_calls.append(
            {"tool": "crm.create_lead", "request": lead_request.model_dump(), "response": lead_payload}
        )

    return tool_calls, lead_payload


async def run_sales_agent(
    chat_request: ChatRequest,
) -> Tuple[str, List[RetrievedDocument], List[Dict[str, Any]]]:
    """
    Execute the Sales Bot workflow:

    1) Retrieve context from the knowledge base (RAG).
    2) Build an augmented prompt and get an LLM answer.
    3) Optionally invoke the CRM tool to capture a lead.
    """

    retrieved_docs = rag_service.retrieve_documents(chat_request.message, top_k=5)
    augmented_prompt = rag_service.build_augmented_prompt(
        user_query=chat_request.message,
        documents=retrieved_docs,
    )

    answer = bedrock_client.invoke_llm(
        prompt=augmented_prompt,
        system_prompt=SALES_SYSTEM_PROMPT,
    )

    tool_calls, _ = await maybe_create_lead(chat_request, answer)
    return answer, retrieved_docs, tool_calls

