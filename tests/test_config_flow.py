"""Config, reauth and options flow tests."""

from __future__ import annotations

import aiohttp
import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.floppy.const import (
    CONF_API_KEY,
    CONF_CONFIRM_FAST,
    CONF_SCAN_INTERVAL,
    CONF_URL,
    DOMAIN,
)

from conftest import API_KEY, BASE_URL

CALENDAR_URL = f"{BASE_URL}/api/v1/calendar/"


async def _start_user_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def _submit(hass, flow_id, url=BASE_URL, api_key=API_KEY, interval=30):
    return await hass.config_entries.flow.async_configure(
        flow_id,
        {CONF_URL: url, CONF_API_KEY: api_key, CONF_SCAN_INTERVAL: interval},
    )


async def test_valid_flow_normalizes_url(hass, aioclient_mock):
    aioclient_mock.get(CALENDAR_URL, json={"results": []})
    result = await _start_user_flow(hass)
    assert result["type"] == FlowResultType.FORM
    result = await _submit(hass, result["flow_id"], url="HTTP://Floppy.TEST:8000/")
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_URL] == BASE_URL
    assert result["title"] == f"Floppy ({BASE_URL})"
    assert result["result"].unique_id == BASE_URL.lower()


@pytest.mark.parametrize(
    "url",
    [
        "ftp://floppy.test:8000",
        "file:///etc/passwd",
        "http://user:pass@floppy.test:8000",
        "http://floppy.test:8000/?token=secret",
        "http://floppy.test:8000/#fragment",
        "http://",
        "floppy.test:8000",
        "   ",
    ],
)
async def test_invalid_urls_are_rejected(hass, url):
    result = await _start_user_flow(hass)
    result = await _submit(hass, result["flow_id"], url=url)
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_url"}


async def test_invalid_api_key(hass, aioclient_mock):
    aioclient_mock.get(CALENDAR_URL, status=401)
    result = await _start_user_flow(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_server_error(hass, aioclient_mock):
    aioclient_mock.get(CALENDAR_URL, status=500)
    result = await _start_user_flow(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_connection_error(hass, aioclient_mock):
    aioclient_mock.get(CALENDAR_URL, exc=aiohttp.ClientConnectionError("boom"))
    result = await _start_user_flow(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_duplicate_entry_aborts(hass, aioclient_mock):
    aioclient_mock.get(CALENDAR_URL, json={"results": []})
    MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    ).add_to_hass(hass)
    result = await _start_user_flow(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_updates_key(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: "old-key"},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, json={"results": []})
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    assert result["type"] == FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_KEY: "new-key"}
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_API_KEY] == "new-key"


async def test_reauth_rejects_bad_key(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: "old-key"},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, status=403)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_KEY: "still-bad"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
    assert entry.data[CONF_API_KEY] == "old-key"


async def test_options_flow_updates_url_and_interval(hass, aioclient_mock):
    aioclient_mock.get("https://new-floppy.test/api/v1/calendar/", json={"results": []})
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_URL: "https://New-Floppy.TEST/", CONF_SCAN_INTERVAL: 60},
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert entry.data[CONF_URL] == "https://new-floppy.test"
    assert entry.unique_id == "https://new-floppy.test"
    assert entry.options[CONF_SCAN_INTERVAL] == 60


async def test_user_flow_requires_confirmation_for_fast_refresh(hass, aioclient_mock):
    aioclient_mock.get(CALENDAR_URL, json={"results": []})
    result = await _start_user_flow(hass)
    result = await _submit(hass, result["flow_id"], interval=5)
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "fast_refresh"}
    assert not hass.config_entries.async_entries(DOMAIN)

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_URL: BASE_URL,
            CONF_API_KEY: API_KEY,
            CONF_SCAN_INTERVAL: 5,
            CONF_CONFIRM_FAST: True,
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SCAN_INTERVAL] == 5
    assert CONF_CONFIRM_FAST not in result["data"]


async def test_options_flow_requires_confirmation_for_fast_refresh(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, json={"results": []})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_URL: BASE_URL, CONF_SCAN_INTERVAL: 5},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "fast_refresh"}
    assert entry.options.get(CONF_SCAN_INTERVAL) is None

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_URL: BASE_URL, CONF_SCAN_INTERVAL: 5, CONF_CONFIRM_FAST: True},
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_SCAN_INTERVAL] == 5


async def test_options_flow_rejects_invalid_url(hass):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_URL: "http://user:pass@floppy.test", CONF_SCAN_INTERVAL: 60},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_url"}
    assert entry.data[CONF_URL] == BASE_URL


async def test_unexpected_connection_exception_is_reported(hass):
    from unittest.mock import patch

    from custom_components.floppy.config_flow import FloppyFlowHandler

    result = await _start_user_flow(hass)
    with patch.object(FloppyFlowHandler, "_test_connection", side_effect=RuntimeError("boom")):
        result = await _submit(hass, result["flow_id"])
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth_for_missing_entry_aborts(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": "missing"},
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "reauth_failed"


async def test_reauth_server_error_is_reported(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: "old-key"},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, status=500)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_KEY: "new-key"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth_generic_exception_is_reported(hass):
    from unittest.mock import patch

    from custom_components.floppy.config_flow import FloppyFlowHandler

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: "old-key"},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    with patch.object(FloppyFlowHandler, "_test_connection", side_effect=RuntimeError("boom")):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_API_KEY: "new-key"}
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_options_flow_updates_api_key(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, json={"results": []})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_URL: BASE_URL,
            CONF_API_KEY: "rotated-key",  # pragma: allowlist secret
            CONF_SCAN_INTERVAL: 30,
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert entry.data[CONF_API_KEY] == "rotated-key"  # pragma: allowlist secret


async def test_options_flow_blank_key_keeps_existing(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, json={"results": []})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_URL: BASE_URL, CONF_API_KEY: "", CONF_SCAN_INTERVAL: 30},
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert entry.data[CONF_API_KEY] == API_KEY


async def test_options_flow_rejects_bad_key(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, status=401)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_URL: BASE_URL,
            CONF_API_KEY: "bad",  # pragma: allowlist secret
            CONF_SCAN_INTERVAL: 30,
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
    assert entry.data[CONF_API_KEY] == API_KEY


async def test_options_flow_cannot_connect(hass, aioclient_mock):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(CALENDAR_URL, status=500)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_URL: BASE_URL, CONF_API_KEY: "", CONF_SCAN_INTERVAL: 30},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_options_flow_generic_connection_error(hass):
    from unittest.mock import patch

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        unique_id=BASE_URL.lower(),
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.floppy.config_flow.async_test_connection",
        side_effect=RuntimeError("boom"),
    ):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {CONF_URL: BASE_URL, CONF_API_KEY: "", CONF_SCAN_INTERVAL: 30},
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
