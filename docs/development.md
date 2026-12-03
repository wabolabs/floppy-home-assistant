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
calendar events, coordinator projection and pagination, config/options flow,
movie and episode services, diagnostics, security regressions and coordinator
failure handling. `make test` enforces a 99% statement-coverage gate; the
current suite is 107 tests at 100%.

For an HTML/XML report:

```bash
make coverage
```

## Security checks

```bash
python -m pip install -r requirements_security.txt
make security
```

`make security` runs Bandit, the detect-secrets baseline scan and zizmor over
the GitHub workflows. The same checks run in CI.

## Browser tests

The bundled card has six Playwright tests:

```bash
cd e2e
npm ci
npx playwright test
```

They render the real card, library card and history card in Chromium against
sample entity states.

The real Home Assistant stack has five additional Playwright tests:

```bash
docker compose -p floppy-ha-e2e -f e2e/ha/compose.yaml up \
  --build --abort-on-container-exit --exit-code-from e2e
docker compose -p floppy-ha-e2e -f e2e/ha/compose.yaml down -v
```

It starts Home Assistant, a mock Floppy API, completes onboarding, installs the
config entry, then tests the dashboard, library/history cards, config entry,
calendar API and a write service. The same stack is available through the
manual **Browser e2e** GitHub workflow. It is not on every Forgejo push because
the rootless Docker runner cannot reliably create the compose network.

## Continuous integration

- GitHub Actions: validation/tests, hassfest, Marketplace/HACS validation and
  release creation.
- Forgejo Actions: unit tests, coverage, security checks and the bundled-card
  Playwright tests. The unit job uses `uv` to install Python 3.13 because the
  Forgejo runner image is Node-based.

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
e2e/                        Playwright tests for the bundled card
examples/                   example dashboard
.github/workflows/          GitHub CI and release
.forgejo/workflows/         Forgejo CI
```
