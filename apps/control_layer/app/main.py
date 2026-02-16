"""Minimal FastAPI bootstrap for the AI Control Layer."""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.config import settings
from app.core.whitelist import ALLOWED_MODELS, is_model_allowed
from app.models.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    Choice,
    ResponseMessage,
    Usage,
)
from app.services.audit_service import AuditService

app = FastAPI(title="AI Control Layer")
audit_service = AuditService(settings.mongo_uri, settings.mongo_db_name)


def _estimated_tokens(char_count: int) -> int:
    """Very rough token estimate for Milestone 1 telemetry."""

    return max(1, char_count // 4) if char_count > 0 else 0


def _error_response(message: str, code: str, status_code: int, param: str | None = None) -> JSONResponse:
    """Return OpenAI-compatible error payload."""

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "message": message,
                "type": "invalid_request_error",
                "param": param,
                "code": code,
            }
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/models")
def list_models() -> list[dict[str, str]]:
    return [{"id": model_id, "object": "model"} for model_id in sorted(ALLOWED_MODELS)]


@app.post("/v1/chat/completions")
def chat_completions(payload: dict) -> JSONResponse:
    start = time.perf_counter()
    request_model = payload.get("model") if isinstance(payload, dict) else None
    request_messages = payload.get("messages") if isinstance(payload, dict) else []
    requested_max_tokens = payload.get("max_tokens") if isinstance(payload, dict) else None
    request_input_chars = (
        sum(len(str(message.get("content", ""))) for message in request_messages if isinstance(message, dict))
        if isinstance(request_messages, list)
        else 0
    )

    def write_audit(
        *,
        status: str,
        response_output_chars: int,
        estimated_output_tokens: int,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> None:
        duration_ms = int((time.perf_counter() - start) * 1000)
        event = {
            "event_type": "chat_completion",
            "timestamp": datetime.now(UTC).isoformat(),
            "model": request_model,
            "request_message_count": len(request_messages) if isinstance(request_messages, list) else 0,
            "request_input_chars": request_input_chars,
            "requested_max_tokens": requested_max_tokens,
            "response_output_chars": response_output_chars,
            "estimated_input_tokens": _estimated_tokens(request_input_chars),
            "estimated_output_tokens": estimated_output_tokens,
            "duration_ms": duration_ms,
            "status": status,
            "error_code": error_code,
            "error_message": error_message,
        }
        audit_service.write_event(event)

    try:
        request = ChatCompletionRequest.model_validate(payload)
    except ValidationError as exc:
        error_message = "Invalid request payload"
        write_audit(
            status="error",
            response_output_chars=0,
            estimated_output_tokens=0,
            error_code="invalid_request",
            error_message=error_message,
        )
        return _error_response(
            message=f"{error_message}: {exc.errors()[0]['msg']}",
            code="invalid_request",
            status_code=400,
        )

    if request.stream:
        error_message = "stream=true is not supported in Milestone 1"
        write_audit(
            status="error",
            response_output_chars=0,
            estimated_output_tokens=0,
            error_code="stream_not_supported",
            error_message=error_message,
        )
        return _error_response(
            message=error_message,
            code="stream_not_supported",
            status_code=400,
            param="stream",
        )

    if not is_model_allowed(request.model):
        error_message = f"Model '{request.model}' is not allowed"
        write_audit(
            status="error",
            response_output_chars=0,
            estimated_output_tokens=0,
            error_code="model_not_allowed",
            error_message=error_message,
        )
        return _error_response(
            message=error_message,
            code="model_not_allowed",
            status_code=400,
            param="model",
        )

    input_chars = sum(len(message.content) for message in request.messages)
    if len(request.messages) > settings.max_messages:
        error_message = f"messages count exceeds MAX_MESSAGES ({settings.max_messages})"
        write_audit(
            status="error",
            response_output_chars=0,
            estimated_output_tokens=0,
            error_code="max_messages_exceeded",
            error_message=error_message,
        )
        return _error_response(
            message=error_message,
            code="max_messages_exceeded",
            status_code=400,
            param="messages",
        )

    if input_chars > settings.max_input_chars:
        error_message = f"input size exceeds MAX_INPUT_CHARS ({settings.max_input_chars})"
        write_audit(
            status="error",
            response_output_chars=0,
            estimated_output_tokens=0,
            error_code="max_input_chars_exceeded",
            error_message=error_message,
        )
        return _error_response(
            message=error_message,
            code="max_input_chars_exceeded",
            status_code=400,
            param="messages",
        )

    if request.max_tokens is not None and request.max_tokens > settings.max_output_tokens:
        error_message = f"max_tokens exceeds MAX_OUTPUT_TOKENS ({settings.max_output_tokens})"
        write_audit(
            status="error",
            response_output_chars=0,
            estimated_output_tokens=0,
            error_code="max_output_tokens_exceeded",
            error_message=error_message,
        )
        return _error_response(
            message=error_message,
            code="max_output_tokens_exceeded",
            status_code=400,
            param="max_tokens",
        )

    output_text = "This is a dummy response from the AI Control Layer."
    output_chars = len(output_text)
    output_tokens = _estimated_tokens(output_chars)
    usage = Usage(
        prompt_tokens=_estimated_tokens(input_chars),
        completion_tokens=output_tokens,
        total_tokens=_estimated_tokens(input_chars) + output_tokens,
    )
    response = ChatCompletionResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:24]}",
        created=int(time.time()),
        model=request.model,
        choices=[
            Choice(
                message=ResponseMessage(content=output_text),
            )
        ],
        usage=usage,
    )

    write_audit(
        status="ok",
        response_output_chars=output_chars,
        estimated_output_tokens=output_tokens,
    )
    return JSONResponse(status_code=200, content=response.model_dump())
