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
