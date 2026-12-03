"""Coordinator projection, pagination and failure-handling tests."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.floppy.coordinator import (
    FloppyUpdateCoordinator,
    _absolute_url,
)

from conftest import API_KEY, BASE_URL, calendar_payload


def _coordinator(entry):
    return FloppyUpdateCoordinator.__new__(FloppyUpdateCoordinator)


class _Entry:
    entry_id = "test-entry"

    def __init__(self):
        self.data = {"url": BASE_URL, "api_key": API_KEY, "scan_interval": 30}
        self.options = {}


def test_absolute_url_rejects_unsafe_schemes():
    assert _absolute_url("http://floppy.test", "/details/1") == ("http://floppy.test/details/1")
    assert _absolute_url("http://floppy.test", "https://cdn.test/poster.jpg") == (
        "https://cdn.test/poster.jpg"
    )
    assert _absolute_url("http://floppy.test", "javascript:alert(1)") == ""
    assert _absolute_url("http://floppy.test", "data:text/html,<script>") == ""
    assert _absolute_url("http://floppy.test", "relative/path") == ""
    assert _absolute_url("http://floppy.test", "") == ""


def test_build_episodes_deduplicates_and_filters_past():
    coordinator = _coordinator(None)
    coordinator.url = "http://floppy.example"
    future = (datetime.now(UTC) + timedelta(days=2)).replace(microsecond=0)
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
    episodes = coordinator._build_episodes(
        [{"item": item}, {"item": item}, {"item": past}], include_past=False
    )
    assert len(episodes) == 1
    assert episodes[0]["uid"] == "floppy:episode:tmdb:2912:s43e57"
    assert episodes[0]["url"].startswith("http://floppy.example/details/")


def test_build_episodes_prefers_the_calendar_event_date():
    coordinator = _coordinator(None)
    coordinator.url = "http://floppy.example"
    event_date = (datetime.now(UTC) + timedelta(days=1)).replace(microsecond=0)
    stale_item_date = (datetime.now(UTC) + timedelta(days=60)).replace(microsecond=0)
    episodes = coordinator._build_episodes(
        [
            {
                "datetime": event_date.isoformat(),
                "item": {
                    "media_id": "2912",
                    "title": "Jeopardy!",
                    "season_number": 43,
                    "episode_number": 57,
                    "release_datetime": stale_item_date.isoformat(),
                },
            }
        ]
    )
    assert len(episodes) == 1
    assert episodes[0]["datetime"] == event_date.isoformat(timespec="seconds")


def test_build_episodes_skips_invalid_and_unknown_items():
    coordinator = _coordinator(None)
    coordinator.url = "http://floppy.example"
    future = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    episodes = coordinator._build_episodes(
        [
            {"item": {"title": "No date"}},
            {"item": {"release_datetime": "not-a-date", "media_id": "1"}},
            {"item": {"release_datetime": future, "media_id": "2", "title": "OK"}},
            {},
        ]
    )
    assert [ep["title"] for ep in episodes] == ["OK"]


def test_build_episodes_all_day_and_past_rules():
    coordinator = _coordinator(None)
    coordinator.url = "http://floppy.example"
    today = datetime.now(UTC).date()
    all_day_today = f"{today.isoformat()}T23:59:59+00:00"
    all_day_yesterday = f"{(today - timedelta(days=1)).isoformat()}T00:00:00+00:00"
    episodes = coordinator._build_episodes(
        [
            {
                "item": {
                    "media_id": "1",
                    "release_datetime": all_day_today,
                    "title": "Today",
                }
            },
            {
                "item": {
                    "media_id": "2",
                    "release_datetime": all_day_yesterday,
                    "title": "Yesterday",
                }
            },
        ]
    )
    assert [ep["title"] for ep in episodes] == ["Today"]
    assert episodes[0]["all_day"] is True


def test_filter_episodes_by_status():
    coordinator = _coordinator(None)
    episodes = [
        {"media_id": "1"},
        {"media_id": "2"},
        {"media_id": "3"},
    ]
    assert coordinator._filter_episodes(episodes, "all", {}) == episodes
    assert coordinator._filter_episodes(episodes, "in_progress", {"in_progress": {"1", "3"}}) == [
        episodes[0],
        episodes[2],
    ]
    assert coordinator._filter_episodes(episodes, "not_caught_up", {"not_caught_up": {"2"}}) == [
        episodes[1]
    ]
    assert coordinator._filter_episodes(episodes, "unknown", {}) == []


async def test_fetch_status_pagination(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={
            "results": [{"item": {"media_id": "1"}}],
            "pagination": {"next": "page-2"},
        },
        params={"status": 1, "limit": 200, "offset": 0},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={"results": [{"item": {"media_id": "2"}}], "pagination": {"next": None}},
        params={"status": 1, "limit": 200, "offset": 200},
    )
    assert await coordinator._fetch_status_media_ids(1) == {"1", "2"}


async def test_update_merges_next_episode_and_calendar(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    coordinator._cache_file = "/tmp/opencode/does-not-exist.json"
    air_date = (datetime.now(UTC) + timedelta(days=3)).replace(microsecond=0)
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/calendar/",
        json={"results": calendar_payload()["results"]},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={
            "results": [
                {
                    "item": {"media_id": "999", "title": "Daily Show"},
                    "next_episode": {
                        "season_number": 1,
                        "episode_number": 2,
                        "air_date": air_date.isoformat(),
                    },
                }
            ],
            "pagination": {"next": None},
        },
        params={"status": 0, "limit": 200},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={"results": [], "pagination": {"next": None}},
        params={"status": 1, "limit": 200},
    )
    for status in (0, 1, 2, 3, 4):
        aioclient_mock.get(
            f"{BASE_URL}/api/v1/media/tv/",
            json={"results": [], "pagination": {"next": None}},
            params={"status": status, "limit": 200, "offset": 0},
        )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={"results": [], "pagination": {"next": None}},
        params={"progress": "not_caught_up", "limit": 200, "offset": 0},
    )
    aioclient_mock.get(f"{BASE_URL}/api/v1/history/", json={"results": []})

    data = await coordinator._async_update_data()
    all_episodes = data["results"]["all"]["results"]
    assert {ep["title"] for ep in all_episodes} == {
        "Daily Show",
        "Jeopardy!",
        "The Gilded Age",
    }
    assert data["results"]["planning"]["results"][0]["title"] == "Daily Show"


async def test_update_uses_cache_on_server_error(hass, aioclient_mock, tmp_path, caplog):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    coordinator._cache_file = str(tmp_path / "last_good.json")
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/calendar/",
        json={"results": calendar_payload()["results"]},
    )
    for params in (
        {"status": 0, "limit": 200},
        {"status": 1, "limit": 200},
        {"status": 0, "limit": 200, "offset": 0},
        {"status": 1, "limit": 200, "offset": 0},
        {"status": 2, "limit": 200, "offset": 0},
        {"status": 3, "limit": 200, "offset": 0},
        {"status": 4, "limit": 200, "offset": 0},
        {"progress": "not_caught_up", "limit": 200, "offset": 0},
    ):
        aioclient_mock.get(
            f"{BASE_URL}/api/v1/media/tv/",
            json={"results": [], "pagination": {"next": None}},
            params=params,
        )
    aioclient_mock.get(f"{BASE_URL}/api/v1/history/", json={"results": []})

    first = await coordinator._async_update_data()
    assert first["source"] == "live"
    assert json.loads((tmp_path / "last_good.json").read_text())["source"] == "live"

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE_URL}/api/v1/calendar/", status=500)
    cached = await coordinator._async_update_data()
    assert cached["source"] == "cache"
    assert cached["results"]["all"]["count"] == 2
    assert API_KEY not in caplog.text


async def test_update_raises_auth_failure_without_cache(hass, aioclient_mock, tmp_path):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    coordinator._cache_file = str(tmp_path / "last_good.json")
    aioclient_mock.get(f"{BASE_URL}/api/v1/calendar/", status=401)
    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._async_update_data()
    assert not (tmp_path / "last_good.json").exists()


async def test_update_raises_update_failed_without_cache(hass, aioclient_mock, tmp_path):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    coordinator._cache_file = str(tmp_path / "last_good.json")
    aioclient_mock.get(f"{BASE_URL}/api/v1/calendar/", status=500)
    aioclient_mock.get(f"{BASE_URL}/api/v1/media/tv/", status=500)
    aioclient_mock.get(f"{BASE_URL}/api/v1/history/", status=500)
    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()


async def test_history_failure_does_not_break_update(hass, aioclient_mock, tmp_path):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    coordinator._cache_file = str(tmp_path / "last_good.json")
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/calendar/",
        json={"results": calendar_payload()["results"]},
    )
    aioclient_mock.get(f"{BASE_URL}/api/v1/history/", status=500)
    for params in (
        {"status": 0, "limit": 200},
        {"status": 1, "limit": 200},
        {"status": 0, "limit": 200, "offset": 0},
        {"status": 1, "limit": 200, "offset": 0},
        {"status": 2, "limit": 200, "offset": 0},
        {"status": 3, "limit": 200, "offset": 0},
        {"status": 4, "limit": 200, "offset": 0},
        {"progress": "not_caught_up", "limit": 200, "offset": 0},
    ):
        aioclient_mock.get(
            f"{BASE_URL}/api/v1/media/tv/",
            json={"results": [], "pagination": {"next": None}},
            params=params,
        )
    data = await coordinator._async_update_data()
    assert data["history"] == []
    assert data["results"]["all"]["count"] == 2


async def test_watch_paths_quote_media_ids(hass):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._request = AsyncMock()
    await coordinator.async_watch_episode("2912", 1, 2, source="tmdb")
    path = coordinator._request.await_args.args[1]
    assert path == "/api/v1/media/tv/tmdb/2912/1/episodes/2/watch/"
    with pytest.raises(ValueError):
        await coordinator.async_watch_episode("../../secret", 1, 2)
    with pytest.raises(ValueError):
        await coordinator.async_watch_episode("2912", 1, 2, source="tmdb/../x")


async def test_cache_io_is_sent_to_the_executor(hass, tmp_path):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator._cache_file = str(tmp_path / "cache.json")
    original = hass.async_add_executor_job
    calls = []

    def wrapper(*args):
        calls.append(args)
        return original(*args)

    hass.async_add_executor_job = wrapper
    try:
        await coordinator._save_cache({"source": "live", "results": {}})
        assert (tmp_path / "cache.json").exists()
        loaded = await coordinator._load_cache()
        assert loaded == {"source": "live", "results": {}}
        assert len(calls) == 2
    finally:
        hass.async_add_executor_job = original


async def test_fetch_not_caught_up_paginates(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={
            "results": [{"item": {"media_id": "1"}}, {"item": {}}],
            "pagination": {"next": "next"},
        },
        params={"progress": "not_caught_up", "limit": 200, "offset": 0},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={
            "results": [{"item": {"media_id": "2"}}],
            "pagination": {"next": None},
        },
        params={"progress": "not_caught_up", "limit": 200, "offset": 200},
    )
    assert await coordinator._fetch_not_caught_up_media_ids() == {"1", "2"}


async def test_fetch_history_handles_grouped_entries(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/history/",
        json={
            "results": [
                {"item": {"media_id": "1"}},
                {"entries": [{"item": {"media_id": "2"}}, {"item": {}}]},
            ]
        },
    )
    assert await coordinator._fetch_history_media_ids() == {"1", "2"}


async def test_next_episode_fetch_skips_rewatches_and_missing_dates(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={
            "results": [
                {
                    "item": {"media_id": "1", "title": "Skip"},
                    "next_episode": {"is_rewatch": True, "air_date": "2026-12-03"},
                },
                {
                    "item": {"media_id": "2", "title": "No date"},
                    "next_episode": {"season_number": 1, "episode_number": 1},
                },
                {
                    "item": {"media_id": "3", "title": "Keep"},
                    "next_episode": {
                        "season_number": 1,
                        "episode_number": 2,
                        "air_date": "2026-12-03T23:00:00Z",
                    },
                },
            ]
        },
        params={"status": 0, "limit": 200},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        json={"results": []},
        params={"status": 1, "limit": 200},
    )
    events = await coordinator._fetch_next_episode_events()
    assert len(events) == 1
    assert events[0]["item"]["title"] == "Keep"


async def test_next_episode_fetch_tolerates_server_error(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        status=500,
        params={"status": 0, "limit": 200},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        status=500,
        params={"status": 1, "limit": 200},
    )
    assert await coordinator._fetch_next_episode_events() == []


def test_write_cache_oserror_is_logged(tmp_path, caplog):
    coordinator = _coordinator(None)
    coordinator._cache_file = str(tmp_path / "missing" / "cache.json")
    with patch(
        "custom_components.floppy.coordinator.os.makedirs",
        side_effect=OSError("denied"),
    ):
        coordinator._write_cache({"a": 1})
    assert "Could not write Floppy cache" in caplog.text


async def test_playback_coordinator_progress_failure_falls_back(hass, aioclient_mock):
    from custom_components.floppy.coordinator import FloppyPlaybackCoordinator

    coordinator = FloppyPlaybackCoordinator(hass, _Entry())
    coordinator._session = None
    aioclient_mock.get(f"{BASE_URL}/api/v1/playback/now-playing/", json={"active": False})
    aioclient_mock.get(f"{BASE_URL}/api/v1/playback/progress/", status=500)
    data = await coordinator._async_update_data()
    assert data["progress"] == {"results": []}


async def test_playback_coordinator_auth_failure(hass, aioclient_mock):
    from custom_components.floppy.coordinator import FloppyPlaybackCoordinator

    coordinator = FloppyPlaybackCoordinator(hass, _Entry())
    coordinator._session = None
    aioclient_mock.get(f"{BASE_URL}/api/v1/playback/now-playing/", status=401)
    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._async_update_data()


async def test_next_episode_fetch_raises_auth_failure(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        status=401,
        params={"status": 0, "limit": 200},
    )
    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._fetch_next_episode_events()


def test_build_episodes_projects_movie_identity():
    coordinator = _coordinator(None)
    coordinator.url = "http://floppy.example"
    future = (datetime.now(UTC) + timedelta(days=2)).replace(microsecond=0)
    episodes = coordinator._build_episodes(
        [
            {
                "item": {
                    "media_id": "603",
                    "media_type": "movie",
                    "source": "tmdb",
                    "title": "The Matrix",
                    "release_datetime": future.isoformat(),
                }
            }
        ]
    )
    assert episodes[0]["media_type"] == "movie"
    assert episodes[0]["source"] == "tmdb"
    assert episodes[0]["uid"] == "floppy:movie:tmdb:603"


async def test_fetch_history_paginates(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/history/",
        json={
            "results": [{"item": {"media_id": "1"}}],
            "pagination": {"next": "page-2"},
        },
        params={"limit": 200, "offset": 0, "flat": 1},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/history/",
        json={
            "results": [{"item": {"media_id": "2"}}],
            "pagination": {"next": None},
        },
        params={"limit": 200, "offset": 200, "flat": 1},
    )
    history = await coordinator._fetch_history()
    assert [row["item"]["media_id"] for row in history["results"]] == ["1", "2"]


async def test_fetch_history_media_ids_logs_failure(caplog):
    coordinator = _coordinator(None)
    coordinator._fetch_history = AsyncMock(side_effect=RuntimeError("boom"))
    assert await coordinator._fetch_history_media_ids() == set()
    assert "Could not fetch watch history" in caplog.text


async def test_fetch_collection_paginates(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/movie/",
        json={
            "results": [{"item": {"media_id": "1"}}],
            "pagination": {"next": "page-2"},
        },
        params={"limit": 200, "offset": 0},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/movie/",
        json={
            "results": [{"item": {"media_id": "2"}}],
            "pagination": {"next": None},
        },
        params={"limit": 200, "offset": 200},
    )
    assert await coordinator._fetch_collection("movie") == [
        {"item": {"media_id": "1"}},
        {"item": {"media_id": "2"}},
    ]


async def test_fetch_collections_propagates_auth_failure(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        status=401,
        params={"limit": 200, "offset": 0},
    )
    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._fetch_collections()


async def test_fetch_collections_tolerates_one_library_error(hass, aioclient_mock):
    coordinator = _coordinator(None)
    coordinator.hass = hass
    coordinator.url = BASE_URL
    coordinator.api_key = API_KEY
    coordinator._session = None
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/tv/",
        status=500,
        params={"limit": 200, "offset": 0},
    )
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/media/movie/",
        json={"results": [], "pagination": {"next": None}},
        params={"limit": 200, "offset": 0},
    )
    collections = await coordinator._fetch_collections()
    assert collections["tv"] == []
    assert collections["movie"] == []
    assert collections["book"] == []
