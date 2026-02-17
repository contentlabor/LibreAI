"""OpenAI provider adapter with async httpx + SSE passthrough."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

import httpx

from app.config import settings


class ProviderError(Exception):
    """Structured upstream/provider error for API-layer mapping."""

    def __init__(self, *, status_code: int, message: str, error_type: str, code: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.error_type = error_type
        self.code = code


class OpenAIProvider:
    """OpenAI chat completions provider implementation."""

    def __init__(self) -> None:
        self._timeout = httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)

    @property
    def _base_url(self) -> str:
        return settings.effective_openai_base_url

    @property
    def _headers(self) -> dict[str, str]:
        if not settings.openai_api_key.strip():
            raise ProviderError(
                status_code=401,
                message="OPENAI_API_KEY is not configured",
                error_type="authentication_error",
                code="invalid_api_key",
            )
        return {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }

    def _map_error(self, *, status_code: int, message: str, code: str | None, error_type: str | None) -> ProviderError:
        normalized_code = code or "provider_error"
        normalized_type = error_type or "api_error"
        normalized_message = message or "Provider request failed"

        if status_code == 401:
            return ProviderError(
                status_code=401,
                message=normalized_message,
                error_type="authentication_error",
                code="invalid_api_key",
            )
        if status_code == 429:
            return ProviderError(
                status_code=429,
                message=normalized_message,
                error_type="rate_limit_error",
                code="rate_limit_exceeded",
            )
        if status_code >= 500:
            return ProviderError(
                status_code=502,
                message=normalized_message,
                error_type="api_error",
                code="upstream_service_unavailable",
            )

        return ProviderError(
            status_code=status_code,
            message=normalized_message,
            error_type=normalized_type,
            code=normalized_code,
        )

    async def _raise_for_error(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return

        message = "Provider request failed"
        code: str | None = None
        error_type: str | None = None
        try:
            await response.aread()
            payload = response.json()
            error_obj = payload.get("error", {}) if isinstance(payload, dict) else {}
            message = error_obj.get("message", response.text or message)
            code = error_obj.get("code")
            error_type = error_obj.get("type")
        except (ValueError, json.JSONDecodeError):
            try:
                message = response.text or message
            except Exception:
                pass

        raise self._map_error(
            status_code=response.status_code,
            message=message,
            code=code,
            error_type=error_type,
        )

    async def chat_completions(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Send non-stream chat completions request and return upstream JSON."""

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=self._headers,
                    json=payload,
                )
                await self._raise_for_error(response)
                return response.json()
        except httpx.TimeoutException as exc:
            raise ProviderError(
                status_code=504,
                message="Upstream request timed out",
                error_type="timeout_error",
                code="upstream_timeout",
            ) from exc
        except httpx.RequestError as exc:
            raise ProviderError(
                status_code=502,
                message="Failed to reach upstream provider",
                error_type="api_error",
                code="upstream_connection_error",
            ) from exc

    async def stream_chat_completions(self, payload: dict[str, Any]) -> AsyncIterator[bytes]:
        """Yield raw upstream SSE bytes without transformation."""

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                async with client.stream(
                    "POST",
                    f"{self._base_url}/chat/completions",
                    headers=self._headers,
                    json=payload,
                ) as response:
                    await self._raise_for_error(response)
                    async for chunk in response.aiter_raw():
                        if chunk:
                            yield chunk
        except httpx.TimeoutException as exc:
            raise ProviderError(
                status_code=504,
                message="Upstream request timed out",
                error_type="timeout_error",
                code="upstream_timeout",
            ) from exc
        except httpx.RequestError as exc:
            raise ProviderError(
                status_code=502,
                message="Failed to reach upstream provider",
                error_type="api_error",
                code="upstream_connection_error",
            ) from exc
