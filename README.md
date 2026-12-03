# Floppy for Home Assistant

[![Validate](https://github.com/wabolabs/floppy-home-assistant/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/wabolabs/floppy-home-assistant/actions/workflows/validate.yml)
[![Hassfest](https://github.com/wabolabs/floppy-home-assistant/actions/workflows/hassfest.yml/badge.svg?branch=main)](https://github.com/wabolabs/floppy-home-assistant/actions/workflows/hassfest.yml)
[![Marketplace validation](https://github.com/wabolabs/floppy-home-assistant/actions/workflows/hacs.yml/badge.svg?branch=main)](https://github.com/wabolabs/floppy-home-assistant/actions/workflows/hacs.yml)

A Home Assistant integration for [Floppy](https://github.com/dannyvfilms/Floppy), the self-hosted media tracker and diary.

![Floppy upcoming card](docs/images/upcoming-card.png)

*Preview with sample data.*

This repository is an independent Wabo Labs fork of
[`cronner/floppy-upcoming-card`](https://github.com/cronner/floppy-upcoming-card).
The original project provided the integration scaffold, upcoming-episode
sensors, and the Lovelace card. This fork keeps the useful parts while making the
integration suitable for general use.

> **Status:** early public-ready integration. Calendar, upcoming sensors,
> continue watching, history and now playing are implemented. Tracking services
> cover episode watches, resume positions and scrobbles. More Floppy resources
> are still being added.

## Features

- Native Home Assistant `calendar` entity with past and upcoming Floppy events
- Upcoming episode sensors by filter mode
- Continue-watching and recent-history sensors
- Read-only now-playing `media_player`
- Upcoming Media Card-compatible `data` attributes
- Bundled Lovelace card with grouped, list and series layouts
- Episode watch/unwatch, progress and scrobble services
- Last-good cache so the dashboard survives a Floppy outage
- API key stored in the Home Assistant config entry, never in the dashboard
- Config flow, options, reauthentication and diagnostics

## Installation

<!-- ha-marketplace:exclude-start -->
### Home Assistant 2026.11+ Marketplace

1. Open **Settings → Marketplace**.
2. Search for **Floppy for Home Assistant**.
3. Install it.
4. Go to **Settings → Devices & services → Add integration → Floppy**.
5. Enter your Floppy URL and API key.

The catalog listing is pending. Until it is approved, add
`https://github.com/wabolabs/floppy-home-assistant` through
**Settings → Marketplace → Add from link** and install it from there.

The Marketplace is the built-in successor to HACS. On Home Assistant 2026.10
and older, add the same URL as a custom repository in HACS instead.
<!-- ha-marketplace:exclude-end -->

The API key is under **Settings → Access & Tokens** in Floppy. A read-only
integration token with `catalog:read` and `watchlist:read` is sufficient for the
calendar and sensors. Add `progress:write`, `watchlist:write` and
`scrobble:write` if you want to use the write services.

## Bundled Lovelace card

The integration serves its card at:

```text
/floppy/static/floppy-upcoming-card.js
```

Add that URL as a **JavaScript Module** resource under
**Settings → Dashboards → Resources**, then add the card:

```yaml
type: custom:floppy-upcoming-card
mode: all
layout: grouped
title: Upcoming TV
columns: 3
max_episodes: 24
show_images: true
```

More examples, including the native calendar card and the flat-list layout, are
in [docs/dashboard.md](docs/dashboard.md).

## Entities

| Entity | Purpose |
|---|---|
| `calendar.floppy_calendar` | Floppy calendar events, including past months |
| `sensor.floppy_upcoming_episodes` | All upcoming episodes |
| `sensor.floppy_upcoming_in_progress` | Upcoming in-progress shows |
| `sensor.floppy_upcoming_not_caught_up` | Upcoming shows not caught up |
| `sensor.floppy_upcoming_planning` | Upcoming planning items |
| `sensor.floppy_upcoming_completed` | Upcoming completed shows |
| `sensor.floppy_upcoming_paused` | Upcoming paused shows |
| `sensor.floppy_upcoming_dropped` | Upcoming dropped shows |
| `sensor.floppy_upcoming_unwatched_aired` | Released but unwatched episodes |
| `sensor.floppy_next_episode` | Next episode |
| `sensor.floppy_tv_library` | TV library count with status breakdown |
| `sensor.floppy_movie_library` | Movie library count with status breakdown |
| `sensor.floppy_next_movie` | Most likely movie to resume |
| `sensor.floppy_<type>_library` | Book, game, music, podcast, comic, manga, anime and board-game libraries |
| `sensor.floppy_continue_watching` | Resume positions |
| `sensor.floppy_recent_history` | Recent plays |
| `media_player.floppy_now_playing` | Read-only now playing state |

The upcoming sensors expose both:
- `results` for the bundled card
- `data` for the Upcoming Media Card

See [docs/entities.md](docs/entities.md) for attributes.

## Services

| Service | Purpose |
|---|---|
| `floppy.watch_episode` | Mark an episode watched |
| `floppy.unwatch_episode` | Remove an episode play |
| `floppy.watch_movie` | Mark a movie watched |
| `floppy.unwatch_movie` | Remove a movie play |
| `floppy.set_progress` | Save a resume position |
| `floppy.set_podcast_progress` | Save a podcast episode resume position |
| `floppy.scrobble` | Send start/pause/stop playback |
| `floppy.refresh` | Refresh calendar, library and playback data |

Examples are in [docs/services.md](docs/services.md).

## Calendar card

```yaml
type: calendar
entities:
  - calendar.floppy_calendar
title: Upcoming TV
```

For a poster-rich view, use the bundled card or an Upcoming Media Card pointed at
`sensor.floppy_upcoming_episodes`.

## Documentation

- [Installation and configuration](docs/install.md)
- [Entities and attributes](docs/entities.md)
- [Services](docs/services.md)
- [Dashboard examples and the separate Floppy test dashboard](docs/dashboard.md)
- [Development, tests and releases](docs/development.md)
- [Test on a real Home Assistant instance](docs/local-testing.md)
- [Feature gaps and roadmap](docs/feature-gaps.md)
- [Marketplace publication checklist](docs/marketplace.md)

## Known limitations

- Floppy’s calendar can return season-level or repeated dates for daily shows.
  The card stays upcoming-only and supplements the calendar with each show’s
  `next_episode`; the native calendar also keeps past months so it can mirror
  Floppy’s calendar page. The upstream metadata remains the limit.
- Movies support calendar/history entries, progress, scrobbles and
  watch/unwatch, but there is no dedicated movie sensor or card yet. Music,
  podcasts, books and games are only surfaced through the calendar/history
  feeds. See [docs/feature-gaps.md](docs/feature-gaps.md).
- The integration has not yet had a public Marketplace release.

## Attribution

Based on [`cronner/floppy-upcoming-card`](https://github.com/cronner/floppy-upcoming-card),
Copyright (c) 2026 cronner, used under the MIT License. See `NOTICE` and
`LICENSE`.

## License

MIT
