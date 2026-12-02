#!/usr/bin/env bash
# Copy the Floppy integration to a remote Home Assistant configuration folder.
#
# Usage:
#   scripts/deploy-local.sh user@host [config-dir]
#
# Examples:
#   scripts/deploy-local.sh root@homeassistant.local /config
#   scripts/deploy-local.sh homeassistant@homeassistant.local /home/homeassistant/.homeassistant
#
# The script uses sudo on the remote side when the destination is not writable.
# It never removes other integrations or the Floppy config entry.
set -euo pipefail

HOST="${1:-}"
REMOTE_CONFIG="${2:-/config}"

if [[ -z "$HOST" ]]; then
  echo "usage: $0 user@host [config-dir]" >&2
  exit 2
fi

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

if [[ ! -f custom_components/floppy/manifest.json ]]; then
  echo "custom_components/floppy/manifest.json not found" >&2
  exit 1
fi

echo "Copying custom_components/floppy to ${HOST}:${REMOTE_CONFIG}/custom_components/floppy"
tar -czf - -C custom_components floppy |
  ssh "$HOST" "sudo mkdir -p '${REMOTE_CONFIG}/custom_components' && sudo tar -xzf - -C '${REMOTE_CONFIG}/custom_components'"

cat <<EOF
Copied.

Restart Home Assistant, then open Settings -> Devices & services -> Add integration -> Floppy.
  Home Assistant OS / Supervised:  ha core restart
  Home Assistant Container:        docker restart homeassistant
  Home Assistant Core:             sudo systemctl restart home-assistant@homeassistant
EOF
