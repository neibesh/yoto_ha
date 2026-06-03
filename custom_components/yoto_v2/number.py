"""Number platform for Yoto v2."""

from __future__ import annotations

from typing import Final

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from yoto_api import YotoPlayer

from .const import DOMAIN
from .coordinator import YotoConfigEntry
from .data import config_value, event_value
from .entity import YotoEntity

NUMBER_DESCRIPTIONS: Final[tuple[NumberEntityDescription, ...]] = (
    NumberEntityDescription(
        key="night_max_volume_limit",
        translation_key="night_max_volume_limit",
        native_min_value=0,
        native_max_value=16,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberEntityDescription(
        key="day_max_volume_limit",
        translation_key="day_max_volume_limit",
        native_min_value=0,
        native_max_value=16,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberEntityDescription(
        key="day_display_brightness",
        translation_key="day_display_brightness",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberEntityDescription(
        key="night_display_brightness",
        translation_key="night_display_brightness",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberEntityDescription(
        key="sleep_timer_seconds",
        translation_key="sleep_timer",
        device_class=NumberDeviceClass.DURATION,
        native_min_value=0,
        native_max_value=46500,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up numbers."""
    coordinator = config_entry.runtime_data
    entities: list[YotoNumber] = []
    for player in coordinator.client.players.values():
        for description in NUMBER_DESCRIPTIONS:
            if description.key == "sleep_timer_seconds":
                entities.append(YotoNumber(coordinator, description, player))
            elif config_value(player, description.key) is not None:
                entities.append(YotoNumber(coordinator, description, player))
    async_add_entities(entities)


class YotoNumber(NumberEntity, YotoEntity):
    """Yoto number entity."""

    def __init__(
        self, coordinator, description: NumberEntityDescription, player: YotoPlayer
    ) -> None:
        super().__init__(coordinator, player)
        self.entity_description = description
        self._attr_unique_id = f"{DOMAIN}_{player.id}_{description.key}"
        self._attr_device_class = description.device_class
        self._attr_translation_key = description.translation_key
        self._attr_entity_category = description.entity_category

    @property
    def native_value(self) -> float | None:
        key = self.entity_description.key
        if key == "sleep_timer_seconds":
            val = event_value(self.player, "sleep_timer_seconds")
            return float(val) if val is not None else None
        if key in ("day_display_brightness", "night_display_brightness"):
            auto_key = f"{key}_auto"
            if config_value(self.player, auto_key):
                return 100.0
        val = config_value(self.player, key)
        return float(val) if val is not None else None

    @property
    def native_min_value(self) -> float:
        return self.entity_description.native_min_value or 0

    @property
    def native_max_value(self) -> float:
        return self.entity_description.native_max_value or 100

    @property
    def native_step(self) -> float:
        return self.entity_description.native_step or 1

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self.entity_description.native_unit_of_measurement

    async def async_set_native_value(self, value: float) -> None:
        key = self.entity_description.key
        if key in ("day_max_volume_limit", "night_max_volume_limit"):
            await self.coordinator.async_set_max_volume(self.player.id, key, int(value))
        elif key in ("day_display_brightness", "night_display_brightness"):
            await self.coordinator.async_set_brightness(self.player.id, key, int(value))
        elif key == "sleep_timer_seconds":
            await self.coordinator.async_set_sleep_timer(self.player.id, int(value))
