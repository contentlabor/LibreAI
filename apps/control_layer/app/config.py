"""Runtime configuration for the control layer."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Configuration loaded from environment variables."""

    mongo_uri: str = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
    mongo_db_name: str = os.getenv("MONGO_DB_NAME", "ai_control_layer")
    max_input_chars: int = int(os.getenv("MAX_INPUT_CHARS", "4000"))
    max_messages: int = int(os.getenv("MAX_MESSAGES", "20"))
    max_output_tokens: int = int(os.getenv("MAX_OUTPUT_TOKENS", "512"))


settings = Settings()
