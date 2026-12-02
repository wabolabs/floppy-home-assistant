"""Coordinator projection tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from custom_components.floppy.coordinator import FloppyUpdateCoordinator


def _coordinator() -> FloppyUpdateCoordinator:
    coordinator = object.__new__(FloppyUpdateCoordinator)
    coordinator.url = "http://floppy.example"
    return coordinator


def test_build_episodes_deduplicates_and_filters_past():
    future = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0)
    item = {
        "media_id": "2912",
        "media_type": "episode",
        "source": "tmdb",
        "title": "Jeopardy!",
        "season_number": 43,
        "episode_number": 57,
        "release_datetime": future.isoformat(),
        "url": "/details/tmdb/tv/2912/jeopardy/season/43/episode/57",
    }
    past = {
        **item,
        "episode_number": 56,
        "release_datetime": (future - timedelta(days=30)).isoformat(),
    }
    episodes = _coordinator()._build_episodes(
        [{"item": item}, {"item": item}, {"item": past}], include_past=False
    )
    assert len(episodes) == 1
    assert episodes[0]["uid"] == "floppy:episode:tmdb:2912:s43e57"
    assert episodes[0]["url"].startswith("http://floppy.example/details/")
