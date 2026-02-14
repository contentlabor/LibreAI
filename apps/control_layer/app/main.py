"""Minimal FastAPI bootstrap for the AI Control Layer."""

from fastapi import FastAPI

app = FastAPI(title="AI Control Layer")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/models")
def list_models() -> list[dict[str, str]]:
    return [{"id": "gpt-4o-mini", "object": "model"}]
