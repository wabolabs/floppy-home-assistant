# Services

All services accept an optional `entry_id` when multiple Floppy config entries
exist.

## Mark an episode watched

```yaml
service: floppy.watch_episode
data:
  media_id: "2912"
  source: tmdb
  season: 43
  episode: 57
```

`media_id` is the provider ID used by Floppy (normally the TMDb TV ID).

## Remove an episode play

```yaml
service: floppy.unwatch_episode
data:
  media_id: "2912"
  season: 43
  episode: 57
```

## Save a resume position

```yaml
service: floppy.set_progress
data:
  media_type: episode
  media_id: "2912"
  season: 43
  episode: 57
  position_seconds: 900
  duration_seconds: 1800
```

For a movie:

```yaml
service: floppy.set_progress
data:
  media_type: movie
  media_id: "603"
  position_seconds: 900
  duration_seconds: 8160
```

## Scrobble playback

```yaml
service: floppy.scrobble
data:
  action: stop
  media_type: episode
  media_id: "2912"
  season: 43
  episode: 57
  position_seconds: 1790
  duration_seconds: 1800
  completed: true
```

Actions are `start`, `pause` and `stop`. Only `stop` writes a watch to Floppy;
`start` and `pause` update the now-playing card.

## Refresh

```yaml
service: floppy.refresh
```

## Mark a movie watched

```yaml
service: floppy.watch_movie
data:
  media_id: "603"
  source: tmdb
  external_id: movie-night-20261203
```

`external_id` is optional. Use it when the same watch might be replayed; Floppy
returns the existing play instead of adding a duplicate.

## Remove a movie play

```yaml
service: floppy.unwatch_movie
data:
  media_id: "603"
  external_id: movie-night-20261203
```

Without `external_id`, the most recent play for the movie is removed.

## Save podcast progress

```yaml
service: floppy.set_podcast_progress
data:
  episode_uuid: "the-tracked-episode-uuid"
  position_seconds: 1200
  completed: false
```

Floppy tracks podcast episodes by UUID; the episode must already exist in the
library. This service writes the saved resume position and optionally marks the
episode completed.
