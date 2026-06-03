"""Media player platform for Yoto v2."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.media_player import (
    BrowseMedia,
    MediaClass,
    MediaPlayerDeviceClass,
    MediaPlayerEnqueue,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaType,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from yoto_api import YotoPlayer

from .const import DOMAIN
from .coordinator import YotoConfigEntry
from .data import (
    event_value,
    last_updated_at,
    media_player_state,
    volume_level,
)
from .entity import YotoEntity
from .utils import split_media_id

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: YotoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up media players."""
    coordinator = config_entry.runtime_data
    async_add_entities(
        YotoMediaPlayer(coordinator, player)
        for player in coordinator.client.players.values()
    )


class YotoMediaPlayer(MediaPlayerEntity, YotoEntity):
    """Yoto media player."""

    _attr_has_entity_name = True
    _attr_media_image_remotely_accessible = True
    _attr_name = None
    _attr_volume_step = 0.0625

    def __init__(self, coordinator, player: YotoPlayer) -> None:
        """Initialize."""
        super().__init__(coordinator, player)
        self._attr_unique_id = f"{DOMAIN}_{player.id}_media_player"
        self._attr_device_class = MediaPlayerDeviceClass.SPEAKER

    async def async_media_pause(self) -> None:
        await self.coordinator.async_pause_player(self.player.id)

    async def async_media_play(self) -> None:
        await self.coordinator.async_resume_player(self.player.id)

    async def async_media_stop(self) -> None:
        await self.coordinator.async_stop_player(self.player.id)

    async def async_media_next_track(self) -> None:
        await self.coordinator.async_next_track(self.player.id)

    async def async_media_previous_track(self) -> None:
        await self.coordinator.async_previous_track(self.player.id)

    async def async_play_media(
        self,
        media_type: str,
        media_id: str,
        enqueue: MediaPlayerEnqueue | None = None,
        announce: bool | None = None,
        **kwargs: Any,
    ) -> None:
        card_id, chapter_key, track_key, seconds_in = split_media_id(media_id)
        _LOGGER.debug(
            "%s - play media %s card=%s chapter=%s track=%s",
            DOMAIN,
            media_id,
            card_id,
            chapter_key,
            track_key,
        )
        await self.coordinator.async_play_card(
            self.player.id,
            card_id,
            seconds_in=seconds_in,
            chapter_key=chapter_key,
            track_key=track_key,
        )

    async def async_media_seek(self, position: float) -> None:
        await self.coordinator.async_seek(self.player.id, int(position))

    async def async_set_volume_level(self, volume: float) -> None:
        await self.coordinator.async_set_volume(self.player.id, volume)

    async def async_browse_media(
        self,
        media_content_type: MediaType | str | None = None,
        media_content_id: str | None = None,
    ) -> BrowseMedia:
        await self.coordinator.async_update_library()
        if media_content_id in (None, "library"):
            return self._library_browse()
        return await self._chapter_browse(media_content_id)

    def _library_browse(self) -> BrowseMedia:
        children = [
            BrowseMedia(
                media_content_id=card.id,
                media_class=MediaClass.MUSIC,
                media_content_type=MediaType.MUSIC,
                title=card.title,
                can_expand=True,
                can_play=True,
                thumbnail=card.cover_image_large,
            )
            for card in self.coordinator.client.library.values()
        ]
        return BrowseMedia(
            media_content_id="Root",
            media_class=MediaClass.DIRECTORY,
            media_content_type=MediaType.MUSIC,
            title="Yoto Library",
            can_expand=True,
            can_play=False,
            children=children,
            children_media_class=MediaClass.MUSIC,
        )

    async def _chapter_browse(self, card_id: str) -> BrowseMedia:
        await self.coordinator.async_update_card_detail(card_id)
        card = self.coordinator.client.library[card_id]
        children = [
            BrowseMedia(
                media_content_id=f"{card_id}+{chapter.key}",
                media_class=MediaClass.MUSIC,
                media_content_type=MediaType.MUSIC,
                title=chapter.title,
                can_expand=False,
                can_play=True,
                thumbnail=chapter.icon,
            )
            for chapter in card.chapters.values()
        ]
        return BrowseMedia(
            media_content_id=card_id,
            media_class=MediaClass.MUSIC,
            media_content_type=MediaType.MUSIC,
            title=card.title,
            can_expand=False,
            can_play=True,
            children=children,
            children_media_class=MediaClass.MUSIC,
        )

    @property
    def supported_features(self) -> MediaPlayerEntityFeature:
        return (
            MediaPlayerEntityFeature.PAUSE
            | MediaPlayerEntityFeature.PLAY
            | MediaPlayerEntityFeature.STOP
            | MediaPlayerEntityFeature.PLAY_MEDIA
            | MediaPlayerEntityFeature.VOLUME_SET
            | MediaPlayerEntityFeature.BROWSE_MEDIA
            | MediaPlayerEntityFeature.PREVIOUS_TRACK
            | MediaPlayerEntityFeature.NEXT_TRACK
            | MediaPlayerEntityFeature.SEEK
        )

    @property
    def state(self):
        return media_player_state(self.player)

    @property
    def volume_level(self) -> float | None:
        return volume_level(self.player)

    @property
    def media_duration(self) -> int | None:
        return event_value(self.player, "track_length")

    @property
    def media_position_updated_at(self):
        if event_value(self.player, "position") is None:
            return None
        return last_updated_at(self.player)

    @property
    def media_artist(self) -> str | None:
        card_id = event_value(self.player, "card_id")
        if card_id and card_id in self.coordinator.client.library:
            return self.coordinator.client.library[card_id].author
        return None

    @property
    def media_album_name(self) -> str | None:
        card_id = event_value(self.player, "card_id")
        if card_id and card_id in self.coordinator.client.library:
            return self.coordinator.client.library[card_id].title
        return None

    @property
    def media_image_url(self) -> str | None:
        card_id = event_value(self.player, "card_id")
        if card_id and card_id in self.coordinator.client.library:
            return self.coordinator.client.library[card_id].cover_image_large
        return None

    @property
    def media_position(self) -> int | None:
        return event_value(self.player, "position")

    @property
    def media_content_id(self) -> str | None:
        card_id = event_value(self.player, "card_id")
        chapter_key = event_value(self.player, "chapter_key")
        track_key = event_value(self.player, "track_key")
        if card_id and chapter_key and track_key:
            return f"{card_id}+{chapter_key}+{track_key}"
        return None

    @property
    def media_title(self) -> str | None:
        chapter_title = event_value(self.player, "chapter_title")
        track_title = event_value(self.player, "track_title")
        if chapter_title == track_title:
            return chapter_title
        if chapter_title and track_title:
            return f"{chapter_title} - {track_title}"
        return chapter_title

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {}
        card_id = event_value(self.player, "card_id")
        chapter_key = event_value(self.player, "chapter_key")
        track_key = event_value(self.player, "track_key")
        if not card_id or not chapter_key:
            return attrs
        library = self.coordinator.client.library
        if card_id not in library or not library[card_id].chapters:
            return attrs
        chapter = library[card_id].chapters.get(chapter_key)
        if chapter is None:
            return attrs
        if chapter.icon:
            attrs["media_chapter_icon"] = chapter.icon
        if track_key and track_key in chapter.tracks and chapter.tracks[track_key].icon:
            attrs["media_track_icon"] = chapter.tracks[track_key].icon
        return attrs
