# Test on a real Home Assistant instance

There are two ways to get Floppy onto a Home Assistant instance without a
catalog submission. Use the manual copy while the repository is private; use
the Marketplace custom-repository link once it is public.

## Manual copy (works with a private repository)

The integration is a single folder. Copy `custom_components/floppy/` into the
Home Assistant configuration folder and restart Home Assistant.

From a checkout on the machine that can reach Home Assistant:

```bash
# SSH host with a writable configuration folder
scripts/deploy-local.sh root@homeassistant.local /config

# Docker-based Home Assistant where the config folder is not writable by you
scripts/deploy-remote-docker.sh homeassistant.local homeassistant /config
```

Both scripts copy the component with `tar` over SSH. The Docker variant runs
`tar` inside the running container and restarts it by default; set
`RESTART=0` to copy first and restart later. Neither script removes other
integrations or the Floppy config entry.

Manual paths by installation type:

| Installation | Configuration folder | Restart |
|---|---|---|
| Home Assistant OS / Supervised | `/config` | `ha core restart` |
| Home Assistant Container | mounted config volume | `docker restart homeassistant` |
| Home Assistant Core (venv) | `~/.homeassistant` or the `--config` path | `systemctl restart home-assistant@homeassistant` |

After the restart:

1. Open **Settings → Devices & services → Add integration → Floppy**.
2. Enter the Floppy URL and an API key.
3. Add the bundled card resource `/floppy/static/floppy-upcoming-card.js` under
   **Settings → Dashboards → Resources** if you want the dashboard card.

To update a manual install, copy the folder again and restart. The config entry,
entity IDs and dashboard resources stay in place.

## Marketplace custom repository (public repository only)

A custom repository does **not** need a catalog PR or review. Users add it
directly from a link.

Requirements:

- The GitHub repository is **public**. The Marketplace does not request access
  to private repositories.
- `hacs.json` is in the repository root.
- The integration follows the expected `custom_components/<domain>/` layout.
- The repository has a release (recommended; without one the Marketplace uses
  the latest commit on the default branch).

Steps in Home Assistant 2026.11+:

1. Go to **Settings → Marketplace**.
2. Select **Add from link**.
3. Enter `https://github.com/wabolabs/floppy-home-assistant`.
4. Select **Add**, then open the repository and select **Install**.

The equivalent My Home Assistant link is:

```text
https://my.home-assistant.io/redirect/marketplace_repository/?owner=wabolabs&repository=floppy-home-assistant&category=integration
```

This custom-repository route is enough for early testers. The `hacs/default`
catalog PR is only needed for the repository to appear in Marketplace search
without a link.

## What to check on the test instance

- [ ] The integration appears under **Settings → Devices & services** without
      a repair or restart loop.
- [ ] The calendar entity returns the expected upcoming episodes.
- [ ] `sensor.floppy_upcoming_episodes` and the mode sensors have data.
- [ ] The bundled card loads and its filter and layout buttons work.
- [ ] `media_player.floppy_now_playing` shows an active item.
- [ ] `floppy.watch_episode`, `floppy.set_progress` and `floppy.scrobble` reach
      Floppy (check the Floppy log or a test entry).
- [ ] Logs contain no API key, traceback or `Unable to connect` loop.
- [ ] After updating the files and restarting, the existing config entry still
      loads with the same entity IDs.
