"""Media source for Yoto v2."""

from __future__ import annotations

import logging

from homeassistant.components.media_player import MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .utils import split_media_id

_LOGGER = logging.getLogger(__name__)


class YotoMediaSource(MediaSource):
    """Yoto library media source."""

    name: str = "Yoto Media"

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(DOMAIN)
        self.hass = hass
        self.coordinator = None

    def _get_coordinator(self):
        if self.coordinator is not None:
            return self.coordinator
        entries = [
            e
            for e in self.hass.config_entries.async_entries(DOMAIN)
            if e.state == ConfigEntryState.LOADED
        ]
        if not entries:
            raise RuntimeError("No loaded Yoto v2 config entry")
        self.coordinator = entries[0].runtime_data
        return self.coordinator

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        coordinator = self._get_coordinator()
        card_id, chapter_key, track_key, _time = split_media_id(item.identifier)
        library = coordinator.client.library
        if not library[card_id].chapters:
            await coordinator.async_update_card_detail(card_id)
        if chapter_key is None:
            chapter_key = next(iter(library[card_id].chapters))
        if track_key is None:
            track_key = next(iter(library[card_id].chapters[chapter_key].tracks))
        track = library[card_id].chapters[chapter_key].tracks[track_key]
        mime = {
            "aac": "audio/aac",
            "mp3": "audio/mpeg",
            "opus": "audio/opus",
        }.get(track.format or "", "audio/mpeg")
        if track.format not in ("aac", "mp3", "opus"):
            _LOGGER.error("Unknown track format: %s", track.format)
        return PlayMedia(track.trackUrl, mime)

    async def async_browse_media(
        self, item: MediaSourceItem | None
    ) -> BrowseMediaSource:
        coordinator = self._get_coordinator()
        if item is None or item.identifier is None:
            return self._library_source(coordinator)
        return await self._chapter_source(coordinator, item.identifier)

    def _library_source(self, coordinator) -> BrowseMediaSource:
        children = [
            BrowseMediaSource(
                domain=DOMAIN,
                identifier=card.id,
                media_class=MediaClass.MUSIC,
                media_content_type=MediaType.MUSIC,
                title=card.title,
                can_play=True,
                can_expand=True,
                thumbnail=card.cover_image_large,
            )
            for card in coordinator.client.library.values()
        ]
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=None,
            media_class=MediaClass.DIRECTORY,
            media_content_type=MediaType.MUSIC,
            title="Yoto Library",
            can_play=False,
            can_expand=True,
            children=children,
            children_media_class=MediaClass.MUSIC,
        )

    async def _chapter_source(self, coordinator, card_id: str) -> BrowseMediaSource:
        if not coordinator.client.library[card_id].chapters:
            await coordinator.async_update_card_detail(card_id)
        card = coordinator.client.library[card_id]
        children = [
            BrowseMediaSource(
                domain=DOMAIN,
                identifier=f"{card_id}+{chapter.key}",
                media_class=MediaClass.MUSIC,
                media_content_type=MediaType.MUSIC,
                title=chapter.title,
                can_expand=False,
                can_play=True,
                thumbnail=chapter.icon,
            )
            for chapter in card.chapters.values()
        ]
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=card_id,
            media_class=MediaClass.MUSIC,
            media_content_type=MediaType.MUSIC,
            title=card.title,
            can_expand=False,
            can_play=True,
            children=children,
            children_media_class=MediaClass.MUSIC,
        )


async def async_get_media_source(hass: HomeAssistant) -> YotoMediaSource:
    """Return media source instance."""
    return YotoMediaSource(hass)
