# Entities

## Calendar

`calendar.floppy_calendar` contains the events from Floppy's calendar for the
month range Home Assistant asks for, including past months. This mirrors the
navigable Floppy calendar page. The card sensors remain upcoming-only.

Each event has:

- a stable UID based on Floppy’s media ID, season and episode
- a real start and end time
- an all-day date when Floppy only supplies a date
- a summary with the show and `SxxEyy`
- a description with the synopsis and Floppy deep link

The standard Home Assistant calendar card works without the bundled Lovelace
card.

## Upcoming sensors

Each filter mode is a sensor whose state is the number of matching episodes:

- `sensor.floppy_upcoming_episodes`
- `sensor.floppy_upcoming_in_progress`
- `sensor.floppy_upcoming_not_caught_up`
- `sensor.floppy_upcoming_planning`
- `sensor.floppy_upcoming_completed`
- `sensor.floppy_upcoming_paused`
- `sensor.floppy_upcoming_dropped`
- `sensor.floppy_upcoming_unwatched_aired`

Attributes:

| Attribute | Meaning |
|---|---|
| `results` | Full episode objects for the bundled card |
| `data` | Upcoming Media Card-shaped episode list |
| `updated` | Last successful update |
| `source` | `live` or `cache` |
| `connection_status` | `online` or `offline` |

## Library

Each library type has a sensor: `sensor.floppy_tv_library`,
`sensor.floppy_movie_library`, `sensor.floppy_book_library`,
`sensor.floppy_game_library`, `sensor.floppy_music_library`,
`sensor.floppy_podcast_library`, `sensor.floppy_comic_library`,
`sensor.floppy_manga_library`, `sensor.floppy_anime_library` and
`sensor.floppy_boardgame_library`.

Their state is the tracked count. The `by_status` attribute counts planning,
in-progress, paused, completed and dropped items; `results` contains compact
title, status, progress, image and Floppy URL entries.

## Next movie

`sensor.floppy_next_movie` picks the most recently progressed in-progress
movie, falling back to a planning movie and then any in-progress movie. It
exposes media ID, title, status, progress, image and Floppy URL.

## Next episode

`sensor.floppy_next_episode` shows the next episode as its state and exposes
title, season, episode, date, image, synopsis, URL and media ID as attributes.

## Continue watching

`sensor.floppy_continue_watching` shows the number of saved resume positions.
The `results` attribute contains Floppy’s playback progress objects.

## Recent history

`sensor.floppy_recent_history` shows the number of recent plays. The `results`
attribute contains the flat history entries.

## Now playing

`media_player.floppy_now_playing` is read-only. It exposes title, series/artist,
content type, artwork, position and duration when Floppy reports active
playback. It becomes `idle` when nothing is playing.
