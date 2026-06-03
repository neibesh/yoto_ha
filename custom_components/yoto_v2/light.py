"""Light platform for Yoto v2."""

from __future__ import annotations

import logging
from typing import Final

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from yoto_api import YotoPlayer

from .const import DOMAIN
from .coordinator import YotoConfigEntry
from .data import config_value
from .entity import YotoEntity

_LOGGER = logging.getLogger(__name__)

LIGHT_DESCRIPTIONS: Final[tuple[LightEntityDescription, ...]] = (
    LightEntityDescription(
        key="day_ambient_colour",
        translation_key="day_ambient_colour",
        entity_category=EntityCategory.CONFIG,
    ),
    LightEntityDescription(
        key="night_ambient_colour",
        translation_key="night_ambient_colour",
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up lights."""
    coordinator = config_entry.runtime_data
    entities: list[YotoLight] = []
    for player in coordinator.client.players.values():
        for description in LIGHT_DESCRIPTIONS:
            if config_value(player, description.key) is not None:
                entities.append(YotoLight(coordinator, description, player))
    async_add_entities(entities)


class YotoLight(LightEntity, YotoEntity):
    """Day/night ambient colour."""

    def __init__(
        self, coordinator, description: LightEntityDescription, player: YotoPlayer
    ) -> None:
        super().__init__(coordinator, player)
        self.entity_description = description
        self._attr_unique_id = f"{DOMAIN}_{player.id}_{description.key}"
        self._attr_translation_key = description.translation_key
        self._attr_entity_category = description.entity_category

    @property
    def color_mode(self) -> ColorMode:
        return ColorMode.RGB

    @property
    def supported_color_modes(self) -> set[ColorMode] | list[ColorMode]:
        return [ColorMode.RGB]

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        hex_val = config_value(self.player, self.entity_description.key)
        if not hex_val or not isinstance(hex_val, str):
            return None
        hex_val = hex_val.lstrip("#")
        if len(hex_val) != 6:
            return None
        return tuple(int(hex_val[i : i + 2], 16) for i in (0, 2, 4))

    @property
    def is_on(self) -> bool:
        hex_val = config_value(self.player, self.entity_description.key)
        return bool(hex_val and hex_val != "#0")

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_ambient_colour(
            self.player.id, self.entity_description.key, "#0"
        )

    async def async_turn_on(self, **kwargs) -> None:
        if ATTR_RGB_COLOR in kwargs:
            rgb = kwargs[ATTR_RGB_COLOR]
            hex_color = "#%02x%02x%02x" % rgb
        elif ATTR_BRIGHTNESS in kwargs:
            hex_color = "#ffffff"
        else:
            hex_color = "#ffffff"
        await self.coordinator.async_set_ambient_colour(
            self.player.id, self.entity_description.key, hex_color
        )
