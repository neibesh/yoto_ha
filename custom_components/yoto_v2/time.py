"""Time platform for Yoto v2."""

from __future__ import annotations

from datetime import time
from typing import Final

from homeassistant.components.time import TimeEntity, TimeEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from yoto_api import YotoPlayer

from .const import DOMAIN
from .coordinator import YotoConfigEntry
from .data import config_value
from .entity import YotoEntity

TIME_DESCRIPTIONS: Final[tuple[TimeEntityDescription, ...]] = (
    TimeEntityDescription(
        key="day_time",
        translation_key="day_mode_time",
        entity_category=EntityCategory.CONFIG,
    ),
    TimeEntityDescription(
        key="night_time",
        translation_key="night_mode_time",
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up time entities."""
    coordinator = config_entry.runtime_data
    entities: list[YotoTime] = []
    for player in coordinator.client.players.values():
        for description in TIME_DESCRIPTIONS:
            if config_value(player, description.key) is not None:
                entities.append(YotoTime(coordinator, description, player))
    async_add_entities(entities)


class YotoTime(TimeEntity, YotoEntity):
    """Day/night mode start time."""

    def __init__(
        self, coordinator, description: TimeEntityDescription, player: YotoPlayer
    ) -> None:
        super().__init__(coordinator, player)
        self.entity_description = description
        self._attr_unique_id = f"{DOMAIN}_{player.id}_{description.key}"
        self._attr_translation_key = description.translation_key
        self._attr_entity_category = description.entity_category

    @property
    def native_value(self) -> time | None:
        return config_value(self.player, self.entity_description.key)

    async def async_set_value(self, value: time) -> None:
        await self.coordinator.async_set_time(
            self.player.id, self.entity_description.key, value
        )
