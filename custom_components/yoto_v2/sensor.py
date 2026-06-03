"""Sensor platform for Yoto v2."""

from __future__ import annotations

from typing import Final

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import (
    LIGHT_LUX,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from yoto_api import YotoPlayer, caps_for

from .const import DOMAIN
from .coordinator import YotoConfigEntry
from .data import last_updated_at, status_value
from .entity import YotoEntity

SENSOR_DESCRIPTIONS: Final[tuple[SensorEntityDescription, ...]] = (
    SensorEntityDescription(
        key="updated_at",
        translation_key="last_updated_at",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="battery_level_percentage",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="temperature_celcius",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="ambient_light_sensor_reading",
        native_unit_of_measurement=LIGHT_LUX,
        device_class=SensorDeviceClass.ILLUMINANCE,
    ),
    SensorEntityDescription(
        key="wifi_strength",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="battery_temperature",
        translation_key="battery_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = config_entry.runtime_data
    entities: list[YotoSensor] = []
    for player in coordinator.client.players.values():
        caps = caps_for(player.device)
        for description in SENSOR_DESCRIPTIONS:
            if description.key == "ambient_light_sensor_reading" and not caps.has_ambient_light:
                continue
            entities.append(YotoSensor(coordinator, description, player))
    async_add_entities(entities)


class YotoSensor(SensorEntity, YotoEntity):
    """Yoto diagnostic sensor."""

    def __init__(
        self,
        coordinator,
        description: SensorEntityDescription,
        player: YotoPlayer,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, player)
        self.entity_description = description
        self._attr_unique_id = f"{DOMAIN}_{player.id}_{description.key}"
        self._attr_device_class = description.device_class
        self._attr_entity_category = description.entity_category
        self._attr_translation_key = description.translation_key
        if description.entity_registry_enabled_default is not None:
            self._attr_entity_registry_enabled_default = (
                description.entity_registry_enabled_default
            )

    @property
    def native_value(self):
        """Return sensor value."""
        if self.entity_description.key == "updated_at":
            return last_updated_at(self.player)
        return status_value(self.player, self.entity_description.key)

    @property
    def available(self) -> bool:
        """Unavailable until the player has reported a value."""
        return super().available and self.native_value is not None

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Return unit."""
        return self.entity_description.native_unit_of_measurement
