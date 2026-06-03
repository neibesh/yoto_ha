"""Yoto v2 integration."""

from __future__ import annotations

import logging

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.helpers.typing import ConfigType
from yoto_api import AuthenticationError

from .const import CONF_TOKEN, DOMAIN
from .coordinator import YotoConfigEntry, YotoCoordinator
from .media_source import YotoMediaSource
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.MEDIA_PLAYER,
    Platform.TIME,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SWITCH,
]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Yoto v2 component."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, config_entry: YotoConfigEntry) -> bool:
    """Set up Yoto v2 from a config entry."""
    coordinator = YotoCoordinator(hass, config_entry)
    try:
        await coordinator.async_config_entry_first_refresh()
        await coordinator.async_setup()
    except AuthenticationError as err:
        _LOGGER.error("Authentication error: %s", err)
        raise ConfigEntryAuthFailed from err
    except ConfigEntryNotReady as err:
        await coordinator.async_shutdown()
        raise ConfigEntryNotReady(str(err) or "Yoto setup not ready") from err

    config_entry.runtime_data = coordinator

    async def _handle_shutdown(_event) -> None:
        await coordinator.async_shutdown()

    config_entry.async_on_unload(
        hass.bus.async_listen_once("homeassistant_stop", _handle_shutdown)
    )

    await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)

    hass.data.setdefault("media_source", {})
    hass.data["media_source"][DOMAIN] = YotoMediaSource(hass)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: YotoConfigEntry) -> bool:
    """Unload a config entry."""
    coordinator = entry.runtime_data
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await coordinator.async_shutdown()
        hass.data.get("media_source", {}).pop(DOMAIN, None)
    return unload_ok


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    device_entry: DeviceEntry,
) -> bool:
    """Remove a device from a config entry."""
    return True
