from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RetrievedDocument(BaseModel):
    """Represents a single knowledge document used in a RAG answer."""

    id: str
    title: Optional[str] = None
    source: Optional[str] = None
    score: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Response returned by the /chat endpoint."""

    answer: str = Field(..., description="LLM answer to the user.")
    bot_type: str = Field(..., description="Bot that handled the request.")
    session_id: Optional[str] = None
    retrieved_documents: List[RetrievedDocument] = Field(
        default_factory=list,
        description="Knowledge documents that supported the answer.",
    )
    tool_calls: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Any tools invoked as part of the agent workflow.",
    )


class UploadDocumentResponse(BaseModel):
    """Response when a document is uploaded."""

    document_key: str
    bucket: str
    knowledge_base_sync_started: bool


class LeadResponse(BaseModel):
    """Response from the CRM lead creation endpoint."""

    lead_id: str
    status: str
    raw: Dict[str, Any] | None = None


class TicketResponse(BaseModel):
    """Response from the support ticket creation endpoint."""

    ticket_id: str
    status: str
    raw: Dict[str, Any] | None = None

