"""Sensor platform for the Floppy integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, LIBRARY_TYPES, MODE_LABELS, MODES, STATUS_LABELS
from .coordinator import (
    FloppyConfigEntry,
    FloppyPlaybackCoordinator,
    FloppyUpdateCoordinator,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FloppyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Floppy sensors."""
    coordinator: FloppyUpdateCoordinator = entry.runtime_data
    playback: FloppyPlaybackCoordinator = hass.data[DOMAIN][entry.entry_id]["playback"]
    async_add_entities(
        [FloppyUpcomingSensor(coordinator, mode) for mode in MODES]
        + [
            FloppyNextEpisodeSensor(coordinator),
            FloppyNextMovieSensor(coordinator),
            *[
                FloppyLibrarySensor(coordinator, media_type, name, icon)
                for media_type, (name, icon) in LIBRARY_TYPES.items()
            ],
            FloppyContinueWatchingSensor(playback),
            FloppyRecentHistorySensor(coordinator),
        ]
    )


class FloppyUpcomingSensor(CoordinatorEntity[FloppyUpdateCoordinator], SensorEntity):
    """Sensor exposing upcoming episodes for a given filter mode."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:calendar-clock"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"results", "data"})

    def __init__(
        self,
        coordinator: FloppyUpdateCoordinator,
        mode: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._mode = mode
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{mode}"
        self._attr_name = MODE_LABELS[mode]

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info for Floppy."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.url)},
            name="Floppy",
            manufacturer="Floppy",
            model="Media server",
            configuration_url=self.coordinator.url,
        )

    @property
    def native_value(self) -> int:
        """Return the number of upcoming episodes."""
        results = self.coordinator.data.get("results", {})
        return int(results.get(self._mode, {}).get("count", 0))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return rich attributes for the card."""
        data = self.coordinator.data
        mode_data = data.get("results", {}).get(self._mode, {})
        results = mode_data.get("results", [])
        return {
            "mode": self._mode,
            "count": int(mode_data.get("count", 0)),
            "results": results,
            # Shape used by the popular Upcoming Media Card.
            "data": [
                {
                    "title": ep.get("title", ""),
                    "episode": f"S{int(ep['season']):02d}E{int(ep['episode']):02d}"
                    if ep.get("season") is not None and ep.get("episode") is not None
                    else "",
                    "number": f"S{int(ep['season']):02d}E{int(ep['episode']):02d}"
                    if ep.get("season") is not None and ep.get("episode") is not None
                    else "",
                    "airdate": ep.get("datetime"),
                    "poster": ep.get("image", ""),
                    "deep_link": ep.get("url", ""),
                    "runtime": ep.get("runtime_minutes"),
                }
                for ep in results
            ],
            "updated": data.get("updated"),
            "source": data.get("source", "live"),
            "base_url": data.get("base_url", ""),
            "connection_status": data.get("source", "live"),
        }


class FloppyNextMovieSensor(CoordinatorEntity[FloppyUpdateCoordinator], SensorEntity):
    """The movie Floppy is most likely to resume next."""

    _attr_has_entity_name = True
    _attr_name = "Next movie"
    _attr_icon = "mdi:movie-play-outline"

    def __init__(self, coordinator: FloppyUpdateCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_next_movie"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.url)},
            name="Floppy",
            manufacturer="Floppy",
            model="Media tracker",
            configuration_url=self.coordinator.url,
        )

    def _movie(self) -> dict[str, Any] | None:
        collections = (self.coordinator.data or {}).get("collections") or {}
        movies = collections.get("movie") or []
        candidates = [
            row
            for row in movies
            if row.get("status") == 1 and 0 < int(row.get("progress") or 0) < 100
        ]
        if not candidates:
            candidates = [row for row in movies if row.get("status") == 0]
        if not candidates:
            candidates = [row for row in movies if row.get("status") == 1]
        if not candidates:
            return None
        return max(
            candidates,
            key=lambda row: (
                row.get("progressed_at") or row.get("updated_at") or row.get("created_at") or ""
            ),
        )

    @property
    def native_value(self) -> str | None:
        movie = self._movie()
        return ((movie or {}).get("item") or {}).get("title") or None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        movie = self._movie()
        if not movie:
            return {}
        item = movie.get("item") or {}
        url = item.get("url") or ""
        return {
            "media_type": "movie",
            "media_id": str(item.get("media_id") or ""),
            "title": item.get("title") or "",
            "status": STATUS_LABELS.get(movie.get("status"), str(movie.get("status"))),
            "progress": movie.get("progress"),
            "image": item.get("image") or "",
            "url": f"{self.coordinator.url}{url}" if url.startswith("/") else url,
        }


class FloppyLibrarySensor(CoordinatorEntity[FloppyUpdateCoordinator], SensorEntity):
    """Count and list one Floppy library media type."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"results"})

    def __init__(
        self,
        coordinator: FloppyUpdateCoordinator,
        media_type: str,
        name: str,
        icon: str,
    ) -> None:
        super().__init__(coordinator)
        self._media_type = media_type
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{media_type}_library"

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
    def _items(self) -> list[dict[str, Any]]:
        collections = (self.coordinator.data or {}).get("collections") or {}
        return collections.get(self._media_type) or []

    @property
    def native_value(self) -> int:
        return len(self._items)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        results = []
        by_status: dict[str, int] = {}
        for row in self._items:
            item = row.get("item") or {}
            status = STATUS_LABELS.get(row.get("status"), str(row.get("status")))
            by_status[status] = by_status.get(status, 0) + 1
            url = item.get("url") or ""
            results.append(
                {
                    "media_id": str(item.get("media_id") or ""),
                    "title": item.get("title") or "",
                    "status": status,
                    "progress": row.get("progress"),
                    "image": item.get("image") or "",
                    "url": f"{self.coordinator.url}{url}" if url.startswith("/") else url,
                }
            )
        return {
            "media_type": self._media_type,
            "count": len(results),
            "by_status": by_status,
            "results": results,
        }


class FloppyNextEpisodeSensor(CoordinatorEntity[FloppyUpdateCoordinator], SensorEntity):
    """Sensor showing the next upcoming episode."""

    _attr_has_entity_name = True
    _attr_name = "Next Episode"
    _attr_icon = "mdi:play-circle-outline"

    def __init__(self, coordinator: FloppyUpdateCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_next_episode"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info for Floppy."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.url)},
            name="Floppy",
            manufacturer="Floppy",
            model="Media server",
            configuration_url=self.coordinator.url,
        )

    @property
    def native_value(self) -> str | None:
        """Return the next episode title."""
        data = self.coordinator.data
        if not data:
            return None
        all_results = data.get("results", {}).get("all", {}).get("results", [])
        if not all_results:
            return None
        first = all_results[0]
        if first.get("season") is None or first.get("episode") is None:
            return first.get("title")
        return f"{first['title']} - S{first['season']}E{first['episode']}"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return next episode details."""
        data = self.coordinator.data
        if not data:
            return {}
        all_results = data.get("results", {}).get("all", {}).get("results", [])
        if not all_results:
            return {}
        ep = all_results[0]
        return {
            "title": ep.get("title", ""),
            "season": ep.get("season"),
            "episode": ep.get("episode"),
            "datetime": ep.get("datetime"),
            "date": ep.get("date"),
            "image": ep.get("image", ""),
            "synopsis": ep.get("synopsis", ""),
            "url": ep.get("url", ""),
            "media_id": ep.get("media_id", ""),
        }


class FloppyContinueWatchingSensor(CoordinatorEntity[FloppyPlaybackCoordinator], SensorEntity):
    """Resume positions from Floppy."""

    _attr_has_entity_name = True
    _attr_name = "Continue watching"
    _attr_icon = "mdi:play-circle-multiple-outline"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"results"})

    def __init__(self, coordinator: FloppyPlaybackCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_continue_watching"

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
    def native_value(self) -> int:
        results = (self.coordinator.data or {}).get("progress", {}).get("results", [])
        return len(results)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"results": (self.coordinator.data or {}).get("progress", {}).get("results", [])}


class FloppyRecentHistorySensor(CoordinatorEntity[FloppyUpdateCoordinator], SensorEntity):
    """Recently watched items from Floppy."""

    _attr_has_entity_name = True
    _attr_name = "Recent history"
    _attr_icon = "mdi:history"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"results"})

    def __init__(self, coordinator: FloppyUpdateCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_recent_history"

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
    def native_value(self) -> int:
        return len((self.coordinator.data or {}).get("history", []))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"results": (self.coordinator.data or {}).get("history", [])}
