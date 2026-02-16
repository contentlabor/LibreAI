"""Append-only audit event writer for chat completions."""

from __future__ import annotations

from pymongo import MongoClient


class AuditService:
    """Writes audit documents to MongoDB without updates."""

    def __init__(self, mongo_uri: str, db_name: str) -> None:
        self._client = MongoClient(mongo_uri)
        self._collection = self._client[db_name]["audit_events"]

    def write_event(self, event: dict) -> None:
        """Insert a new immutable audit event document."""

        self._collection.insert_one(event)
