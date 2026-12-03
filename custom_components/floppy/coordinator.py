"""DataUpdateCoordinator for the Floppy integration."""

from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .util import is_all_day, parse_datetime, quote_path_segment
from .const import (
    API_CALENDAR,
    API_MEDIA_TV,
    COLLECTION_TYPES,
    CONF_API_KEY,
    CONF_SCAN_INTERVAL,
    CONF_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    HISTORY_LIMIT,
    HISTORY_MAX_PAGES,
    LOGGER,
    MODE_ALL,
    MODE_NOT_CAUGHT_UP,
    STATUS_MODES,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


_PAGE_LIMIT = 200
_MAX_PAGES_PER_STATUS = 5
_TIMEOUT = 15


def _absolute_url(base_url: str, path: str) -> str:
    """Build a safe absolute URL from a Floppy path or absolute URL."""
    if not path:
        return ""
    if path.startswith("/"):
        return f"{base_url}{path}"
    if path.startswith(("http://", "https://")):
        return path
    return ""


class FloppyUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch upcoming episodes and library statuses from Floppy."""

    config_entry: FloppyConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: FloppyConfigEntry) -> None:
        """Initialize the coordinator."""
        interval = int(
            config_entry.options.get(
                CONF_SCAN_INTERVAL,
                config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            )
        )
        super().__init__(
            hass=hass,
            logger=LOGGER,
            name=DOMAIN,
            update_interval=timedelta(minutes=interval),
        )
        self.config_entry = config_entry
        self.url = config_entry.data[CONF_URL].rstrip("/")
        self.api_key = config_entry.data[CONF_API_KEY]
        self._session = None
        self._cache_file = os.path.join(hass.config.path(DOMAIN), "last_good.json")

    @property
    def base_url(self) -> str:
        """Normalized base URL without trailing slash."""
        return self.url

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
    ) -> Any:
        """Perform an authenticated request against the Floppy API."""
        if self._session is None:
            self._session = async_get_clientsession(self.hass)
        resp = await self._session.request(
            method,
            self.url + path,
            params=params,
            json=body,
            headers={"X-API-Key": self.api_key},
            timeout=_TIMEOUT,
        )
        if resp.status in (401, 403):
            raise ConfigEntryAuthFailed("Floppy rejected the API key")
        if resp.status >= 400:
            raise UpdateFailed(f"Floppy API returned HTTP {resp.status}")
        if resp.status == 204:
            return None
        raw = await resp.text()
        return json.loads(raw) if raw.strip() else None

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return await self._request("GET", path, params=params)

    async def async_watch_episode(
        self, media_id: str, season: int, episode: int, source: str = "tmdb"
    ) -> None:
        await self._request(
            "POST",
            "/api/v1/media/tv/"
            f"{quote_path_segment(source)}/{quote_path_segment(media_id)}/"
            f"{int(season)}/episodes/{int(episode)}/watch/",
        )

    async def async_unwatch_episode(
        self, media_id: str, season: int, episode: int, source: str = "tmdb"
    ) -> None:
        await self._request(
            "DELETE",
            "/api/v1/media/tv/"
            f"{quote_path_segment(source)}/{quote_path_segment(media_id)}/"
            f"{int(season)}/episodes/{int(episode)}/watch/",
        )

    async def async_watch_movie(
        self,
        media_id: str,
        source: str = "tmdb",
        external_id: str | None = None,
    ) -> None:
        """Mark a movie watched."""
        body = {"external_id": external_id} if external_id else None
        await self._request(
            "POST",
            f"/api/v1/media/movie/{quote_path_segment(source)}/"
            f"{quote_path_segment(media_id)}/watch/",
            body=body,
        )

    async def async_unwatch_movie(
        self,
        media_id: str,
        source: str = "tmdb",
        external_id: str | None = None,
    ) -> None:
        """Remove the most recent movie play, or a specific external id."""
        params = {"external_id": external_id} if external_id else None
        await self._request(
            "DELETE",
            f"/api/v1/media/movie/{quote_path_segment(source)}/"
            f"{quote_path_segment(media_id)}/watch/",
            params=params,
        )

    async def async_set_podcast_progress(
        self,
        episode_uuid: str,
        position_seconds: int,
        completed: bool | None = None,
    ) -> None:
        """Save a podcast episode resume position."""
        body: dict[str, Any] = {
            "media_type": "podcast",
            "ids": {"episode_uuid": episode_uuid},
            "position_seconds": int(position_seconds),
        }
        if completed is not None:
            body["completed"] = bool(completed)
        await self._request("PUT", "/api/v1/playback/progress/", body=body)

    async def async_set_progress(
        self,
        media_type: str,
        media_id: str,
        position_seconds: int,
        duration_seconds: int | None = None,
        season: int | None = None,
        episode: int | None = None,
        source: str = "tmdb",
        completed: bool | None = None,
    ) -> None:
        body: dict[str, Any] = {
            "media_type": media_type,
            "ids": {source: str(media_id)},
            "position_seconds": int(position_seconds),
        }
        if duration_seconds is not None:
            body["duration_seconds"] = int(duration_seconds)
        if media_type == "episode":
            body["season_number"] = int(season or 0)
            body["episode_number"] = int(episode or 0)
        if completed is not None:
            body["completed"] = bool(completed)
        await self._request("PUT", "/api/v1/playback/progress/", body=body)

    async def async_scrobble(
        self,
        action: str,
        media_type: str,
        media_id: str,
        title: str | None = None,
        position_seconds: int | None = None,
        duration_seconds: int | None = None,
        season: int | None = None,
        episode: int | None = None,
        source: str = "tmdb",
        completed: bool | None = None,
    ) -> None:
        body: dict[str, Any] = {
            "action": action,
            "media_type": media_type,
            "ids": {source: str(media_id)},
        }
        if title:
            body["title"] = title
        if position_seconds is not None:
            body["position_seconds"] = int(position_seconds)
        if duration_seconds is not None:
            body["duration_seconds"] = int(duration_seconds)
        if media_type == "episode":
            body["season_number"] = int(season or 0)
            body["episode_number"] = int(episode or 0)
        if completed is not None:
            body["completed"] = bool(completed)
        await self._request("POST", "/api/v1/scrobble", body=body)

    async def _fetch_status_media_ids(self, status: int) -> set[str]:
        """Return the media_ids that have the given library status."""
        ids: set[str] = set()
        offset = 0
        for _page in range(_MAX_PAGES_PER_STATUS):
            page = await self._get(
                API_MEDIA_TV,
                {"status": status, "limit": _PAGE_LIMIT, "offset": offset},
            )
            for entry in page.get("results", []):
                media_id = (entry.get("item") or {}).get("media_id")
                if media_id:
                    ids.add(str(media_id))
            pagination = page.get("pagination") or {}
            nxt = pagination.get("next")
            if nxt is None:
                break
            offset += _PAGE_LIMIT
        return ids

    async def _fetch_not_caught_up_media_ids(self) -> set[str]:
        """Return the media_ids that are on a not-caught-up list."""
        ids: set[str] = set()
        offset = 0
        for _page in range(_MAX_PAGES_PER_STATUS):
            page = await self._get(
                API_MEDIA_TV,
                {"progress": "not_caught_up", "limit": _PAGE_LIMIT, "offset": offset},
            )
            for entry in page.get("results", []):
                media_id = (entry.get("item") or {}).get("media_id")
                if media_id:
                    ids.add(str(media_id))
            pagination = page.get("pagination") or {}
            nxt = pagination.get("next")
            if nxt is None:
                break
            offset += _PAGE_LIMIT
        return ids

    async def _fetch_history(self) -> dict[str, Any]:
        """Fetch all available history pages."""
        results: list[dict[str, Any]] = []
        offset = 0
        for _page in range(HISTORY_MAX_PAGES):
            page = await self._get(
                "/api/v1/history/",
                {"limit": HISTORY_LIMIT, "offset": offset, "flat": 1},
            )
            results.extend(page.get("results") or [])
            if (page.get("pagination") or {}).get("next") is None:
                break
            offset += HISTORY_LIMIT
        return {"results": results}

    async def _fetch_history_media_ids(self, history: dict[str, Any] | None = None) -> set[str]:
        """Return the media_ids of recently watched episodes."""
        ids: set[str] = set()
        try:
            if history is None:
                history = await self._fetch_history()
            for entry in history.get("results", []):
                if "entries" in entry:
                    entries = entry.get("entries") or []
                else:
                    entries = [entry]
                for item_entry in entries:
                    item = item_entry.get("item") or {}
                    media_id = item.get("media_id")
                    if media_id:
                        ids.add(str(media_id))
        except Exception as exception:  # noqa: BLE001
            LOGGER.warning("Could not fetch watch history: %s", exception)
        return ids

    async def _fetch_collection(self, media_type: str) -> list[dict[str, Any]]:
        """Fetch all pages of one library media type."""
        results: list[dict[str, Any]] = []
        offset = 0
        for _page in range(HISTORY_MAX_PAGES):
            page = await self._get(
                f"/api/v1/media/{media_type}/",
                {"limit": HISTORY_LIMIT, "offset": offset},
            )
            results.extend(page.get("results") or [])
            if (page.get("pagination") or {}).get("next") is None:
                break
            offset += HISTORY_LIMIT
        return results

    async def _fetch_collections(self) -> dict[str, list[dict[str, Any]]]:
        """Fetch the TV and movie libraries without failing the whole update."""
        collections: dict[str, list[dict[str, Any]]] = {}
        for media_type in COLLECTION_TYPES:
            try:
                collections[media_type] = await self._fetch_collection(media_type)
            except ConfigEntryAuthFailed:
                raise
            except Exception as exception:  # noqa: BLE001
                LOGGER.warning("Could not fetch Floppy %s library: %s", media_type, exception)
                collections[media_type] = []
        return collections

    async def _fetch_next_episode_events(self) -> list[dict[str, Any]]:
        """Build calendar-like events from each tracked show's next episode.

        Floppy's calendar can be sparse or stale for daily shows, while the
        media list carries a next_episode object with an air date. Use it as a
        supplement; the calendar entries still win when they are present.
        """
        events: list[dict[str, Any]] = []
        for status in (0, 1):  # Planning, In progress
            try:
                page = await self._get(API_MEDIA_TV, {"status": status, "limit": _PAGE_LIMIT})
            except ConfigEntryAuthFailed:
                raise
            except Exception as exception:  # noqa: BLE001
                LOGGER.warning("Could not fetch Floppy next episodes: %s", exception)
                continue
            for entry in page.get("results", []):
                item = entry.get("item") or {}
                nxt = entry.get("next_episode") or {}
                if not nxt or nxt.get("is_rewatch"):
                    continue
                air_date = nxt.get("air_date")
                if not air_date:
                    continue
                events.append(
                    {
                        "item": {
                            **item,
                            "media_type": "episode",
                            "season_number": nxt.get("season_number"),
                            "episode_number": nxt.get("episode_number"),
                            "release_datetime": air_date,
                            "title": item.get("title") or item.get("localized_title"),
                            "image": nxt.get("image") or item.get("image"),
                            "url": nxt.get("url") or item.get("url"),
                            "synopsis": item.get("synopsis"),
                            "runtime_minutes": item.get("runtime_minutes"),
                        }
                    }
                )
        return events

    def _build_episodes(
        self,
        calendar_results: list[dict[str, Any]],
        include_past: bool = False,
    ) -> list[dict[str, Any]]:
        """Project Floppy calendar events to compact, stable episode dicts."""
        now = datetime.now().astimezone()
        episodes: list[dict[str, Any]] = []
        seen: set[tuple[str, Any, Any]] = set()
        for event in calendar_results:
            item = event.get("item") or {}
            # The calendar event's own datetime is the authoritative release
            # slot. Item release_datetime can be stale metadata from the
            # provider and would place the event in the wrong month.
            event_dt = parse_datetime(
                event.get("datetime")
                or item.get("release_datetime")
                or item.get("release_date")
                or item.get("air_date")
            )
            if event_dt is None:
                continue
            local_dt = event_dt.astimezone(now.tzinfo)
            all_day = is_all_day(event_dt)
            if not include_past:
                if all_day and local_dt.date() < now.date():
                    continue
                if not all_day and event_dt < now:
                    continue
            media_id = str(item.get("media_id") or "")
            season = item.get("season_number")
            episode = item.get("episode_number")
            key = (media_id, season, episode)
            if key in seen:
                continue
            seen.add(key)
            title = item.get("title") or item.get("localized_title") or "Unknown"
            episode_url = item.get("url") or ""
            uid = (
                f"floppy:{item.get('media_type') or 'tv'}:{item.get('source') or 'tmdb'}:{media_id}"
            )
            if season is not None and episode is not None:
                uid += f":s{season}e{episode}"
            episodes.append(
                {
                    "media_id": media_id,
                    "uid": uid,
                    "media_type": item.get("media_type") or "tv",
                    "source": item.get("source") or "tmdb",
                    "title": title,
                    "season": season,
                    "episode": episode,
                    "datetime": event_dt.isoformat(timespec="seconds"),
                    "date": local_dt.date().isoformat(),
                    "all_day": all_day,
                    "image": item.get("image") or "",
                    "synopsis": item.get("synopsis") or "",
                    "runtime_minutes": item.get("runtime_minutes"),
                    "url": _absolute_url(self.url, episode_url),
                }
            )
        return sorted(episodes, key=lambda e: (e["datetime"], e["title"]))

    def _filter_episodes(
        self,
        episodes: list[dict[str, Any]],
        mode: str,
        status_sets: dict[str, set[str]],
    ) -> list[dict[str, Any]]:
        """Filter upcoming episodes by a card mode."""
        if mode == MODE_ALL:
            return episodes
        if mode == MODE_NOT_CAUGHT_UP:
            allowed = status_sets.get(MODE_NOT_CAUGHT_UP, set())
            return [e for e in episodes if e["media_id"] in allowed]
        status = STATUS_MODES.get(mode)
        if status is None:
            return []
        allowed = status_sets.get(mode, set())
        return [e for e in episodes if e["media_id"] in allowed]

    def _read_cache(self) -> dict[str, Any] | None:
        """Read the last-good payload from disk (executor thread)."""
        try:
            with open(self._cache_file, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def _write_cache(self, data: dict[str, Any]) -> None:
        """Write the last-good payload to disk (executor thread)."""
        try:
            os.makedirs(os.path.dirname(self._cache_file), exist_ok=True)
            tmp = f"{self._cache_file}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=True)
            os.replace(tmp, self._cache_file)
        except OSError as exception:
            LOGGER.warning("Could not write Floppy cache: %s", exception)

    async def _load_cache(self) -> dict[str, Any] | None:
        """Load the last-good payload without blocking the event loop."""
        return await self.hass.async_add_executor_job(self._read_cache)

    async def _save_cache(self, data: dict[str, Any]) -> None:
        """Persist the last-good payload without blocking the event loop."""
        await self.hass.async_add_executor_job(self._write_cache, data)

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from Floppy."""
        try:
            calendar_result = await self._get(API_CALENDAR, {"limit": 200})
            next_events = await self._fetch_next_episode_events()
            try:
                history_result = await self._fetch_history()
            except Exception:  # noqa: BLE001
                history_result = {}
            source_events = [*next_events, *(calendar_result.get("results", []))]
            # Future episodes
            episodes = self._build_episodes(source_events, include_past=False)
            # All episodes (including past) for unwatched detection
            all_episodes = self._build_episodes(source_events, include_past=True)

            status_sets: dict[str, set[str]] = {}
            status_tasks = {
                mode: self._fetch_status_media_ids(status) for mode, status in STATUS_MODES.items()
            }
            status_tasks[MODE_NOT_CAUGHT_UP] = self._fetch_not_caught_up_media_ids()
            # Fetch watched history
            status_tasks["unwatched_aired"] = self._fetch_history_media_ids(history_result)
            results = await asyncio.gather(*status_tasks.values(), return_exceptions=True)
            for mode, result in zip(status_tasks, results, strict=False):
                if isinstance(result, Exception):
                    LOGGER.warning("Could not fetch Floppy status '%s': %s", mode, result)
                    continue
                status_sets[mode] = result

            results_by_mode: dict[str, dict[str, Any]] = {
                mode: {
                    "count": 0,
                    "results": [],
                }
                for mode in self._all_modes()
            }
            # Add unwatched_aired mode
            results_by_mode["unwatched_aired"] = {"count": 0, "results": []}

            for mode, entry in results_by_mode.items():
                if mode == "unwatched_aired":
                    # Filter: past episodes not in watched history
                    watched = status_sets.get("unwatched_aired", set())
                    now = datetime.now().astimezone()
                    filtered = [
                        e
                        for e in all_episodes
                        if e["media_id"] not in watched
                        and datetime.fromisoformat(e["datetime"]) < now
                    ]
                else:
                    filtered = self._filter_episodes(episodes, mode, status_sets)
                entry["results"] = filtered
                entry["count"] = len(filtered)

            collections = await self._fetch_collections()
            data: dict[str, Any] = {
                "results": results_by_mode,
                # Full past+future projection used by the native calendar.
                # The per-mode results stay upcoming-only for the card.
                "library": all_episodes,
                "collections": collections,
                "base_url": self.url,
                "updated": datetime.now().astimezone().isoformat(timespec="seconds"),
                "source": "live",
                "history": history_result.get("results", []),
            }
            await self._save_cache(data)
            return data
        except ConfigEntryAuthFailed:
            raise
        except Exception as exception:
            LOGGER.exception("Floppy update failed")
            cached = await self._load_cache()
            if cached is None:
                raise UpdateFailed(f"Error communicating with Floppy: {exception}") from exception
            cached["source"] = "cache"
            return cached

    def _all_modes(self) -> tuple[str, ...]:
        """Return the modes exposed by this integration."""
        from .const import MODES

        return MODES


class FloppyPlaybackCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll now-playing and resume positions at a faster cadence."""

    def __init__(self, hass: HomeAssistant, config_entry: FloppyConfigEntry) -> None:
        super().__init__(
            hass=hass,
            logger=LOGGER,
            name=f"{DOMAIN}_playback",
            update_interval=timedelta(seconds=30),
        )
        self.config_entry = config_entry
        self.url = config_entry.data[CONF_URL].rstrip("/")
        self.api_key = config_entry.data[CONF_API_KEY]
        self._session = None

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        if self._session is None:
            self._session = async_get_clientsession(self.hass)
        resp = await self._session.get(
            self.url + path,
            params=params,
            headers={"X-API-Key": self.api_key},
            timeout=_TIMEOUT,
        )
        if resp.status in (401, 403):
            raise ConfigEntryAuthFailed("Floppy rejected the API key")
        if resp.status != 200:
            raise UpdateFailed(f"Floppy API returned HTTP {resp.status}")
        return await resp.json()

    async def _async_update_data(self) -> dict[str, Any]:
        now_playing = await self._get("/api/v1/playback/now-playing/")
        try:
            progress = await self._get("/api/v1/playback/progress/", {"limit": 20})
        except UpdateFailed:
            progress = {"results": []}
        return {"now_playing": now_playing, "progress": progress}


class FloppyConfigEntry(ConfigEntry[FloppyUpdateCoordinator]):
    """Typed config entry whose runtime_data is the data coordinator."""
