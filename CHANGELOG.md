# Changelog

All notable changes follow [Semantic Versioning](https://semver.org/).

## 0.8.0

- Add `floppy.set_podcast_progress` for tracked podcast episodes.
- Add generic library and filterable history cards to the bundled frontend.
- Add library, movie and history views to the example dashboard.
- Require explicit confirmation for refresh intervals below 15 minutes.
- Serve the bundled card with revalidation so upgrades do not stay cached.
- Add a real Home Assistant Playwright stack and manual browser e2e workflow.

## 0.7.0

- Add `sensor.floppy_next_movie` and a movie view in the example dashboard.
- Add light/dark logo and @2x brand assets.

## 0.6.0

- Add library sensors for TV, movies, books, games, music, podcasts, comics,
  manga, anime and board games, with status breakdowns and compact results.
- Add library cards to the example dashboard.

## 0.5.0

- Add `floppy.watch_movie` and `floppy.unwatch_movie` services, including
  optional idempotency keys.
- Handle movie/non-episode entries in the next-media sensor without emitting
  `SNoneENone`.
- Allow the options flow to rotate the API key, validating the new key against
  Floppy before saving.
- Paginate Floppy history instead of stopping at the first 200 plays.
- Add a feature-gap inventory in `docs/feature-gaps.md`.
- Raise the test suite to 107 tests and 100% statement coverage, with a 99%
  coverage gate.
- Add Bandit, detect-secrets and zizmor security checks to `make security`.

## 0.4.0

- Add `examples/floppy-dashboard.yaml`, a separate dashboard covering the
  card, calendar, sensors, history, now playing and write services.
- Fetch up to 200 Floppy history entries instead of 20 so the history sensor
  and dashboard can show older plays.

- Register the native calendar platform, which was missing its
  `async_setup_entry` and therefore never created `calendar.floppy_calendar`.
- Use Floppy's event-level calendar date instead of stale item release
  metadata, so events land in the same month as Floppy's calendar page.
- Keep past and future episodes for the native calendar while the card
  sensors remain upcoming-only.
- Validate and normalize config/options URLs; reject credentials, query strings,
  fragments and non-HTTP(S) schemes.
- Reject unsafe media IDs and source names before building API paths.
- Start reauthentication when a write service receives an authentication error.
- Fall back to the last-good cache when Floppy returns an HTTP error.
- Move last-good cache reads and writes off the event loop.
- Stop recording the large card attributes in the recorder database.
- Add English runtime translations for custom-integration installs.
- Add unit, security and browser end-to-end coverage plus local install tooling.

## 0.3.3

- Align Ruff configuration with CI and clean up lint/format issues.
- Keep CI, hassfest and release checks green for the public-ready tree.

## 0.3.2

- Validate episode season/episode in write services.
- Propagate authentication failures so reauth starts instead of serving cache.
- Add Ruff lint/format checks and clean up imports.

## 0.3.1

- Add Marketplace categories and brand icon.
- Add CI status badges and Marketplace publication documentation.

## 0.3.0

- Add now-playing `media_player`.
- Add continue-watching and recent-history sensors.
- Add `watch_episode`, `unwatch_episode`, `set_progress`, `scrobble` and
  `refresh` services.
- Add a native calendar event duration, stable UIDs, all-day handling and
  timezone conversion.
- Supplement sparse calendars with each tracked show's `next_episode`.
- Add Upcoming Media Card-compatible `data` attributes.
- Add reauthentication, diagnostics and token redaction.
- Add pytest/Home Assistant test infrastructure, hassfest and Marketplace/HACS
  validation, and SemVer release checks.
- Document Marketplace installation, entities, services and dashboards.

## 0.2.0

- Read the current Floppy calendar and next-episode data shape.
- Add date/all-day handling, calendar event durations and deduplication.
- Add coordinator and calendar tests.

## 0.1.1

- Initial Wabo Labs fork with branding, private repository setup and CI.

## 0.1.0

- Upstream Floppy upcoming card scaffold.
