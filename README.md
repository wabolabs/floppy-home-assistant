# Floppy for Home Assistant

A Home Assistant integration for [Floppy](https://github.com/dannyvfilms/Floppy), the self-hosted media tracker and diary.

This repository is an independent Wabo Labs fork of
[`cronner/floppy-upcoming-card`](https://github.com/cronner/floppy-upcoming-card).
The original project provided the Floppy integration scaffold, upcoming-episode
sensors, and the Lovelace card. This fork keeps the useful parts while making the
integration suitable for general use and eventual public release.

> **Status:** early fork. The calendar and upcoming-media sensors are the first
> focus. Broader Floppy coverage and Home Assistant quality work are in progress.

## Features

- Upcoming episodes from the Floppy calendar
- A native Home Assistant `calendar` entity
- Sensors for upcoming episodes by filter mode
- Upcoming Media Card-compatible `data` attributes
- A bundled Lovelace card with grouped-by-date and flat-list layouts
- Last-good data cache so the dashboard survives a Floppy outage
- API key stored in the Home Assistant config entry, never in the dashboard
- Config flow and options flow

## Installation

### HACS

1. Open HACS → three dots → **Custom repositories**.
2. Add `https://github.com/wabolabs/floppy-home-assistant` as an **Integration**.
3. Install **Floppy for Home Assistant**.
4. Restart Home Assistant.
5. Go to **Settings → Devices & services → Add integration → Floppy**.
6. Enter your Floppy URL and API key.

The API key is under **Settings → Access & Tokens** in Floppy. A read-only
integration token with `catalog:read` and `watchlist:read` is sufficient for the
current calendar/sensor features.

### Bundled Lovelace card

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

## Entities

The integration currently creates:

- `calendar.floppy_calendar` — upcoming episodes
- `sensor.floppy_upcoming_episodes` — all upcoming episodes
- `sensor.floppy_upcoming_in_progress`
- `sensor.floppy_upcoming_not_caught_up`
- `sensor.floppy_upcoming_planning`
- `sensor.floppy_upcoming_completed`
- `sensor.floppy_upcoming_paused`
- `sensor.floppy_upcoming_dropped`
- `sensor.floppy_upcoming_unwatched_aired`
- `sensor.floppy_next_episode`

Each upcoming sensor exposes episode data in the `results` attribute for the
bundled card. The `Next Episode` sensor exposes the next item as its state.

## Calendar card

The native calendar works without the bundled card:

```yaml
type: calendar
entities:
  - calendar.floppy_calendar
title: Upcoming TV
```

For a poster-rich view, use the bundled card or an Upcoming Media Card pointed at
`sensor.floppy_upcoming_episodes`.

## Card options

| Option | Default | Description |
|---|---|---|
| `entity` | auto | Sensor entity to read |
| `mode` | `all` | Filter mode |
| `layout` | `grouped` | `grouped` or `list` |
| `title` | `Upcoming TV` | Card title |
| `columns` | `3` | Date columns in grouped layout |
| `max_episodes` | unlimited | Maximum episodes shown |
| `show_images` | `true` | Show poster thumbnails |
| `image_size` | `52` | Poster width in pixels |
| `show_dates` | `true` | Show date labels |
| `show_date_header` | `true` | Show the current date line |
| `lang` | `auto` | `auto`, `da`, or `en` |
| `hide_when_empty` | `false` | Hide the card when empty |

## Known limitations

- The current Floppy calendar API can return season-level or repeated dates for
  daily shows. Date validation and all-day handling are being improved.
- The fork is currently TV/calendar-focused. Movies, now playing, history,
  statistics, lists and tracking services are planned.
- The integration has not yet had a public release.

## Development

The integration lives in `custom_components/floppy/`. The bundled card lives at
both `floppy-upcoming-card.js` and `custom_components/floppy/frontend/`.

## Attribution

Based on [`cronner/floppy-upcoming-card`](https://github.com/cronner/floppy-upcoming-card),
Copyright (c) 2026 cronner, used under the MIT License. See `NOTICE` and
`LICENSE`.

## License

MIT
