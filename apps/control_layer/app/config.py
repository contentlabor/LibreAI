"""Runtime configuration for the control layer."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool = False) -> bool:
    """Parse boolean environment variables with sensible defaults."""

    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _is_placeholder_metadata(value: str) -> bool:
    """Return True when tenant metadata looks missing/non-production."""

    normalized = value.strip().lower()
    return normalized in {
        "",
        "local",
        "local-dev",
        "unknown",
        "unset",
        "none",
        "null",
        "n/a",
    }


@dataclass(frozen=True)
class Settings:
    """Configuration loaded from environment variables."""

    mongo_uri: str = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
    mongo_db_name: str = os.getenv("MONGO_DB_NAME", "ai_control_layer")
    max_input_chars: int = int(os.getenv("MAX_INPUT_CHARS", "4000"))
    max_messages: int = int(os.getenv("MAX_MESSAGES", "20"))
    max_output_tokens: int = int(os.getenv("MAX_OUTPUT_TOKENS", "512"))
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    use_cf_ai_gateway: bool = _env_bool("USE_CF_AI_GATEWAY", False)
    cf_gateway_base_url: str = os.getenv("CF_GATEWAY_BASE_URL", "")
    tenant_id: str = os.getenv("TENANT_ID", "local")
    instance_id: str = os.getenv("INSTANCE_ID", "local-dev")
    deployment_env: str = os.getenv("DEPLOYMENT_ENV", os.getenv("ENV", "local"))
    require_tenant_metadata: bool = os.getenv("REQUIRE_TENANT_METADATA", "false").lower() == "true"

    @property
    def effective_openai_base_url(self) -> str:
        """Return active provider base URL, including CF AI Gateway prep switch."""

        if self.use_cf_ai_gateway and self.cf_gateway_base_url.strip():
            return self.cf_gateway_base_url.rstrip("/")
        return self.openai_base_url.rstrip("/")


def validate_tenant_metadata(active_settings: Settings) -> None:
    """Hard-fail when strict tenant metadata mode is enabled but metadata is weak/missing."""

    if not active_settings.require_tenant_metadata:
        return

    invalid_fields: list[str] = []
    if _is_placeholder_metadata(active_settings.tenant_id):
        invalid_fields.append("TENANT_ID")
    if _is_placeholder_metadata(active_settings.instance_id):
        invalid_fields.append("INSTANCE_ID")

    if invalid_fields:
        raise RuntimeError(
            "Missing/placeholder tenant metadata while REQUIRE_TENANT_METADATA=true: "
            + ", ".join(invalid_fields)
        )


settings = Settings()
