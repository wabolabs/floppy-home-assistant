"""Shared fixtures for Floppy tests."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"

# pytest-homeassistant-custom-component ships its own `custom_components`
# package. Extend its path so Home Assistant's loader can find this repo's
# integration during tests.
import custom_components  # noqa: E402

from custom_components.floppy.const import CONF_API_KEY, CONF_URL, DOMAIN  # noqa: E402

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_CUSTOM_COMPONENTS = os.path.join(_REPO_ROOT, "custom_components")
if _REPO_CUSTOM_COMPONENTS not in custom_components.__path__:
    custom_components.__path__.append(_REPO_CUSTOM_COMPONENTS)

BASE_URL = "http://floppy.test:8000"
API_KEY = "test-api-key"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Make the Floppy integration discoverable in every test."""
    yield


def _iso(days: int, hour: int = 20) -> str:
    value = (datetime.now(UTC) + timedelta(days=days)).replace(
        hour=hour, minute=0, second=0, microsecond=0
    )
    return value.isoformat()


def calendar_payload() -> dict[str, Any]:
    """Return a small Floppy calendar response."""
    return {
        "results": [
            {
                "item": {
                    "media_id": "2912",
                    "media_type": "episode",
                    "source": "tmdb",
                    "title": "Jeopardy!",
                    "season_number": 43,
                    "episode_number": 57,
                    "release_datetime": _iso(1, 19),
                    "runtime_minutes": 30,
                    "image": "https://images.example/jeopardy.jpg",
                    "synopsis": "The quiz show.",
                    "url": "/details/tmdb/tv/2912",
                }
            },
            {
                "item": {
                    "media_id": "81723",
                    "media_type": "episode",
                    "source": "tmdb",
                    "title": "The Gilded Age",
                    "season_number": 4,
                    "episode_number": 6,
                    "release_datetime": _iso(2, 21),
                    "runtime_minutes": 60,
                    "url": "/details/tmdb/tv/81723",
                }
            },
        ]
    }


def media_page(status: int) -> dict[str, Any]:
    """Return a Floppy library page for a status."""
    items = {
        0: [{"item": {"media_id": "81723"}}],
        1: [{"item": {"media_id": "2912"}}],
    }.get(status, [])
    return {"results": items, "pagination": {"next": None}}


def history_payload() -> dict[str, Any]:
    """Return a small Floppy history response."""
    return {
        "results": [
            {
                "item": {
                    "media_id": "2912",
                    "title": "Jeopardy!",
                }
            }
        ]
    }


def now_playing_payload() -> dict[str, Any]:
    """Return an active now-playing response."""
    return {
        "active": True,
        "item": {
            "media_id": "2912",
            "media_type": "episode",
            "title": "Jeopardy!",
            "series_title": "Jeopardy!",
            "season_number": 43,
            "episode_number": 57,
            "position_seconds": 300,
            "duration_seconds": 1800,
            "image": "https://images.example/jeopardy.jpg",
            "url": "/details/tmdb/tv/2912",
        },
    }


@pytest.fixture
def mock_floppy(aioclient_mock):
    """Register the standard Floppy API responses."""
    base = BASE_URL
    aioclient_mock.get(
        f"{base}/api/v1/calendar/",
        json=calendar_payload(),
    )
    for status in (0, 1, 2, 3, 4):
        aioclient_mock.get(
            f"{base}/api/v1/media/tv/",
            json=media_page(status),
            params={"status": status, "limit": 200, "offset": 0},
        )
        aioclient_mock.get(
            f"{base}/api/v1/media/tv/",
            json=media_page(status),
            params={"status": status, "limit": 200},
        )
    aioclient_mock.get(
        f"{base}/api/v1/media/tv/",
        json={"results": [], "pagination": {"next": None}},
        params={"progress": "not_caught_up", "limit": 200, "offset": 0},
    )
    aioclient_mock.get(
        f"{base}/api/v1/media/tv/",
        json={
            "results": [
                {
                    "item": {
                        "media_id": "2912",
                        "title": "Jeopardy!",
                        "image": "https://images.example/jeopardy.jpg",
                        "url": "/details/tmdb/tv/2912",
                    },
                    "status": 1,
                    "progress": 0,
                },
                {
                    "item": {
                        "media_id": "81723",
                        "title": "The Gilded Age",
                        "url": "/details/tmdb/tv/81723",
                    },
                    "status": 1,
                    "progress": 0,
                },
            ],
            "pagination": {"next": None},
        },
        params={"limit": 200, "offset": 0},
    )
    aioclient_mock.get(
        f"{base}/api/v1/media/movie/",
        json={
            "results": [
                {
                    "item": {
                        "media_id": "603",
                        "title": "The Matrix",
                        "url": "/details/tmdb/movie/603",
                    },
                    "status": 1,
                    "progress": 0,
                }
            ],
            "pagination": {"next": None},
        },
        params={"limit": 200, "offset": 0},
    )
    for media_type in ("book", "game", "music", "podcast", "comic", "manga", "anime", "boardgame"):
        aioclient_mock.get(
            f"{base}/api/v1/media/{media_type}/",
            json={"results": [], "pagination": {"next": None}},
            params={"limit": 200, "offset": 0},
        )
    for media_type in (
        "book",
        "game",
        "music",
        "podcast",
        "comic",
        "manga",
        "anime",
        "boardgame",
    ):
        aioclient_mock.get(
            f"{base}/api/v1/media/{media_type}/",
            json={"results": [], "pagination": {"next": None}},
            params={"limit": 200, "offset": 0},
        )
    aioclient_mock.get(
        f"{base}/api/v1/history/",
        json=history_payload(),
    )
    aioclient_mock.get(
        f"{base}/api/v1/playback/now-playing/",
        json=now_playing_payload(),
    )
    aioclient_mock.get(
        f"{base}/api/v1/playback/progress/",
        json={"results": [{"media_id": "2912", "position_seconds": 300}]},
    )
    return aioclient_mock


@pytest.fixture
def config_entry(hass):
    """Add a configured Floppy entry to Home Assistant."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Floppy ({BASE_URL})",
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY, "scan_interval": 30},
        unique_id=BASE_URL,
    )
    entry.add_to_hass(hass)
    return entry
