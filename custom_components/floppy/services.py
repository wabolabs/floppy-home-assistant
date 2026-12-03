"""Services for the Floppy integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import DOMAIN
from .coordinator import FloppyUpdateCoordinator

_ENTRY_ID = vol.Optional("entry_id")
_MEDIA_ID = vol.Required("media_id")
_SOURCE = vol.Optional("source", default="tmdb")
_SEASON = vol.Required("season")
_EPISODE = vol.Required("episode")
_EXTERNAL_ID = vol.Optional("external_id")
_EPISODE_UUID = vol.Required("episode_uuid")

_SCHEMAS: dict[str, vol.Schema] = {
    "watch_episode": vol.Schema(
        {_ENTRY_ID: str, _MEDIA_ID: str, _SOURCE: str, _SEASON: int, _EPISODE: int}
    ),
    "unwatch_episode": vol.Schema(
        {_ENTRY_ID: str, _MEDIA_ID: str, _SOURCE: str, _SEASON: int, _EPISODE: int}
    ),
    "watch_movie": vol.Schema({_ENTRY_ID: str, _MEDIA_ID: str, _SOURCE: str, _EXTERNAL_ID: str}),
    "unwatch_movie": vol.Schema({_ENTRY_ID: str, _MEDIA_ID: str, _SOURCE: str, _EXTERNAL_ID: str}),
    "set_podcast_progress": vol.Schema(
        {
            _ENTRY_ID: str,
            _EPISODE_UUID: str,
            vol.Required("position_seconds"): int,
            vol.Optional("completed"): bool,
        }
    ),
    "set_progress": vol.Schema(
        {
            _ENTRY_ID: str,
            _MEDIA_ID: str,
            _SOURCE: str,
            vol.Required("media_type"): vol.In(["movie", "episode"]),
            vol.Required("position_seconds"): int,
            vol.Optional("duration_seconds"): int,
            vol.Optional("season"): int,
            vol.Optional("episode"): int,
            vol.Optional("completed"): bool,
        }
    ),
    "scrobble": vol.Schema(
        {
            _ENTRY_ID: str,
            _MEDIA_ID: str,
            _SOURCE: str,
            vol.Required("action"): vol.In(["start", "pause", "stop"]),
            vol.Required("media_type"): vol.In(["movie", "episode"]),
            vol.Optional("title"): str,
            vol.Optional("position_seconds"): int,
            vol.Optional("duration_seconds"): int,
            vol.Optional("season"): int,
            vol.Optional("episode"): int,
            vol.Optional("completed"): bool,
        }
    ),
    "refresh": vol.Schema({_ENTRY_ID: str}),
}


def _runtime(hass: HomeAssistant, entry_id: str | None) -> dict[str, Any]:
    entries = hass.data.get(DOMAIN, {})
    if entry_id:
        runtime = entries.get(entry_id)
        if runtime is None:
            raise HomeAssistantError(f"Unknown Floppy config entry: {entry_id}")
        return runtime
    if len(entries) == 1:
        return next(iter(entries.values()))
    if not entries:
        raise HomeAssistantError("Floppy is not configured")
    raise HomeAssistantError("Multiple Floppy entries are configured; pass entry_id")


def _coordinator(hass: HomeAssistant, call: ServiceCall) -> FloppyUpdateCoordinator:
    return _runtime(hass, call.data.get("entry_id"))["data"]


async def _call(hass: HomeAssistant, call: ServiceCall, action: str) -> None:
    coordinator = _coordinator(hass, call)
    try:
        if action in ("watch_movie", "unwatch_movie"):
            method = (
                coordinator.async_watch_movie
                if action == "watch_movie"
                else coordinator.async_unwatch_movie
            )
            await method(
                str(call.data["media_id"]),
                str(call.data["source"]),
                call.data.get("external_id"),
            )
        elif action in ("watch_episode", "unwatch_episode"):
            method = (
                coordinator.async_watch_episode
                if action == "watch_episode"
                else coordinator.async_unwatch_episode
            )
            await method(
                str(call.data["media_id"]),
                int(call.data["season"]),
                int(call.data["episode"]),
                str(call.data["source"]),
            )
        elif action == "set_podcast_progress":
            await coordinator.async_set_podcast_progress(
                str(call.data["episode_uuid"]),
                int(call.data["position_seconds"]),
                call.data.get("completed"),
            )
        elif action == "set_progress":
            if call.data["media_type"] == "episode" and (
                call.data.get("season") is None or call.data.get("episode") is None
            ):
                raise HomeAssistantError("season and episode are required for an episode")
            await coordinator.async_set_progress(
                media_type=str(call.data["media_type"]),
                media_id=str(call.data["media_id"]),
                position_seconds=int(call.data["position_seconds"]),
                duration_seconds=call.data.get("duration_seconds"),
                season=call.data.get("season"),
                episode=call.data.get("episode"),
                source=str(call.data["source"]),
                completed=call.data.get("completed"),
            )
        elif action == "scrobble":
            if call.data["media_type"] == "episode" and (
                call.data.get("season") is None or call.data.get("episode") is None
            ):
                raise HomeAssistantError("season and episode are required for an episode")
            await coordinator.async_scrobble(
                action=str(call.data["action"]),
                media_type=str(call.data["media_type"]),
                media_id=str(call.data["media_id"]),
                title=call.data.get("title"),
                position_seconds=call.data.get("position_seconds"),
                duration_seconds=call.data.get("duration_seconds"),
                season=call.data.get("season"),
                episode=call.data.get("episode"),
                source=str(call.data["source"]),
                completed=call.data.get("completed"),
            )
        elif action == "refresh":
            runtime = _runtime(hass, call.data.get("entry_id"))
            await runtime["data"].async_request_refresh()
            await runtime["playback"].async_request_refresh()
    except ValueError as error:
        raise HomeAssistantError(str(error)) from error
    except ConfigEntryAuthFailed as error:
        coordinator.config_entry.async_start_reauth(hass)
        raise HomeAssistantError(
            "Floppy rejected the API key; reauthentication was started"
        ) from error
    except UpdateFailed as error:
        raise HomeAssistantError(str(error)) from error


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register Floppy services once."""
    if hass.services.has_service(DOMAIN, "watch_episode"):
        return

    async def watch_episode(call: ServiceCall) -> None:
        await _call(hass, call, "watch_episode")

    async def unwatch_episode(call: ServiceCall) -> None:
        await _call(hass, call, "unwatch_episode")

    async def watch_movie(call: ServiceCall) -> None:
        await _call(hass, call, "watch_movie")

    async def unwatch_movie(call: ServiceCall) -> None:
        await _call(hass, call, "unwatch_movie")

    async def set_podcast_progress(call: ServiceCall) -> None:
        await _call(hass, call, "set_podcast_progress")

    async def set_progress(call: ServiceCall) -> None:
        await _call(hass, call, "set_progress")

    async def scrobble(call: ServiceCall) -> None:
        await _call(hass, call, "scrobble")

    async def refresh(call: ServiceCall) -> None:
        await _call(hass, call, "refresh")

    for name, handler in {
        "watch_episode": watch_episode,
        "unwatch_episode": unwatch_episode,
        "watch_movie": watch_movie,
        "unwatch_movie": unwatch_movie,
        "set_podcast_progress": set_podcast_progress,
        "set_progress": set_progress,
        "scrobble": scrobble,
        "refresh": refresh,
    }.items():
        hass.services.async_register(DOMAIN, name, handler, schema=_SCHEMAS[name])
