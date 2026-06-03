"""Services for Yoto v2."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_DEVICE_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry

from .const import DOMAIN
from .coordinator import YotoCoordinator

SERVICE_UPDATE = "update"
_LOGGER = logging.getLogger(__name__)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register Yoto v2 services."""

    async def async_handle_update(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call)
        await coordinator.async_update_all()

    hass.services.async_register(DOMAIN, SERVICE_UPDATE, async_handle_update)


def _get_coordinator(hass: HomeAssistant, call: ServiceCall) -> YotoCoordinator:
    entries = [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state == ConfigEntryState.LOADED
    ]
    if not entries:
        raise ServiceValidationError("No loaded Yoto v2 config entry found")
    if len(entries) == 1:
        return entries[0].runtime_data
    device_entry = device_registry.async_get(hass).async_get(
        call.data.get(ATTR_DEVICE_ID)
    )
    if device_entry is None:
        raise ServiceValidationError("Device not found")
    for entry in entries:
        if entry.entry_id in device_entry.config_entries:
            return entry.runtime_data
    raise ServiceValidationError("No Yoto v2 config entry for the requested device")
