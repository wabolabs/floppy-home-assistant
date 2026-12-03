"""End-to-end-ish setup tests for the Floppy integration."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

from homeassistant.components.calendar import CalendarEntity
from homeassistant.const import STATE_IDLE, STATE_PLAYING
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_component import DATA_INSTANCES

from custom_components.floppy.const import DOMAIN

from conftest import API_KEY, BASE_URL


async def test_setup_creates_entities_and_states(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("calendar.floppy_calendar") is not None
    assert hass.states.get("sensor.floppy_upcoming_episodes") is not None
    assert hass.states.get("sensor.floppy_next_episode") is not None
    assert hass.states.get("sensor.floppy_continue_watching") is not None
    assert hass.states.get("sensor.floppy_recent_history") is not None
    assert hass.states.get("sensor.floppy_tv_library") is not None
    assert hass.states.get("sensor.floppy_movie_library") is not None
    assert hass.states.get("sensor.floppy_next_movie") is not None
    assert hass.states.get("sensor.floppy_book_library") is not None
    assert hass.states.get("media_player.floppy_now_playing") is not None

    upcoming = hass.states.get("sensor.floppy_upcoming_episodes")
    assert upcoming.state == "2"
    assert upcoming.attributes["count"] == 2
    assert upcoming.attributes["source"] == "live"
    assert upcoming.attributes["base_url"] == BASE_URL
    assert len(upcoming.attributes["results"]) == 2
    assert len(upcoming.attributes["data"]) == 2
    assert upcoming.attributes["data"][0]["title"] in {"Jeopardy!", "The Gilded Age"}
    assert upcoming.attributes["data"][0]["episode"].startswith("S")

    next_episode = hass.states.get("sensor.floppy_next_episode")
    assert next_episode.state.startswith("Jeopardy! - S43E57")
    assert next_episode.attributes["media_id"] == "2912"
    assert next_episode.attributes["url"].startswith(BASE_URL)

    continue_watching = hass.states.get("sensor.floppy_continue_watching")
    assert continue_watching.state == "1"
    assert continue_watching.attributes["results"][0]["position_seconds"] == 300

    history = hass.states.get("sensor.floppy_recent_history")
    assert history.state == "1"

    tv_library = hass.states.get("sensor.floppy_tv_library")
    assert tv_library.state == "2"
    assert tv_library.attributes["by_status"] == {"in_progress": 2}
    assert tv_library.attributes["results"][0]["url"].startswith(BASE_URL)

    movie_library = hass.states.get("sensor.floppy_movie_library")
    assert movie_library.state == "1"
    assert movie_library.attributes["results"][0]["title"] == "The Matrix"

    next_movie = hass.states.get("sensor.floppy_next_movie")
    assert next_movie.state == "The Matrix"
    assert next_movie.attributes["media_id"] == "603"
    assert next_movie.attributes["media_type"] == "movie"

    now_playing = hass.states.get("media_player.floppy_now_playing")
    assert now_playing.state == STATE_PLAYING
    assert now_playing.attributes["media_title"] == "Jeopardy!"
    assert now_playing.attributes["media_position"] == 300
    assert now_playing.attributes["media_duration"] == 1800

    registry = er.async_get(hass)
    unique_ids = {
        entry.unique_id
        for entry in er.async_entries_for_config_entry(registry, config_entry.entry_id)
    }
    assert f"{config_entry.entry_id}_calendar" in unique_ids
    assert f"{config_entry.entry_id}_all" in unique_ids


async def test_calendar_entity_returns_upcoming_events(hass, mock_floppy, config_entry):
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    entity = hass.data[DATA_INSTANCES]["calendar"].get_entity("calendar.floppy_calendar")
    assert isinstance(entity, CalendarEntity)
    assert entity.event is not None
    assert "Jeopardy!" in entity.event.summary

    start = datetime.now(UTC) - timedelta(days=1)
    end = datetime.now(UTC) + timedelta(days=10)
    events = await entity.async_get_events(hass, start, end)
    assert len(events) == 2
    assert {event.summary for event in events} == {
        "Jeopardy! · S43E57",
        "The Gilded Age · S04E06",
    }


async def test_no_now_playing_is_idle(hass, aioclient_mock, config_entry):
    aioclient_mock.get(f"{BASE_URL}/api/v1/calendar/", json={"results": []})
    for params in (
        {"status": 0, "limit": 200, "offset": 0},
        {"status": 1, "limit": 200, "offset": 0},
    ):
        aioclient_mock.get(
            f"{BASE_URL}/api/v1/media/tv/",
            json={"results": [], "pagination": {"next": None}},
            params=params,
        )
    aioclient_mock.get(f"{BASE_URL}/api/v1/playback/now-playing/", json={"active": False})
    aioclient_mock.get(f"{BASE_URL}/api/v1/playback/progress/", json={"results": []})

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("media_player.floppy_now_playing").state == STATE_IDLE
    assert hass.states.get("sensor.floppy_upcoming_episodes").state == "0"


async def test_unload_removes_runtime(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.entry_id in hass.data[DOMAIN]

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.entry_id not in hass.data.get(DOMAIN, {})
    state = hass.states.get("sensor.floppy_upcoming_episodes")
    assert state is None or state.state == "unavailable"


def test_recorder_unrecorded_attributes_are_declared():
    from custom_components.floppy.sensor import (
        FloppyContinueWatchingSensor,
        FloppyRecentHistorySensor,
        FloppyUpcomingSensor,
    )

    assert "results" in FloppyUpcomingSensor._unrecorded_attributes
    assert "data" in FloppyUpcomingSensor._unrecorded_attributes
    assert "results" in FloppyContinueWatchingSensor._unrecorded_attributes
    assert "results" in FloppyRecentHistorySensor._unrecorded_attributes


async def test_setup_sends_api_key(hass, mock_floppy, config_entry):
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    calendar_calls = [
        call
        for call in mock_floppy.mock_calls
        if call[0].upper() == "GET" and "calendar" in str(call[1])
    ]
    assert calendar_calls
    assert calendar_calls[0][3]["X-API-Key"] == API_KEY


async def test_calendar_keeps_past_events_for_month_navigation(hass, aioclient_mock, config_entry):
    now = datetime.now(UTC).replace(microsecond=0)
    event_date = now - timedelta(days=2)
    stale_item_date = now + timedelta(days=30)
    aioclient_mock.get(
        f"{BASE_URL}/api/v1/calendar/",
        json={
            "results": [
                {
                    "datetime": event_date.isoformat(),
                    "item": {
                        "media_id": "2912",
                        "media_type": "episode",
                        "source": "tmdb",
                        "title": "Jeopardy!",
                        "season_number": 43,
                        "episode_number": 57,
                        "release_datetime": stale_item_date.isoformat(),
                        "runtime_minutes": 30,
                    },
                }
            ]
        },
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
    aioclient_mock.get(f"{BASE_URL}/api/v1/playback/now-playing/", json={"active": False})
    aioclient_mock.get(f"{BASE_URL}/api/v1/playback/progress/", json={"results": []})

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    # The card remains upcoming-only, while the calendar can navigate back.
    assert hass.states.get("sensor.floppy_upcoming_episodes").state == "0"
    assert hass.states.get("sensor.floppy_upcoming_unwatched_aired").state == "1"

    entity = hass.data[DATA_INSTANCES]["calendar"].get_entity("calendar.floppy_calendar")
    events = await entity.async_get_events(hass, now - timedelta(days=5), now + timedelta(days=1))
    assert len(events) == 1
    assert events[0].summary == "Jeopardy! · S43E57"
    assert entity.event is None


async def test_serve_card_missing_file_logs_and_returns(hass, caplog):
    import custom_components.floppy as floppy

    floppy._CARD_SERVED = False
    with patch("custom_components.floppy.os.path.isfile", return_value=False):
        await floppy.async_serve_card(hass)
    assert "Bundled Floppy card is missing" in caplog.text

    floppy._CARD_SERVED = True
    with patch("custom_components.floppy.os.path.isfile") as isfile:
        await floppy.async_serve_card(hass)
    isfile.assert_not_called()
    floppy._CARD_SERVED = False


async def test_serve_card_revalidates_after_updates(hass):
    import custom_components.floppy as floppy

    from types import SimpleNamespace

    floppy._CARD_SERVED = False
    register = AsyncMock()
    with patch.object(hass, "http", SimpleNamespace(async_register_static_paths=register)):
        await floppy.async_serve_card(hass)
    paths = register.await_args.args[0]
    assert paths[0].cache_headers is False
    floppy._CARD_SERVED = False


async def test_reload_entry_calls_config_entry_reload(hass, mock_floppy, config_entry):
    from custom_components.floppy import async_reload_entry

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    with patch.object(hass.config_entries, "async_reload", new_callable=AsyncMock) as reload:
        await async_reload_entry(hass, config_entry)
    reload.assert_awaited_once_with(config_entry.entry_id)


async def test_coordinator_base_url(hass, mock_floppy, config_entry):
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.runtime_data.base_url == BASE_URL
