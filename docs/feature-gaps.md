# Feature gaps

This is the honest scope of the integration after the 0.5.0 work, and the order
I would tackle the remaining gaps.

## Covered today

| Area | Coverage |
|---|---|
| Calendar | Native HA calendar for every Floppy event type with a date, including past and future months |
| TV | Upcoming sensors by status, next episode, calendar events, episode watch/unwatch |
| Movies | Calendar/history entries, movie progress, scrobble, movie watch/unwatch |
| Playback | Continue watching, now playing media player, resume positions |
| History | Paginated Floppy plays (200 per page, up to 10 pages), exposed to the history sensor and dashboard |
| Services | Episode and movie watch/unwatch, set progress, scrobble, refresh |
| Config | Config flow, reauthentication, URL/API-key rotation in options, multi-entry services |
| Reliability | Last-good cache, auth-failure propagation, executor file I/O, recorder-safe attributes |
| Tests | 107 tests, 100% statement coverage, security scans and bundled-card browser tests |

## Gaps, in priority order

1. **First-class movie entities.** Movies can be written and appear in calendar
   and history, but there is no movie library sensor, next-movie sensor or
   movie-specific card. A `sensor.floppy_movies` plus a movie view would make
   the movie path as usable as TV.
2. **Books, games, music and podcasts.** Floppy returns them from the calendar
   and history APIs, so they can appear as calendar events, but there are no
   status sensors, progress services or card layouts. This needs a generic
   media-type projection rather than more episode-shaped code.
3. **History UI for large libraries.** Pagination is in place, but the
   dashboard renders only the latest 50 entries. Add a filterable history view
   or a custom card before a very large account becomes hard to browse.
4. **Library/status sensors.** There are upcoming sensors, but no sensors for
   library size, in-progress count, paused count or recently added titles.
5. **Options flow validation for every field.** URL and API key are validated;
   the scan interval is schema-constrained but not tested against Floppy's
   refresh cost. Add a warning for very short intervals.
6. **Playback control.** The media player is read-only. Floppy exposes progress
   writes, not remote play/pause, so this is intentionally read-only until the
   API supports transport control.
7. **Automatic dashboard resource registration.** The integration serves the
   card JS but does not add it as a Lovelace resource. Home Assistant custom
   integrations cannot safely mutate the dashboard storage; the installer must
   add the resource, as documented.
8. **Brand logo.** `brand/icon.png` exists; a logo and dark/light variants
   would improve Marketplace presentation.
9. **Translations.** English and Danish exist. A public release should add at
   least the config-flow strings for the languages the household actually uses.
10. **Push updates.** The integration polls Floppy. Webhooks would reduce
    latency for now-playing and calendar changes, but need a stable Floppy
    webhook contract and an authenticated callback.
11. **Real-HA browser e2e in CI.** The bundled card runs Playwright tests on
    Forgejo. A full Home Assistant + config-entry + dashboard browser test is
    still a local harness; wiring it into CI needs a Docker-capable runner and
    a stable onboarding fixture.

## Not gaps

- No YAML setup: Floppy is config-entry only, which is the supported custom
  integration path.
- No per-episode entities: the calendar, sensors and services are deliberately
  aggregate; per-episode entities would explode the state machine.
- No credential storage outside the Home Assistant config entry: the API key is
  stored where HA stores integration secrets and is redacted from diagnostics.
