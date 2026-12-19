"""Unit tests for Telegram bot validation, admin ACL, and rate limiting."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "telegram-bot"))

from bot import UserRateLimiter, parse_admin_ids, validate_player_uid  # noqa: E402


def test_telegram_uid_validation():
    assert validate_player_uid("1633864660") is True
    assert validate_player_uid("12345") is False
    assert validate_player_uid("abc123456") is False


def test_telegram_admin_id_parsing():
    assert parse_admin_ids("12345, 67890, invalid") == {12345, 67890}
    assert parse_admin_ids("") == set()


def test_telegram_rate_limiter():
    limiter = UserRateLimiter(max_requests=2, window_sec=60)
    assert limiter.allow(42) is True
    assert limiter.allow(42) is True
    assert limiter.allow(42) is False
    assert limiter.allow(99) is True
