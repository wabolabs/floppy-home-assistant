# Marketplace publication checklist

The Home Assistant Marketplace replaced HACS in Home Assistant 2026.11. It uses
the same `hacs.json`, integration layout and HACS action as the old catalog.

## Repository requirements

- Public GitHub repository
- `hacs.json` at the repository root with at least `name`
- `custom_components/floppy/manifest.json` with a valid `domain`, `name`,
  `version`, `documentation`, `issue_tracker` and `codeowners`
- Brand images: `custom_components/floppy/brand/icon.png` or a matching entry in
  the home-assistant/brands repository
- README, description, topics and GitHub Issues enabled
- At least one **full GitHub release**; a tag alone is not enough
- HACS action passing without `ignore`
- hassfest passing
- Valid integration categories in the manifest

## Current status

| Requirement | Status |
|---|---|
| Public repository | Pending — currently private |
| `hacs.json` | Complete |
| Manifest + categories | Complete |
| Brand images | Complete (icon, logo, dark logo, @2x) |
| Description/topics/issues | Complete |
| Full release | `v0.8.0` published |
| HACS action | Configured; skipped while private, must pass after publication |
| hassfest | Passing |
| Integration tests | 115 passing, 100% statement coverage |
| English translations | Complete (`translations/en.json`) |
| Local install guide | Complete (`docs/local-testing.md`) |

## Before submitting

1. Make the repository public.
2. Run the HACS action with no `ignore` and confirm it passes.
3. Run hassfest and confirm it passes.
4. Confirm the latest full GitHub release tag matches `manifest.json`
   (`v0.8.0` is already published).
5. Open a pull request to the `hacs/default` repository's `integration` list,
   inserting `wabolabs/floppy-home-assistant` alphabetically.
6. Fill in the catalog PR template with links to the passing HACS action run,
   the passing hassfest run and the latest release.

Catalog review can take months. While the catalog PR is pending, users can add
the repository as a **custom repository** with **Settings → Marketplace → Add
from link**. This needs no review and no catalog PR.

Custom repositories must be **public GitHub repositories**. The Marketplace's
GitHub connection only reads public information, so a private repository cannot
be added from a link. While the repository is private, install it manually with
[the local testing guide](local-testing.md).

## My Home Assistant link

```text
https://my.home-assistant.io/redirect/marketplace_repository/?owner=wabolabs&repository=floppy-home-assistant&category=integration
```
