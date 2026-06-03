"""Base entity for Yoto v2 integration."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from yoto_api import YotoPlayer

from .const import DOMAIN
from .coordinator import YotoCoordinator


class YotoEntity(CoordinatorEntity[YotoCoordinator]):
    """Base entity for Yoto v2."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: YotoCoordinator, player: YotoPlayer) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self.player = player

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        device = self.player.device
        model = device.device_type or device.device_family or "Yoto Player"
        return DeviceInfo(
            identifiers={(DOMAIN, self.player.id)},
            manufacturer="Yoto",
            model=model,
            name=self.player.name,
            sw_version=self.player.info.firmware_version,
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        """Refresh entity state on coordinator push (event loop safe)."""
        self.async_write_ha_state()
