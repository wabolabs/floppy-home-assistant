# Changelog

All notable changes follow [Semantic Versioning](https://semver.org/).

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
