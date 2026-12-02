"""Calendar entity helper tests."""

from __future__ import annotations

from datetime import date, datetime, timezone

from custom_components.floppy.calendar import _event_from_episode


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
    assert event.start == datetime(2026, 12, 3, 1, 0, tzinfo=timezone.utc)
    assert event.end == datetime(2026, 12, 3, 1, 30, tzinfo=timezone.utc)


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
