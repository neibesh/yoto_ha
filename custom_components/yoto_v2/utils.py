"""Utilities for Yoto v2 integration."""

from __future__ import annotations

import logging
import re

_LOGGER = logging.getLogger(__name__)


def split_media_id(text: str) -> tuple[str, str | None, str | None, int]:
    """Split media id: cardid+chapterid+trackid+seconds."""
    if text.count("-") > 1:
        _LOGGER.error("Switch Media ID format to use + as separator instead of -")
    parts = text.split("+")
    if len(parts) == 4:
        cardid, chapterid, trackid, time_str = parts
        time = int(time_str)
    elif len(parts) == 3:
        cardid, chapterid, trackid = parts
        time = 0
    elif len(parts) == 2:
        cardid, chapterid = parts
        trackid = None
        time = 0
    else:
        cardid = text
        chapterid = None
        trackid = None
        time = 0
    return cardid, chapterid, trackid, time


def parse_key(text: str) -> tuple[str, int] | None:
    """Parse 'alarms[0]' -> ('alarms', 0)."""
    match = re.match(r"(\w+)\[(\d+)\]", text)
    if match:
        return match.group(1), int(match.group(2))
    return None
