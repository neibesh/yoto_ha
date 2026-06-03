"""Switch platform for Yoto v2."""

from __future__ import annotations

from typing import Final

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from yoto_api import YotoPlayer

from .const import DOMAIN
from .coordinator import YotoConfigEntry
from .data import config_value, event_value
from .entity import YotoEntity
from .utils import parse_key

SWITCH_DESCRIPTIONS: Final[tuple[SwitchEntityDescription, ...]] = (
    SwitchEntityDescription(
        key="night_display_brightness",
        translation_key="night_display_brightness",
        entity_category=EntityCategory.CONFIG,
    ),
    SwitchEntityDescription(
        key="day_display_brightness",
        translation_key="day_display_brightness",
        entity_category=EntityCategory.CONFIG,
    ),
    SwitchEntityDescription(
        key="end_of_track_sleep",
        translation_key="end_of_track_sleep",
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switches."""
    coordinator = config_entry.runtime_data
    entities: list[YotoSwitch] = []
    for player in coordinator.client.players.values():
        for index in range(len(player.info.config.alarms)):
            entities.append(
                YotoSwitch(
                    coordinator,
                    SwitchEntityDescription(
                        key=f"alarms[{index}]",
                        translation_key="alarm",
                        translation_placeholders={"number": str(index + 1)},
                        entity_category=EntityCategory.CONFIG,
                    ),
                    player,
                )
            )
        for description in SWITCH_DESCRIPTIONS:
            entities.append(YotoSwitch(coordinator, description, player))
    async_add_entities(entities)


class YotoSwitch(SwitchEntity, YotoEntity):
    """Yoto switch."""

    def __init__(
        self, coordinator, description: SwitchEntityDescription, player: YotoPlayer
    ) -> None:
        super().__init__(coordinator, player)
        self.entity_description = description
        self._key = description.key
        self._attr_unique_id = f"{DOMAIN}_{player.id}_switch_{self._key}"
        self._attr_translation_key = description.translation_key
        if description.translation_placeholders:
            self._attr_translation_placeholders = description.translation_placeholders
        self._attr_entity_category = description.entity_category
        self._alarm_index: int | None = None
        if self._key.startswith("alarms"):
            parsed = parse_key(self._key)
            if parsed:
                self._alarm_index = parsed[1]

    @property
    def is_on(self) -> bool | None:
        if self._key in ("night_display_brightness", "day_display_brightness"):
            auto_key = f"{self._key}_auto"
            return bool(config_value(self.player, auto_key))
        if self._key == "end_of_track_sleep":
            track_length = event_value(self.player, "track_length")
            position = event_value(self.player, "position")
            sleep_seconds = event_value(self.player, "sleep_timer_seconds")
            if (
                track_length is not None
                and position is not None
                and sleep_seconds is not None
            ):
                seconds_to_end = track_length - position
                return abs(sleep_seconds - seconds_to_end) <= 5
            return False
        if self._key.startswith("alarms") and self._alarm_index is not None:
            alarms = self.player.info.config.alarms
            if 0 <= self._alarm_index < len(alarms):
                return bool(alarms[self._alarm_index].enabled)
        return None

    async def async_turn_off(self, **kwargs) -> None:
        if self._key in ("night_display_brightness", "day_display_brightness"):
            await self.coordinator.async_set_brightness(self.player.id, self._key, 0)
        elif self._key == "end_of_track_sleep":
            await self.coordinator.async_set_sleep_timer(self.player.id, 0)
        elif self._key.startswith("alarms") and self._alarm_index is not None:
            await self.coordinator.async_set_alarm_enabled(
                self.player.id, self._alarm_index, False
            )

    async def async_turn_on(self, **kwargs) -> None:
        if self._key in ("night_display_brightness", "day_display_brightness"):
            await self.coordinator.async_set_brightness(self.player.id, self._key, "auto")
        elif self._key == "end_of_track_sleep":
            track_length = event_value(self.player, "track_length")
            position = event_value(self.player, "position")
            if track_length is not None and position is not None:
                await self.coordinator.async_set_sleep_timer(
                    self.player.id, track_length - position
                )
        elif self._key.startswith("alarms") and self._alarm_index is not None:
            await self.coordinator.async_set_alarm_enabled(
                self.player.id, self._alarm_index, True
            )
