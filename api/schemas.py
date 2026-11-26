
from pydantic import BaseModel, Field
from typing import Optional


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=5000
    )

    thread_id: Optional[str] = Field(
        default=None,
        max_length=128
    )


class ChatResponse(BaseModel):
    success: bool
    thread_id: str
    response: str


class HealthResponse(BaseModel):
    status: str
    agent_ready: bool
