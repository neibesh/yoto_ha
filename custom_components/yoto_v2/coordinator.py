"""Coordinator for Yoto v2 integration."""

from __future__ import annotations

import asyncio
import logging
from datetime import time
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from yoto_api import AuthenticationError, YotoClient, YotoPlayer

from .const import CLIENT_ID, CONF_TOKEN, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type YotoConfigEntry = ConfigEntry[YotoCoordinator]


class YotoCoordinator(DataUpdateCoordinator[None]):
    """Manage YotoClient lifecycle and push updates to entities."""

    def __init__(self, hass: HomeAssistant, config_entry: YotoConfigEntry) -> None:
        """Initialize."""
        self.config_entry = config_entry
        self._session = aiohttp.ClientSession()
        self.client = YotoClient(CLIENT_ID, session=self._session)
        token = config_entry.data.get(CONF_TOKEN)
        if not token:
            raise ConfigEntryAuthFailed("No token configured")
        self.client.set_refresh_token(token)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )

    async def async_setup(self) -> None:
        """Connect MQTT and load library after first REST refresh."""
        try:
            await self.client.check_and_refresh_token()
            await self.client.refresh()
        except AuthenticationError as err:
            raise ConfigEntryAuthFailed from err

        if not self.client.players:
            raise ConfigEntryNotReady("No Yoto players found on this account")

        await self.client.connect_events(
            list(self.client.players),
            on_update=self._on_player_update,
            on_disconnect=self._on_mqtt_disconnect,
        )
        if not self.client.library:
            await self.client.update_library()

    @callback
    def _on_player_update(self, player: YotoPlayer) -> None:
        """MQTT pushed new data; schedule HA listener refresh on event loop."""
        self._schedule_card_detail_if_needed(player)
        self.hass.add_job(self.async_update_listeners)

    @callback
    def _on_mqtt_disconnect(self, err: BaseException | None) -> None:
        """MQTT dropped; request REST refresh to pick up offline state."""
        if err is not None:
            _LOGGER.warning("%s - MQTT disconnected: %s", DOMAIN, err)
        self.hass.add_job(self.async_request_refresh)

    def _schedule_card_detail_if_needed(self, player: YotoPlayer) -> None:
        """Fetch chapter metadata when playback references an unknown card."""
        event = player.last_event
        card_id = event.card_id
        chapter_key = event.chapter_key
        if not card_id or not chapter_key:
            return
        card = self.client.library.get(card_id)
        if card is None or not card.chapters:
            self.hass.create_task(self.async_update_card_detail(card_id))
            return
        if chapter_key not in card.chapters:
            self.hass.create_task(self.async_update_card_detail(card_id))

    async def _async_update_data(self) -> None:
        """Periodic REST refresh and status push for online players."""
        try:
            await self._persist_token_if_changed()
            await self.client.refresh()
            if not self.client.library:
                await self.client.update_library()
            await self._push_status_for_online_players()
        except AuthenticationError as err:
            _LOGGER.error("Authentication error: %s", err)
            raise ConfigEntryAuthFailed from err

    async def _push_status_for_online_players(self) -> None:
        """Request MQTT status per Yoto docs (data/status via command/status/request)."""
        if not self.client.is_mqtt_connected:
            return
        tasks = []
        for player in self.client.players.values():
            if player.status.is_online:
                tasks.append(self.client.request_status_push(player.id))
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for player_id, result in zip(
                [p.id for p in self.client.players.values() if p.status.is_online],
                results,
            ):
                if isinstance(result, BaseException):
                    _LOGGER.debug(
                        "%s - status push failed for %s: %s",
                        DOMAIN,
                        player_id,
                        result,
                    )

    async def _persist_token_if_changed(self) -> None:
        """Store rotated refresh token on the config entry."""
        await self.client.check_and_refresh_token()
        if self.client.token is None:
            return
        new_refresh = self.client.token.refresh_token
        if new_refresh and new_refresh != self.config_entry.data.get(CONF_TOKEN):
            new_data = dict(self.config_entry.data)
            new_data[CONF_TOKEN] = new_refresh
            _LOGGER.debug("Storing updated token")
            self.hass.config_entries.async_update_entry(self.config_entry, data=new_data)

    async def async_shutdown(self) -> None:
        """Close client and persist token."""
        await self._persist_token_if_changed()
        await self.client.close()
        await self._session.close()

    async def async_update_all(self) -> None:
        """Force refresh (service / manual)."""
        await self.async_request_refresh()

    async def async_update_library(self) -> None:
        """Refresh card library metadata."""
        await self.client.check_and_refresh_token()
        await self.client.update_library()

    async def async_update_card_detail(self, card_id: str) -> None:
        """Load chapters/tracks for a card."""
        _LOGGER.debug("%s - Updating card details for %s", DOMAIN, card_id)
        await self.client.check_and_refresh_token()
        await self.client.update_card_detail(card_id)
        self.async_update_listeners()

    async def async_pause_player(self, player_id: str) -> None:
        await self.client.check_and_refresh_token()
        await self.client.pause(player_id)

    async def async_resume_player(self, player_id: str) -> None:
        await self.client.check_and_refresh_token()
        await self.client.resume(player_id)

    async def async_stop_player(self, player_id: str) -> None:
        await self.client.check_and_refresh_token()
        await self.client.stop(player_id)

    async def async_play_card(
        self,
        player_id: str,
        card_id: str,
        *,
        seconds_in: int = 0,
        chapter_key: str | None = None,
        track_key: str | None = None,
    ) -> None:
        await self.client.check_and_refresh_token()
        await self.client.play_card(
            player_id,
            card_id,
            seconds_in=seconds_in,
            chapter_key=chapter_key,
            track_key=track_key,
        )

    async def async_seek(self, player_id: str, position: int) -> None:
        await self.client.check_and_refresh_token()
        await self.client.seek(player_id, position)

    async def async_next_track(self, player_id: str) -> None:
        await self.client.check_and_refresh_token()
        await self.client.next_track(player_id)

    async def async_previous_track(self, player_id: str) -> None:
        await self.client.check_and_refresh_token()
        await self.client.previous_track(player_id)

    async def async_set_volume(self, player_id: str, volume: float) -> None:
        volume_pct = int(round(volume * 100, 0))
        await self.client.check_and_refresh_token()
        await self.client.set_volume(player_id, volume_pct)

    async def async_set_sleep_timer(self, player_id: str, seconds: int) -> None:
        await self.client.check_and_refresh_token()
        await self.client.set_sleep_timer(player_id, int(seconds))

    async def async_set_time(self, player_id: str, key: str, value: time) -> None:
        await self.client.check_and_refresh_token()
        kwargs: dict[str, Any] = {}
        if key == "day_time":
            kwargs["day_time"] = value
        elif key == "night_time":
            kwargs["night_time"] = value
        await self.client.set_player_config(player_id, **kwargs)

    async def async_set_max_volume(self, player_id: str, key: str, value: int) -> None:
        await self.client.check_and_refresh_token()
        if key == "night_max_volume_limit":
            await self.client.set_player_config(
                player_id, night_max_volume_limit=int(value)
            )
        elif key == "day_max_volume_limit":
            await self.client.set_player_config(
                player_id, day_max_volume_limit=int(value)
            )

    async def async_set_brightness(
        self, player_id: str, key: str, value: int | str
    ) -> None:
        await self.client.check_and_refresh_token()
        if key in ("night_display_brightness", "config.night_display_brightness"):
            if value == "auto":
                await self.client.set_player_config(
                    player_id, night_display_brightness_auto=True
                )
            else:
                await self.client.set_player_config(
                    player_id, night_display_brightness=int(value)
                )
        elif key in ("day_display_brightness", "config.day_display_brightness"):
            if value == "auto":
                await self.client.set_player_config(
                    player_id, day_display_brightness_auto=True
                )
            else:
                await self.client.set_player_config(
                    player_id, day_display_brightness=int(value)
                )

    async def async_set_ambient_colour(
        self, player_id: str, key: str, colour: str
    ) -> None:
        await self.client.check_and_refresh_token()
        if key in ("day_ambient_colour", "config.day_ambient_colour"):
            await self.client.set_player_config(
                player_id, day_ambient_colour=colour
            )
        elif key in ("night_ambient_colour", "config.night_ambient_colour"):
            await self.client.set_player_config(
                player_id, night_ambient_colour=colour
            )

    async def async_set_alarm_enabled(
        self, player_id: str, index: int, enabled: bool
    ) -> None:
        await self.client.check_and_refresh_token()
        await self.client.set_alarm_enabled(player_id, index, enabled)
