"""Static model whitelist for Milestone 1."""

from __future__ import annotations

# Temporary: added for LibreChat compatibility; will tighten later.
ALLOWED_MODELS = {
    "gpt-4o-mini",
    "gpt-4o",
    "gpt-4.1-mini",
    "gpt-4.1",
    "gpt-5.2",
}


def is_model_allowed(model: str) -> bool:
    """Return True when a requested model is in the static allow-list."""

    return model in ALLOWED_MODELS
