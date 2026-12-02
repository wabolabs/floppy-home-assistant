"""Calendar platform for the Floppy integration."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import FloppyConfigEntry, FloppyUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FloppyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Floppy calendar."""
    async_add_entities([FloppyCalendar(entry.runtime_data)])


def _event_start(event: CalendarEvent) -> datetime:
    """Comparable start datetime for all-day and timed events."""
    if isinstance(event.start, datetime):
        return event.start
    return dt_util.start_of_local_day(event.start)


def _event_from_episode(ep: dict[str, Any]) -> CalendarEvent | None:
    """Build a native HA calendar event from one Floppy episode."""
    try:
        raw = datetime.fromisoformat(ep["datetime"])
    except (KeyError, TypeError, ValueError):
        return None
    if ep.get("all_day"):
        start = dt_util.as_local(raw).date()
        end = start + timedelta(days=1)
    else:
        start = dt_util.as_local(raw)
        minutes = ep.get("runtime_minutes") or 30
        try:
            minutes = max(1, int(minutes))
        except (TypeError, ValueError):
            minutes = 30
        end = start + timedelta(minutes=minutes)
    summary = ep.get("title") or "Floppy"
    if ep.get("season") is not None and ep.get("episode") is not None:
        summary = f"{summary} · S{int(ep['season']):02d}E{int(ep['episode']):02d}"
    description = ep.get("synopsis") or ""
    if ep.get("url"):
        description = f"{description}\n\n{ep['url']}".strip()
    return CalendarEvent(
        start=start,
        end=end,
        summary=summary,
        description=description or None,
        location="Floppy",
        uid=ep.get("uid"),
    )


class FloppyCalendar(CoordinatorEntity[FloppyUpdateCoordinator], CalendarEntity):
    """Calendar showing upcoming episodes from Floppy."""

    _attr_has_entity_name = True
    _attr_name = "Calendar"
    _attr_icon = "mdi:calendar-star"

    def __init__(self, coordinator: FloppyUpdateCoordinator) -> None:
        """Initialize the calendar."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_calendar"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info for Floppy."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.url)},
            name="Floppy",
            manufacturer="Floppy",
            model="Media tracker",
            configuration_url=self.coordinator.url,
        )

    def _episodes(self) -> list[dict[str, Any]]:
        data = self.coordinator.data or {}
        # The calendar mirrors Floppy's calendar page: current and past months
        # are navigable, not only the upcoming list used by the card.
        library = data.get("library")
        if isinstance(library, list):
            return library
        return data.get("results", {}).get("all", {}).get("results", [])

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current or next upcoming episode."""
        now = dt_util.now()
        upcoming: list[CalendarEvent] = []
        for ep in self._episodes():
            event = _event_from_episode(ep)
            if event is None:
                continue
            if isinstance(event.end, datetime):
                if event.end > now:
                    upcoming.append(event)
            else:
                # All-day events end at midnight and are exclusive.
                if event.end > now.date():
                    upcoming.append(event)
        return min(upcoming, key=_event_start, default=None)

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Return calendar events within a datetime range."""
        events: list[CalendarEvent] = []
        for ep in self._episodes():
            event = _event_from_episode(ep)
            if event is None:
                continue
            start = event.start
            end = event.end
            if isinstance(start, datetime):
                if start < end_date and end > start_date:
                    events.append(event)
            else:
                # CalendarEvent uses dates for all-day events.
                start_dt = dt_util.start_of_local_day(start)
                end_dt = dt_util.start_of_local_day(end)
                if start_dt < end_date and end_dt > start_date:
                    events.append(event)
        return sorted(events, key=_event_start)
