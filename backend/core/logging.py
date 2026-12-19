"""Structured logging and in-memory ring buffer for real-time activity streams."""

from __future__ import annotations

import json
import logging
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional


class ActivityRingBuffer:
    """Bounded in-memory buffer for recent structured system/activity logs."""

    def __init__(self, maxlen: int = 500) -> None:
        self._entries: Deque[Dict[str, Any]] = deque(maxlen=maxlen)

    def push(
        self,
        category: str,
        level: str,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "category": category,
            "level": level.lower(),
            "message": message,
            "context": context or {},
        }
        self._entries.append(entry)
        return entry

    def list_recent(self, limit: int = 100, category: Optional[str] = None) -> List[Dict[str, Any]]:
        items = list(self._entries)
        if category:
            items = [item for item in items if item["category"] == category]
        return list(reversed(items[-limit:]))

    def clear(self) -> None:
        self._entries.clear()


class JsonFormatter(logging.Formatter):
    """Minimal structured JSON log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=True)


def configure_logging(debug: bool = False) -> logging.Logger:
    """Configure root logger for structured output."""
    root = logging.getLogger("ff_nexus")
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        root.addHandler(handler)
    root.setLevel(logging.DEBUG if debug else logging.INFO)
    return root


from config import CONFIG

activity_buffer = ActivityRingBuffer(maxlen=CONFIG.ACTIVITY_BUFFER_MAXLEN)
logger = configure_logging(debug=CONFIG.DEBUG)
