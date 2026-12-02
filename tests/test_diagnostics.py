"""Diagnostics redaction tests."""

from __future__ import annotations

import json

from custom_components.floppy.diagnostics import async_get_config_entry_diagnostics

from conftest import API_KEY


async def test_diagnostics_redacts_api_key(hass, mock_floppy, config_entry):
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["entry"]["api_key"] == "**REDACTED**"
    assert diagnostics["coordinator"]["counts"]["all"] == 2
    assert diagnostics["coordinator"]["source"] == "live"
    assert diagnostics["domain"] == "floppy"
    assert API_KEY not in json.dumps(diagnostics)
