"""Pydantic schemas for OpenAI-compatible chat completions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ContentPart(BaseModel):
    """Single content part in multimodal-compatible message format (V1 text-only)."""

    type: str
    text: str | None = None


class ChatMessage(BaseModel):
    """Single chat message in OpenAI-compatible format."""

    role: Literal["system", "user", "assistant", "tool"]
    content: str | list[ContentPart]

    @model_validator(mode="after")
    def validate_content_shape(self) -> "ChatMessage":
        """Ensure message content is non-empty for both string and parts formats."""

        if isinstance(self.content, str):
            if not self.content.strip():
                raise ValueError("content must be a non-empty string")
            return self

        if len(self.content) == 0:
            raise ValueError("content parts list must not be empty")
        return self


class ChatCompletionRequest(BaseModel):
    """Minimal request model for Milestone 1."""

    model: str
    messages: list[ChatMessage] = Field(min_length=1)
    stream: bool = False
    max_tokens: int | None = Field(default=None, ge=1)


class Usage(BaseModel):
    """OpenAI-compatible usage block."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ResponseMessage(BaseModel):
    """Assistant message in chat completion response."""

    role: Literal["assistant"] = "assistant"
    content: str


class Choice(BaseModel):
    """Single response choice."""

    index: int = 0
    message: ResponseMessage
    finish_reason: Literal["stop"] = "stop"


class ChatCompletionResponse(BaseModel):
    """OpenAI-compatible non-stream chat completion response."""

    id: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int
    model: str
    choices: list[Choice]
    usage: Usage
