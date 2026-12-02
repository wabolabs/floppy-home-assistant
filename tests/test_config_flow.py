"""Config flow tests with a mocked Floppy HTTP session."""

from __future__ import annotations

from unittest.mock import patch

from custom_components.floppy.const import CONF_API_KEY, CONF_URL, DOMAIN


class _Response:
    status = 200

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class _Session:
    async def get(self, *args, **kwargs):
        return _Response()


async def test_user_flow_creates_entry(hass):
    with patch(
        "custom_components.floppy.config_flow.async_get_clientsession",
        return_value=_Session(),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        assert result["type"] == "form"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_URL: "http://127.0.0.1:8000/",
                CONF_API_KEY: "test-token",
                "scan_interval": 30,
            },
        )
    assert result["type"] == "create_entry"
    assert result["data"][CONF_URL] == "http://127.0.0.1:8000/"
