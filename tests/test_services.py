"""Service registration tests."""

from __future__ import annotations

from custom_components.floppy.services import async_setup_services


async def test_services_register(hass):
    await async_setup_services(hass)
    for name in (
        "watch_episode",
        "unwatch_episode",
        "set_progress",
        "scrobble",
        "refresh",
    ):
        assert hass.services.has_service("floppy", name)
