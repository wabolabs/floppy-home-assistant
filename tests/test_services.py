"""Service call, validation and payload tests."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
import voluptuous as vol
from homeassistant.exceptions import HomeAssistantError

from custom_components.floppy.const import DOMAIN
from custom_components.floppy.services import async_setup_services

from conftest import API_KEY, BASE_URL


def _requests(mock, method, fragment):
    return [
        call for call in mock.mock_calls if call[0].upper() == method and fragment in str(call[1])
    ]


async def test_services_register(hass):
    await async_setup_services(hass)
    for name in (
        "watch_episode",
        "unwatch_episode",
        "watch_movie",
        "unwatch_movie",
        "set_progress",
        "set_podcast_progress",
        "scrobble",
        "refresh",
    ):
        assert hass.services.has_service(DOMAIN, name)


async def test_watch_episode_payload(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.post(
        f"{BASE_URL}/api/v1/media/tv/tmdb/2912/43/episodes/57/watch/",
        status=204,
    )
    await hass.services.async_call(
        DOMAIN,
        "watch_episode",
        {"media_id": "2912", "season": 43, "episode": 57},
        blocking=True,
    )
    calls = _requests(mock_floppy, "POST", "/episodes/57/watch/")
    assert len(calls) == 1
    assert calls[0][3]["X-API-Key"] == API_KEY


async def test_unwatch_episode_uses_delete(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.delete(
        f"{BASE_URL}/api/v1/media/tv/tmdb/2912/43/episodes/57/watch/",
        status=204,
    )
    await hass.services.async_call(
        DOMAIN,
        "unwatch_episode",
        {"media_id": "2912", "season": 43, "episode": 57},
        blocking=True,
    )
    assert _requests(mock_floppy, "DELETE", "/episodes/57/watch/")


async def test_set_progress_movie_payload(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.put(f"{BASE_URL}/api/v1/playback/progress/", status=204)
    await hass.services.async_call(
        DOMAIN,
        "set_progress",
        {
            "media_id": "603",
            "media_type": "movie",
            "position_seconds": 120,
            "duration_seconds": 7200,
        },
        blocking=True,
    )
    call = _requests(mock_floppy, "PUT", "/api/v1/playback/progress/")[-1]
    body = call[2]
    assert body == {
        "media_type": "movie",
        "ids": {"tmdb": "603"},
        "position_seconds": 120,
        "duration_seconds": 7200,
    }


async def test_set_progress_episode_payload(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.put(f"{BASE_URL}/api/v1/playback/progress/", status=204)
    await hass.services.async_call(
        DOMAIN,
        "set_progress",
        {
            "media_id": "2912",
            "media_type": "episode",
            "position_seconds": 300,
            "season": 43,
            "episode": 57,
            "completed": True,
        },
        blocking=True,
    )
    body = _requests(mock_floppy, "PUT", "/api/v1/playback/progress/")[-1][2]
    assert body["season_number"] == 43
    assert body["episode_number"] == 57
    assert body["completed"] is True


async def test_set_progress_episode_requires_season_and_episode(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="season and episode"):
        await hass.services.async_call(
            DOMAIN,
            "set_progress",
            {
                "media_id": "2912",
                "media_type": "episode",
                "position_seconds": 300,
            },
            blocking=True,
        )
    assert not _requests(mock_floppy, "PUT", "/api/v1/playback/progress/")


async def test_scrobble_payload(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.post(f"{BASE_URL}/api/v1/scrobble", status=204)
    await hass.services.async_call(
        DOMAIN,
        "scrobble",
        {
            "action": "stop",
            "media_id": "2912",
            "media_type": "episode",
            "season": 43,
            "episode": 57,
            "position_seconds": 1700,
            "duration_seconds": 1800,
            "completed": False,
            "title": "Jeopardy!",
        },
        blocking=True,
    )
    body = _requests(mock_floppy, "POST", "/api/v1/scrobble")[-1][2]
    assert body["action"] == "stop"
    assert body["ids"] == {"tmdb": "2912"}
    assert body["title"] == "Jeopardy!"
    assert body["season_number"] == 43
    assert body["completed"] is False


async def test_scrobble_episode_requires_season_and_episode(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="season and episode"):
        await hass.services.async_call(
            DOMAIN,
            "scrobble",
            {"action": "start", "media_id": "2912", "media_type": "episode"},
            blocking=True,
        )


async def test_missing_required_fields_fail_schema(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN,
            "watch_episode",
            {"media_id": "2912", "season": 43},
            blocking=True,
        )


async def test_unsafe_media_id_is_rejected(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="invalid URL path segment"):
        await hass.services.async_call(
            DOMAIN,
            "watch_episode",
            {"media_id": "../../secret", "season": 1, "episode": 1},
            blocking=True,
        )
    assert not _requests(mock_floppy, "POST", "watch/")


async def test_refresh_calls_both_coordinators(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    before = len(_requests(mock_floppy, "GET", "/api/v1/calendar/"))
    await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)
    assert len(_requests(mock_floppy, "GET", "/api/v1/calendar/")) > before


async def test_unknown_entry_id(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="Unknown Floppy config entry"):
        await hass.services.async_call(
            DOMAIN,
            "refresh",
            {"entry_id": "missing"},
            blocking=True,
        )


async def test_multiple_entries_require_entry_id(hass):
    coordinator = AsyncMock()
    playback = AsyncMock()
    hass.data[DOMAIN] = {
        "one": {"data": coordinator, "playback": playback},
        "two": {"data": coordinator, "playback": playback},
    }
    await async_setup_services(hass)
    with pytest.raises(HomeAssistantError, match="Multiple Floppy entries"):
        await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)
    await hass.services.async_call(DOMAIN, "refresh", {"entry_id": "one"}, blocking=True)
    coordinator.async_request_refresh.assert_awaited_once()


async def test_auth_failure_starts_reauth(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.post(
        f"{BASE_URL}/api/v1/media/tv/tmdb/2912/43/episodes/57/watch/",
        status=401,
    )
    with pytest.raises(HomeAssistantError, match="reauthentication"):
        await hass.services.async_call(
            DOMAIN,
            "watch_episode",
            {"media_id": "2912", "season": 43, "episode": 57},
            blocking=True,
        )
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert any(
        flow["handler"] == DOMAIN
        and flow["context"].get("source") == "reauth"
        and flow["context"].get("entry_id") == config_entry.entry_id
        for flow in flows
    )


async def test_services_without_configuration(hass):
    hass.data[DOMAIN] = {}
    await async_setup_services(hass)
    with pytest.raises(HomeAssistantError, match="not configured"):
        await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)


async def test_service_update_failed_is_wrapped(hass):
    from homeassistant.helpers.update_coordinator import UpdateFailed

    coordinator = AsyncMock()
    coordinator.async_watch_episode.side_effect = UpdateFailed("server down")
    playback = AsyncMock()
    hass.data[DOMAIN] = {"one": {"data": coordinator, "playback": playback}}
    await async_setup_services(hass)
    with pytest.raises(HomeAssistantError, match="server down"):
        await hass.services.async_call(
            DOMAIN,
            "watch_episode",
            {"media_id": "1", "season": 1, "episode": 1},
            blocking=True,
        )


async def test_service_registration_is_idempotent(hass):
    await async_setup_services(hass)
    await async_setup_services(hass)
    assert hass.services.has_service(DOMAIN, "refresh")


async def test_watch_movie_payload(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.post(f"{BASE_URL}/api/v1/media/movie/tmdb/603/watch/", status=204)
    await hass.services.async_call(
        DOMAIN,
        "watch_movie",
        {"media_id": "603", "external_id": "movie-test-1"},
        blocking=True,
    )
    call = _requests(mock_floppy, "POST", "/api/v1/media/movie/tmdb/603/watch/")[-1]
    assert call[2] == {"external_id": "movie-test-1"}


async def test_unwatch_movie_payload(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.delete(
        f"{BASE_URL}/api/v1/media/movie/tmdb/603/watch/",
        status=204,
        params={"external_id": "movie-test-1"},
    )
    await hass.services.async_call(
        DOMAIN,
        "unwatch_movie",
        {"media_id": "603", "external_id": "movie-test-1"},
        blocking=True,
    )
    calls = _requests(mock_floppy, "DELETE", "/api/v1/media/movie/tmdb/603/watch/")
    assert calls
    assert "external_id=movie-test-1" in str(calls[-1][1])


async def test_watch_movie_rejects_unsafe_id(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="invalid URL path segment"):
        await hass.services.async_call(
            DOMAIN,
            "watch_movie",
            {"media_id": "../../etc/passwd"},
            blocking=True,
        )


async def test_set_podcast_progress_payload(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    mock_floppy.put(f"{BASE_URL}/api/v1/playback/progress/", status=200)
    await hass.services.async_call(
        DOMAIN,
        "set_podcast_progress",
        {
            "episode_uuid": "podcast-episode-1",
            "position_seconds": 1200,
            "completed": False,
        },
        blocking=True,
    )
    body = _requests(mock_floppy, "PUT", "/api/v1/playback/progress/")[-1][2]
    assert body == {
        "media_type": "podcast",
        "ids": {"episode_uuid": "podcast-episode-1"},
        "position_seconds": 1200,
        "completed": False,
    }
