# Feature gaps

This is the honest scope of the integration after the 0.7.0 work, and the order
I would tackle the remaining gaps.

## Covered today

| Area | Coverage |
|---|---|
| Calendar | Native HA calendar for every Floppy event type with a date, including past and future months |
| TV | Upcoming sensors by status, next episode, calendar events, episode watch/unwatch |
| Movies | Calendar/history entries, movie progress, scrobble, movie watch/unwatch, movie library and next-movie sensors, example movie view |
| Playback | Continue watching, now playing media player, resume positions |
| History | Paginated Floppy plays (200 per page, up to 10 pages), exposed to the history sensor and dashboard |
| Services | Episode and movie watch/unwatch, video and podcast progress, scrobble, refresh |
| Config | Config flow, reauthentication, URL/API-key rotation in options, multi-entry services |
| Reliability | Last-good cache, auth-failure propagation, executor file I/O, recorder-safe attributes |
| Tests | 113 tests, 100% statement coverage, security scans, bundled-card browser tests and a local/manual real-HA browser stack |

## Gaps, in priority order

1. **Movie-specific card.** The next-movie sensor and example movie view exist,
   but the bundled card is still TV-shaped. A movie layout in the card would
   make the movie path as usable as TV.
2. **Books, games and music.** Library sensors and card layouts exist, but
   Floppy exposes no progress/watch endpoint for these types, so there is
   nothing safe to write yet. Podcast progress is supported via
   `set_podcast_progress`.
3. **History UI for large libraries.** Pagination is in place, but the
   dashboard renders only the latest 50 entries. Add a filterable history view
   or a custom card before a very large account becomes hard to browse.
4. **Scan-interval warning.** The options form now documents that intervals
   below 15 minutes increase Floppy load. There is no hard block.
5. **Playback control.** The media player is read-only. Floppy exposes progress
   writes, not remote play/pause, so this is intentionally read-only until the
   API supports transport control.
6. **Automatic dashboard resource registration.** The integration serves the
   card JS but does not add it as a Lovelace resource. Home Assistant custom
   integrations cannot safely mutate the dashboard storage; the installer must
   add the resource, as documented.
7. **Translations.** English and Danish cover the household. Community
   translations can be added without code changes.
8. **Push updates.** The integration polls Floppy. Webhooks would reduce
    latency for now-playing and calendar changes, but need a stable Floppy
    webhook contract and an authenticated callback.


## Not gaps

- Real-HA browser e2e: the five-test Docker stack passes locally and through
  the manual `Browser e2e` GitHub workflow. It is not on every Forgejo push
  because the rootless Docker daemon cannot reliably create the compose network
  on that runner; the bundled-card suite remains on Forgejo.

- No YAML setup: Floppy is config-entry only, which is the supported custom
  integration path.
- No per-episode entities: the calendar, sensors and services are deliberately
  aggregate; per-episode entities would explode the state machine.
- No credential storage outside the Home Assistant config entry: the API key is
  stored where HA stores integration secrets and is redacted from diagnostics.
