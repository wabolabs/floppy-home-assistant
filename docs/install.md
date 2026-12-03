# Installation and configuration

## Requirements

- Home Assistant 2024.8 or newer
- A reachable Floppy instance
- A Floppy API token

## Marketplace (Home Assistant 2026.11+)

1. Open **Settings → Marketplace**.
2. Search for **Floppy for Home Assistant**.
3. Install the integration.
4. Go to **Settings → Devices & services → Add integration → Floppy**.
5. Enter the Floppy URL and token.

The Marketplace is the built-in successor to HACS. On older releases, add
`https://github.com/wabolabs/floppy-home-assistant` as a custom HACS
integration repository.

## Configuration

| Field | Description |
|---|---|
| URL | Floppy base URL, for example `http://floppy.local:8000` |
| API key | Floppy app token |
| Scan interval | Calendar/library refresh interval in minutes |

The URL is used from the Home Assistant backend. Use an address reachable from
the Home Assistant host, not necessarily the public URL.

Intervals below 15 minutes increase load on Floppy, so the form requires an
explicit confirmation before saving one.

## Token scopes

Read-only:

```text
catalog:read
watchlist:read
progress:read
```

For the write services:

```text
scrobble:write
progress:write
watchlist:write
```

Create the token in Floppy under **Settings → Access & Tokens → App tokens**.
Regenerating the legacy account token breaks webhooks and integrations that use
it; prefer a named app token.

## Reauthentication

If Floppy rejects the token, Home Assistant raises a repair and starts the
reauth flow. Enter a current token; the existing entry and entities are kept.
The integration options also accept a new API key, so a planned rotation can be
validated and saved without waiting for the old key to fail. Leave the field
blank to keep the current key.

## Multiple instances

Each Floppy instance and account can have its own config entry. Services accept
an optional `entry_id` when more than one entry exists.
