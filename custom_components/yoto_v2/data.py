"""Map YotoPlayer 3.x layers to Home Assistant entity state."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.media_player import MediaPlayerState
from yoto_api import PlaybackStatus, YotoPlayer
from yoto_api.models.status import DayMode


def status_value(player: YotoPlayer, name: str) -> Any:
    """Read a PlayerStatus field."""
    return getattr(player.status, name, None)


def config_value(player: YotoPlayer, name: str) -> Any:
    """Read a PlayerConfig field."""
    return getattr(player.info.config, name, None)


def event_value(player: YotoPlayer, name: str) -> Any:
    """Read a PlaybackEvent field."""
    return getattr(player.last_event, name, None)


def last_updated_at(player: YotoPlayer) -> datetime | None:
    """Best timestamp for when player telemetry last changed."""
    return player.status.updated_at or player.status_refreshed_at


def is_day_mode(player: YotoPlayer) -> bool:
    """True when player reports day mode."""
    return player.status.day_mode == DayMode.DAY


def is_night_light_on(player: YotoPlayer) -> bool:
    """True when night light is not off."""
    mode = player.status.nightlight_mode
    return mode is not None and mode != "off"


def media_player_state(player: YotoPlayer) -> MediaPlayerState:
    """Map playback + online state to MediaPlayerState."""
    event = player.last_event
    if event.playback_status == PlaybackStatus.PAUSED:
        return MediaPlayerState.PAUSED
    if event.playback_status == PlaybackStatus.PLAYING:
        return MediaPlayerState.PLAYING
    if event.playback_status == PlaybackStatus.STOPPED:
        return MediaPlayerState.IDLE
    if player.status.is_online is False:
        return MediaPlayerState.OFF
    if player.status.is_online:
        return MediaPlayerState.ON
    return MediaPlayerState.IDLE


def volume_level(player: YotoPlayer) -> float | None:
    """HA media_player volume_level 0.0–1.0."""
    return player.last_event.volume_percentage
