"""Binary sensor platform for Yoto v2."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from yoto_api import YotoPlayer

from .const import DOMAIN
from .coordinator import YotoConfigEntry
from .data import event_value, is_day_mode, is_night_light_on
from .entity import YotoEntity


@dataclass
class YotoBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Binary sensor with custom is_on resolver."""

    is_on: Callable[[YotoPlayer], bool] | None = None


SENSOR_DESCRIPTIONS: Final[tuple[YotoBinarySensorEntityDescription, ...]] = (
    YotoBinarySensorEntityDescription(
        key="online",
        translation_key="online",
        is_on=lambda p: bool(p.status.is_online),
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    YotoBinarySensorEntityDescription(
        key="day_mode_on",
        translation_key="day_mode_on",
        is_on=is_day_mode,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    YotoBinarySensorEntityDescription(
        key="bluetooth_audio_connected",
        translation_key="bluetooth_audio_connected",
        is_on=lambda p: bool(p.status.is_bluetooth_audio_connected),
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    YotoBinarySensorEntityDescription(
        key="charging",
        translation_key="charging",
        is_on=lambda p: bool(p.status.is_charging),
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    YotoBinarySensorEntityDescription(
        key="audio_device_connected",
        translation_key="audio_device_connected",
        is_on=lambda p: bool(p.status.is_audio_device_connected),
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    YotoBinarySensorEntityDescription(
        key="sleep_timer_active",
        translation_key="sleep_timer_active",
        is_on=lambda p: bool(event_value(p, "sleep_timer_active")),
        device_class=BinarySensorDeviceClass.RUNNING,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    YotoBinarySensorEntityDescription(
        key="night_light_mode",
        translation_key="night_light_mode",
        is_on=is_night_light_on,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = config_entry.runtime_data
    entities = [
        YotoBinarySensor(coordinator, description, player)
        for player in coordinator.client.players.values()
        for description in SENSOR_DESCRIPTIONS
    ]
    async_add_entities(entities)


class YotoBinarySensor(BinarySensorEntity, YotoEntity):
    """Yoto binary sensor."""

    def __init__(
        self,
        coordinator,
        description: YotoBinarySensorEntityDescription,
        player: YotoPlayer,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, player)
        self.entity_description = description
        self._attr_unique_id = f"{DOMAIN}_{player.id}_{description.key}"
        self._attr_device_class = description.device_class
        self._attr_entity_category = description.entity_category
        self._attr_translation_key = description.translation_key

    @property
    def is_on(self) -> bool | None:
        """Return true if on."""
        if self.entity_description.is_on is None:
            return None
        return self.entity_description.is_on(self.player)
