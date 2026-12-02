"""Read-only now-playing media player for Floppy."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FloppyPlaybackCoordinator


def _now_playing(coordinator: FloppyPlaybackCoordinator) -> dict[str, Any]:
    data = coordinator.data or {}
    now = data.get("now_playing") or {}
    return now if isinstance(now, dict) and now.get("active") else {}


def _item(coordinator: FloppyPlaybackCoordinator) -> dict[str, Any]:
    now = _now_playing(coordinator)
    item = now.get("item") if isinstance(now.get("item"), dict) else {}
    return {**now, **item}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Floppy now-playing entity."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["playback"]
    async_add_entities([FloppyNowPlaying(coordinator)])


class FloppyNowPlaying(CoordinatorEntity[FloppyPlaybackCoordinator], MediaPlayerEntity):
    """The item Floppy currently reports as playing."""

    _attr_has_entity_name = True
    _attr_name = "Now Playing"
    _attr_icon = "mdi:play-circle-outline"
    _attr_supported_features = MediaPlayerEntityFeature(0)

    def __init__(self, coordinator: FloppyPlaybackCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_now_playing"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.url)},
            name="Floppy",
            manufacturer="Floppy",
            model="Media tracker",
            configuration_url=self.coordinator.url,
        )

    @property
    def state(self) -> MediaPlayerState:
        return (
            MediaPlayerState.PLAYING
            if _now_playing(self.coordinator)
            else MediaPlayerState.IDLE
        )

    @property
    def media_title(self) -> str | None:
        item = _item(self.coordinator)
        return item.get("title") or item.get("name")

    @property
    def media_series_title(self) -> str | None:
        item = _item(self.coordinator)
        return item.get("series_title") or item.get("show_title") or item.get("artist")

    @property
    def media_content_type(self) -> str | None:
        item = _item(self.coordinator)
        media_type = item.get("media_type") or item.get("type")
        return {
            "episode": "tvshow",
            "tv": "tvshow",
            "movie": "movie",
            "track": "music",
        }.get(media_type, media_type)

    @property
    def media_image_url(self) -> str | None:
        item = _item(self.coordinator)
        return item.get("image") or item.get("poster") or item.get("card_image")

    @property
    def media_position(self) -> int | None:
        item = _item(self.coordinator)
        value = item.get("position_seconds")
        return int(value) if value is not None else None

    @property
    def media_duration(self) -> int | None:
        item = _item(self.coordinator)
        value = item.get("duration_seconds")
        return int(value) if value is not None else None

    @property
    def media_position_updated_at(self) -> datetime | None:
        if not _now_playing(self.coordinator):
            return None
        return datetime.now(timezone.utc)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        item = _item(self.coordinator)
        return {
            key: item[key]
            for key in ("media_id", "season_number", "episode_number", "ids", "url")
            if key in item
        }
