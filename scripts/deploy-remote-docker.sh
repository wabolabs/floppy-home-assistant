#!/usr/bin/env bash
# Copy Floppy into a Docker-based Home Assistant over SSH.
#
# Usage:
#   scripts/deploy-remote-docker.sh user@host [container] [config-dir]
#
# Example:
#   scripts/deploy-remote-docker.sh homeassistant.local homeassistant /config
#
# The container must run as root (the official Home Assistant image does), so
# this works without sudo on the remote host. Set RESTART=0 to skip the restart.
set -euo pipefail

HOST="${1:-}"
CONTAINER="${2:-homeassistant}"
REMOTE_CONFIG="${3:-/config}"
RESTART="${RESTART:-1}"

if [[ -z "$HOST" ]]; then
  echo "usage: $0 user@host [container] [config-dir]" >&2
  exit 2
fi

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

if [[ ! -f custom_components/floppy/manifest.json ]]; then
  echo "custom_components/floppy/manifest.json not found" >&2
  exit 1
fi

echo "Copying custom_components/floppy to ${HOST}:${CONTAINER}:${REMOTE_CONFIG}/custom_components/floppy"
tar -czf - --exclude='__pycache__' --exclude='*.pyc' -C custom_components floppy |
  ssh "$HOST" "docker exec -i '$CONTAINER' sh -c 'rm -rf \"${REMOTE_CONFIG}/custom_components/floppy/__pycache__\"; tar xzf - -C \"${REMOTE_CONFIG}/custom_components\"'"

if [[ "$RESTART" == "1" ]]; then
  echo "Restarting ${CONTAINER} on ${HOST}"
  ssh "$HOST" "docker restart '$CONTAINER'" >/dev/null
  echo "Restarted."
else
  echo "Skipped restart (RESTART=0)."
fi
