from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field


class BotType(str, Enum):
    """Enumeration of supported bot types."""

    SALES = "sales"
    SUPPORT = "support"


class ChatRequest(BaseModel):
    """Incoming chat request body for the /chat endpoint."""

    bot_type: BotType = Field(..., description="Which bot to use: sales or support.")
    message: str = Field(..., description="User's message or question.")
    session_id: Optional[str] = Field(
        default=None,
        description="Optional session identifier for conversational context.",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None, description="Optional metadata such as user id, channel, etc."
    )


class UploadDocumentRequest(BaseModel):
    """Metadata accompanying uploaded documents."""

    source: str = Field(
        default="manual-upload", description="Logical source of the document."
    )
    product_line: Optional[str] = Field(
        default=None, description="Optional product line or category tag."
    )


class CreateLeadRequest(BaseModel):
    """Lead payload accepted by the CRM tool."""

    name: str
    email: str
    company: Optional[str] = None
    phone: Optional[str] = None
    notes: Optional[str] = None
    source: str = Field(default="chatbot")


class CreateTicketRequest(BaseModel):
    """Support ticket payload accepted by the ticketing tool."""

    customer_name: str
    customer_email: str
    subject: str
    description: str
    priority: str = Field(default="medium")
    product: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

