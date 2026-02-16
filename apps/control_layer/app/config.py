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

    @property
    def effective_openai_base_url(self) -> str:
        """Return active provider base URL, including CF AI Gateway prep switch."""

        if self.use_cf_ai_gateway and self.cf_gateway_base_url.strip():
            return self.cf_gateway_base_url.rstrip("/")
        return self.openai_base_url.rstrip("/")


settings = Settings()
