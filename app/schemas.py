from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ConversationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str = Field(
        min_length=1,
        max_length=100
    )


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    status: str
    created_at: datetime


class MessageCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(
        min_length=1,
        max_length=2000
    )


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: str
    content: str
    intent: str | None = None
    created_at: datetime


class ChatResponse(BaseModel):
    customer_message: MessageResponse
    assistant_message: MessageResponse


class AIResponse(BaseModel):

    intent: Literal[
        "order_status",
        "refund_request",
        "payment_issue",
        "cancellation",
        "technical_issue",
        "general_support"
    ]

    reply: str = Field(
        min_length=1,
        max_length=2000
    )

