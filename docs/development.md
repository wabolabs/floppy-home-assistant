# Development, tests and releases

## Local validation

```bash
make validate
```

`make validate` compiles the integration and validates every JSON file.

## Tests

Install the test dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements_test.txt
make test
```

The suite uses `pytest-homeassistant-custom-component` and covers date parsing,
calendar events, coordinator projection, config flow and all-day handling.

## Continuous integration

- GitHub Actions: validation/tests, hassfest, Marketplace/HACS validation and
  release creation.
- Forgejo Actions: lightweight validation on the mirrored repository.

The full Home Assistant test suite runs on GitHub; the Forgejo workflow runs
`make validate` so the mirror has a fast, dependency-free check. Heavier
Forgejo test jobs can be added when GitHub limits are reached.

## Versioning

This project follows [Semantic Versioning](https://semver.org/):

- `MAJOR` for incompatible changes
- `MINOR` for backward-compatible functionality
- `PATCH` for backward-compatible fixes

Before a release, update `custom_components/floppy/manifest.json` and
`CHANGELOG.md`, then push a matching tag such as `v0.3.0`. The release workflow
rejects a tag that does not match the manifest version.

## Marketplace publication

The Marketplace uses the same `hacs.json`, repository layout and HACS validation
as before. Once the repository is public, submit it to the catalog through
`hacs/default`; installed users receive an update entity from the Marketplace.

## Repository layout

```text
custom_components/floppy/   integration
docs/                       documentation and screenshots
tests/                      pytest suite
.github/workflows/          GitHub CI and release
.forgejo/workflows/         Forgejo CI
```
