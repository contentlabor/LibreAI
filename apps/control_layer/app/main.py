"""Minimal FastAPI bootstrap for the AI Control Layer."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import ValidationError

from app.config import settings, validate_tenant_metadata
from app.core.whitelist import ALLOWED_MODELS, is_model_allowed
from app.models.schemas import (
    ChatCompletionRequest,
)
from app.providers.openai_provider import OpenAIProvider, ProviderError
from app.services.audit_service import AuditService

app = FastAPI(title="AI Control Layer")
audit_service = AuditService(settings.mongo_uri, settings.mongo_db_name)
openai_provider = OpenAIProvider()


@app.on_event("startup")
def startup_validate_settings() -> None:
    """Validate required tenant metadata in strict mode during service startup."""

    validate_tenant_metadata(settings)


def _estimated_tokens(char_count: int) -> int:
    """Very rough token estimate for Milestone 1 telemetry."""

    return max(1, char_count // 4) if char_count > 0 else 0


def build_cost_telemetry(
    active_settings: Any,
    request: Any,
    provider_name: str | None,
    stream: bool,
    estimates: dict[str, Any],
    duration_ms: int | None,
    effective_base_url: str | None,
) -> dict[str, Any]:
    """Build canonical cost telemetry object for audit events (V1-Lite)."""

    request_model: str = "unknown"
    request_max_tokens: int | None = None
    if isinstance(request, dict):
        raw_model = request.get("model")
        if isinstance(raw_model, str) and raw_model.strip():
            request_model = raw_model
        raw_max_tokens = request.get("max_tokens")
        if isinstance(raw_max_tokens, int):
            request_max_tokens = raw_max_tokens
    else:
        raw_model = getattr(request, "model", None)
        if isinstance(raw_model, str) and raw_model.strip():
            request_model = raw_model
        raw_max_tokens = getattr(request, "max_tokens", None)
        if isinstance(raw_max_tokens, int):
            request_max_tokens = raw_max_tokens

    est_input = estimates.get("estimated_input_tokens")
    est_output = estimates.get("estimated_output_tokens")
    normalized_provider = provider_name.strip().lower() if isinstance(provider_name, str) and provider_name.strip() else "unknown"
    normalized_base_url = effective_base_url.strip() if isinstance(effective_base_url, str) and effective_base_url.strip() else None

    return {
        "model": request_model,
        "provider": normalized_provider,
        "stream": bool(stream),
        "estimated_input_tokens": est_input if isinstance(est_input, int) else None,
        "estimated_output_tokens": est_output if isinstance(est_output, int) else None,
        "request_max_tokens": request_max_tokens,
        "duration_ms": duration_ms if isinstance(duration_ms, int) else None,
        "cf_gateway_used": bool(getattr(active_settings, "use_cf_ai_gateway", False)),
        "effective_base_url": normalized_base_url,
    }


def _error_response(
    message: str,
    code: str,
    status_code: int,
    param: str | None = None,
    error_type: str = "invalid_request_error",
) -> JSONResponse:
    """Return OpenAI-compatible error payload."""

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "message": message,
                "type": error_type,
                "param": param,
                "code": code,
            }
        },
    )


def _provider_error_response(error: ProviderError) -> JSONResponse:
    """Map provider adapter failures to OpenAI-style error payload."""

    return _error_response(
        message=error.message,
        code=error.code,
        status_code=error.status_code,
        error_type=error.error_type,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/models")
def list_models() -> dict[str, Any]:
    return {
        "object": "list",
        "data": [
            {"id": model_id, "object": "model", "owned_by": "openai"}
            for model_id in sorted(ALLOWED_MODELS)
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(payload: dict[str, Any]):
    start = time.perf_counter()
    request_model = payload.get("model") if isinstance(payload, dict) else None
    request_messages = payload.get("messages") if isinstance(payload, dict) else []
    requested_max_tokens = payload.get("max_tokens") if isinstance(payload, dict) else None
    request_stream = bool(payload.get("stream")) if isinstance(payload, dict) else False
    request_input_chars = (
        sum(len(str(message.get("content", ""))) for message in request_messages if isinstance(message, dict))
        if isinstance(request_messages, list)
        else 0
    )

    def write_audit(
        *,
        event_type: str,
        status: str,
        response_output_chars: int,
        estimated_output_tokens: int,
        error_code: str | None = None,
        error_message: str | None = None,
        audit_request: Any | None = None,
    ) -> None:
        duration_ms = int((time.perf_counter() - start) * 1000)
        estimated_input_tokens = _estimated_tokens(request_input_chars)
        request_for_telemetry = audit_request if audit_request is not None else payload
        cost_telemetry = build_cost_telemetry(
            active_settings=settings,
            request=request_for_telemetry,
            provider_name="openai",
            stream=request_stream,
            estimates={
                "estimated_input_tokens": estimated_input_tokens,
                "estimated_output_tokens": estimated_output_tokens,
            },
            duration_ms=duration_ms,
            effective_base_url=settings.effective_openai_base_url,
        )
        event = {
            "event_type": event_type,
            "ts": datetime.now(UTC).isoformat(),
            "audit_schema_version": 1,
            "tenant_id": settings.tenant_id,
            "instance_id": settings.instance_id,
            "deployment_env": settings.deployment_env,
            "model": request_model,
            "request_message_count": len(request_messages) if isinstance(request_messages, list) else 0,
            "request_input_chars": request_input_chars,
            "stream": request_stream,
            "requested_max_tokens": requested_max_tokens,
            "response_output_chars": response_output_chars,
            "estimated_input_tokens": estimated_input_tokens,
            "estimated_output_tokens": estimated_output_tokens,
            "duration_ms": duration_ms,
            "cost_telemetry": cost_telemetry,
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
            event_type="chat_completion_error",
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
    request_stream = request.stream

    if not is_model_allowed(request.model):
        error_message = f"Model '{request.model}' is not allowed"
        write_audit(
            event_type="chat_completion_guardrail_fail",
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
            event_type="chat_completion_guardrail_fail",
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
            event_type="chat_completion_guardrail_fail",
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
            event_type="chat_completion_guardrail_fail",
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

    if request.stream:
        try:
            stream_iterator = openai_provider.stream_chat_completions(payload)
            first_chunk = await anext(stream_iterator)
            streamed_bytes = len(first_chunk)
        except StopAsyncIteration:
            stream_iterator = None
            first_chunk = b""
            streamed_bytes = 0
        except ProviderError as exc:
            write_audit(
                event_type="chat_completion_error",
                status="error",
                response_output_chars=0,
                estimated_output_tokens=0,
                error_code=exc.code,
                error_message=exc.message,
            )
            return _provider_error_response(exc)

        async def sse_passthrough():
            nonlocal streamed_bytes
            stream_status = "ok"
            stream_error_code: str | None = None
            stream_error_message: str | None = None
            try:
                if first_chunk:
                    yield first_chunk
                if stream_iterator is not None:
                    async for chunk in stream_iterator:
                        streamed_bytes += len(chunk)
                        yield chunk
            except ProviderError as exc:
                stream_status = "error"
                stream_error_code = exc.code
                stream_error_message = exc.message
                raise
            finally:
                write_audit(
                    event_type="chat_completion_stream_close",
                    status=stream_status,
                    response_output_chars=streamed_bytes,
                    estimated_output_tokens=_estimated_tokens(streamed_bytes),
                    error_code=stream_error_code,
                    error_message=stream_error_message,
                )

        return StreamingResponse(
            sse_passthrough(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    try:
        upstream_response = await openai_provider.chat_completions(payload)
    except ProviderError as exc:
        write_audit(
            event_type="chat_completion_error",
            status="error",
            response_output_chars=0,
            estimated_output_tokens=0,
            error_code=exc.code,
            error_message=exc.message,
        )
        return _provider_error_response(exc)

    usage_obj = upstream_response.get("usage") if isinstance(upstream_response, dict) else None
    completion_tokens = usage_obj.get("completion_tokens") if isinstance(usage_obj, dict) else None
    if isinstance(completion_tokens, int):
        output_tokens = max(0, completion_tokens)
        output_chars = output_tokens * 4
    else:
        content_parts: list[str] = []
        choices = upstream_response.get("choices", []) if isinstance(upstream_response, dict) else []
        if isinstance(choices, list):
            for choice in choices:
                if not isinstance(choice, dict):
                    continue
                message = choice.get("message")
                if isinstance(message, dict):
                    content = message.get("content")
                    if isinstance(content, str):
                        content_parts.append(content)
        output_chars = len("".join(content_parts))
        output_tokens = _estimated_tokens(output_chars)

    write_audit(
        event_type="chat_completion_success",
        status="ok",
        response_output_chars=output_chars,
        estimated_output_tokens=output_tokens,
    )
    return JSONResponse(status_code=200, content=upstream_response)
