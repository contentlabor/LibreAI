"""Static model whitelist for Milestone 1."""

from __future__ import annotations

ALLOWED_MODELS = {"gpt-4o-mini"}


def is_model_allowed(model: str) -> bool:
    """Return True when a requested model is in the static allow-list."""

    return model in ALLOWED_MODELS
