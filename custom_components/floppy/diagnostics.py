"""Diagnostics support for the Floppy integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_API_KEY, CONF_SCAN_INTERVAL, CONF_URL, DOMAIN


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics without exposing the API key."""
    coordinator = entry.runtime_data
    data = coordinator.data or {}
    counts = {
        mode: int((mode_data or {}).get("count", 0))
        for mode, mode_data in (data.get("results") or {}).items()
    }
    return {
        "entry": {
            "url": entry.data.get(CONF_URL),
            "scan_interval": entry.options.get(
                CONF_SCAN_INTERVAL, entry.data.get(CONF_SCAN_INTERVAL)
            ),
            "api_key": "**REDACTED**" if entry.data.get(CONF_API_KEY) else None,
        },
        "coordinator": {
            "source": data.get("source"),
            "updated": data.get("updated"),
            "counts": counts,
            "last_update_success": coordinator.last_update_success,
        },
        "domain": DOMAIN,
    }
