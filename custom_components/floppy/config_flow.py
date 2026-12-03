"""Config flow for the Floppy integration."""

from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    API_CALENDAR,
    CONF_API_KEY,
    CONF_CONFIRM_FAST,
    CONF_SCAN_INTERVAL,
    CONF_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    FAST_REFRESH_MINUTES,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)
from .util import normalize_url

_TIME_BASE = selector.NumberSelectorConfig(
    min=MIN_SCAN_INTERVAL,
    max=MAX_SCAN_INTERVAL,
    unit_of_measurement="min",
    mode=selector.NumberSelectorMode.BOX,
)


class CannotConnect(HomeAssistantError):
    """Raised when the Floppy server cannot be reached."""


class InvalidAuth(HomeAssistantError):
    """Raised when the API key is rejected."""


async def async_test_connection(hass: HomeAssistant, url: str, api_key: str) -> None:
    """Validate a Floppy URL and API key against the calendar endpoint."""
    session = async_get_clientsession(hass)
    normalized = url.rstrip("/")
    try:
        resp = await session.get(
            normalized + API_CALENDAR,
            params={"limit": 1},
            headers={"X-API-Key": api_key},
            timeout=aiohttp.ClientTimeout(total=10),
        )
    except aiohttp.ClientError as exception:
        raise CannotConnect() from exception
    if resp.status in (401, 403):
        raise InvalidAuth() from None
    if resp.status != 200:
        raise CannotConnect() from None


class FloppyFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the Floppy config flow."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                user_input[CONF_URL] = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors["base"] = "invalid_url"
            else:
                try:
                    await self._test_connection(user_input[CONF_URL], user_input[CONF_API_KEY])
                except InvalidAuth:
                    errors["base"] = "invalid_auth"
                except CannotConnect:
                    errors["base"] = "cannot_connect"
                except Exception:  # noqa: BLE001
                    errors["base"] = "cannot_connect"
                else:
                    if int(
                        user_input[CONF_SCAN_INTERVAL]
                    ) < FAST_REFRESH_MINUTES and not user_input.get(CONF_CONFIRM_FAST):
                        errors["base"] = "fast_refresh"
                    else:
                        await self.async_set_unique_id(user_input[CONF_URL].lower())
                        self._abort_if_unique_id_configured()
                        entry_data = {
                            key: value
                            for key, value in user_input.items()
                            if key != CONF_CONFIRM_FAST
                        }
                        return self.async_create_entry(
                            title=f"Floppy ({user_input[CONF_URL]})",
                            data=entry_data,
                        )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.URL,
                            autocomplete="off",
                        ),
                    ),
                    vol.Required(CONF_API_KEY): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD,
                        ),
                    ),
                    vol.Optional(
                        CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                    ): selector.NumberSelector(_TIME_BASE),
                    vol.Optional(CONF_CONFIRM_FAST, default=False): selector.BooleanSelector(),
                }
            ),
            errors=errors,
        )

    async def _test_connection(self, url: str, api_key: str) -> None:
        """Validate the URL and API key against the Floppy API."""
        await async_test_connection(self.hass, url, api_key)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Start reauthentication after Floppy rejects the API key."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Ask for a new API key and update the existing entry."""
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if entry is None:
            return self.async_abort(reason="reauth_failed")
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await self._test_connection(entry.data[CONF_URL], user_input[CONF_API_KEY])
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"
            else:
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={**entry.data, CONF_API_KEY: user_input[CONF_API_KEY]},
                )
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD,
                        ),
                    )
                }
            ),
            description_placeholders={"url": entry.data[CONF_URL]},
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Return the options flow."""
        return FloppyOptionsFlowHandler(config_entry)


class FloppyOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle Floppy options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize the options flow."""
        self._entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                normalized = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors["base"] = "invalid_url"
            else:
                api_key = (user_input.get(CONF_API_KEY) or "").strip() or self._entry.data[
                    CONF_API_KEY
                ]
                try:
                    await async_test_connection(self.hass, normalized, api_key)
                except InvalidAuth:
                    errors["base"] = "invalid_auth"
                except CannotConnect:
                    errors["base"] = "cannot_connect"
                except Exception:  # noqa: BLE001
                    errors["base"] = "cannot_connect"
                else:
                    if int(
                        user_input[CONF_SCAN_INTERVAL]
                    ) < FAST_REFRESH_MINUTES and not user_input.get(CONF_CONFIRM_FAST):
                        errors["base"] = "fast_refresh"
                    else:
                        new_data = {
                            **self._entry.data,
                            CONF_URL: normalized,
                            CONF_API_KEY: api_key,
                        }
                        self.hass.config_entries.async_update_entry(
                            self._entry,
                            data=new_data,
                            unique_id=normalized.lower(),
                        )
                        return self.async_create_entry(
                            title="",
                            data={
                                CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                                CONF_CONFIRM_FAST: user_input.get(CONF_CONFIRM_FAST, False),
                            },
                        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_URL, default=self._entry.data.get(CONF_URL)
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.URL,
                        ),
                    ),
                    vol.Optional(CONF_API_KEY): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD,
                        ),
                    ),
                    vol.Optional(
                        CONF_SCAN_INTERVAL,
                        default=self._entry.options.get(
                            CONF_SCAN_INTERVAL,
                            self._entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                        ),
                    ): selector.NumberSelector(_TIME_BASE),
                    vol.Optional(
                        CONF_CONFIRM_FAST,
                        default=self._entry.options.get(CONF_CONFIRM_FAST, False),
                    ): selector.BooleanSelector(),
                }
            ),
            errors=errors,
        )
