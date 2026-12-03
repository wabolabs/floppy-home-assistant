"""Calendar entity helper tests."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

from homeassistant.components.calendar import CalendarEvent

from custom_components.floppy.calendar import (
    FloppyCalendar,
    _event_from_episode,
    _event_start,
)


def test_timed_event_has_duration_and_uid():
    event = _event_from_episode(
        {
            "datetime": "2026-12-02T20:00:00-05:00",
            "all_day": False,
            "title": "Jeopardy!",
            "season": 43,
            "episode": 57,
            "runtime_minutes": 30,
            "uid": "floppy:episode:tmdb:2912:s43e57",
        }
    )
    assert event is not None
    assert event.uid == "floppy:episode:tmdb:2912:s43e57"
    assert event.summary == "Jeopardy! · S43E57"
    assert event.start == datetime(2026, 12, 3, 1, 0, tzinfo=UTC)
    assert event.end == datetime(2026, 12, 3, 1, 30, tzinfo=UTC)


def test_all_day_event_uses_dates():
    event = _event_from_episode(
        {
            "datetime": "2026-12-03T07:59:59-05:00",
            "all_day": True,
            "title": "Show",
            "season": 1,
            "episode": 2,
            "uid": "floppy:episode:tmdb:1:s1e2",
        }
    )
    assert event is not None
    assert event.start == date(2026, 12, 3)
    assert event.end == date(2026, 12, 4)


class _Coordinator:
    def __init__(self, data):
        self.data = data
        self.url = "http://floppy.test"
        self.config_entry = SimpleNamespace(entry_id="entry")


def test_event_start_handles_all_day_dates():
    event = CalendarEvent(start=date(2026, 12, 3), end=date(2026, 12, 4), summary="Show")
    assert _event_start(event).date() == date(2026, 12, 3)


def test_event_from_episode_rejects_bad_and_uses_defaults():
    assert _event_from_episode({"datetime": "not-a-date"}) is None
    event = _event_from_episode(
        {
            "datetime": "2026-12-03T20:00:00+00:00",
            "title": "Show",
            "runtime_minutes": "bad",
            "url": "http://floppy/details/1",
        }
    )
    assert event is not None
    assert event.end - event.start == timedelta(minutes=30)
    assert "http://floppy/details/1" in (event.description or "")


def test_calendar_uses_library_and_falls_back_to_upcoming_results():
    library = [
        {
            "datetime": "2026-12-03T20:00:00+00:00",
            "all_day": False,
            "title": "Library",
            "season": 1,
            "episode": 2,
            "uid": "library",
        }
    ]
    calendar = FloppyCalendar(_Coordinator({"library": library}))
    assert calendar._episodes() == library

    fallback = FloppyCalendar(_Coordinator({"results": {"all": {"results": library}}}))
    assert fallback._episodes() == library


def test_calendar_event_and_range_include_all_day_entries():
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    data = {
        "library": [
            {
                "datetime": f"{tomorrow}T23:59:59+00:00",
                "all_day": True,
                "title": "All day",
                "uid": "all-day",
            },
            {"datetime": "bad", "title": "Broken"},
        ]
    }
    calendar = FloppyCalendar(_Coordinator(data))
    assert calendar.event is not None
    assert calendar.event.summary == "All day"
    events = asyncio.run(
        calendar.async_get_events(
            None,
            datetime.now(UTC) - timedelta(days=1),
            datetime.now(UTC) + timedelta(days=3),
        )
    )
    assert [event.summary for event in events] == ["All day"]


def test_calendar_timed_event_and_device_info():
    start = (datetime.now(UTC) + timedelta(days=1)).replace(microsecond=0)
    data = {
        "library": [
            {
                "datetime": start.isoformat(),
                "all_day": False,
                "title": "Timed",
                "season": 2,
                "episode": 3,
                "runtime_minutes": 45,
                "uid": "timed",
            }
        ]
    }
    calendar = FloppyCalendar(_Coordinator(data))
    assert calendar.event is not None
    assert calendar.event.end - calendar.event.start == timedelta(minutes=45)
    assert _event_start(calendar.event) == start
    assert calendar.device_info["identifiers"] == {("floppy", "http://floppy.test")}
    events = asyncio.run(
        calendar.async_get_events(None, start - timedelta(hours=1), start + timedelta(hours=2))
    )
    assert [event.summary for event in events] == ["Timed · S02E03"]


def test_movie_event_has_no_episode_suffix():
    event = _event_from_episode(
        {
            "datetime": "2026-12-03T20:00:00+00:00",
            "title": "The Matrix",
            "uid": "floppy:movie:tmdb:603",
        }
    )
    assert event is not None
    assert event.summary == "The Matrix"
