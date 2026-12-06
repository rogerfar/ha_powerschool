"""Config flow for PowerSchool."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import (
    PowerSchoolAuthenticationError,
    PowerSchoolClient,
    PowerSchoolCommunicationError,
    PowerSchoolError,
    PowerSchoolNotSupportedError,
    normalize_server_url,
)
from .const import CONF_SERVER_URL, DOMAIN, LOGGER

if TYPE_CHECKING:
    from collections.abc import Mapping

TEXT = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
)
PASSWORD = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
)


class PowerSchoolFlowHandler(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for PowerSchool."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the district server and parent portal credentials."""
        errors: dict[str, str] = {}
        if user_input is not None:
            server_url = normalize_server_url(user_input[CONF_SERVER_URL])
            username = user_input[CONF_USERNAME].strip()
            errors = await self._async_validate(
                server_url, username, user_input[CONF_PASSWORD]
            )
            if not errors:
                # One entry per parent account on a given district server.
                await self.async_set_unique_id(f"{server_url}|{username.lower()}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=username,
                    data={
                        CONF_SERVER_URL: server_url,
                        CONF_USERNAME: username,
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )

        user_input = user_input or {}
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SERVER_URL,
                        default=user_input.get(CONF_SERVER_URL, vol.UNDEFINED),
                        # Plain text, not URL: users type bare hosts or "demo".
                    ): TEXT,
                    vol.Required(
                        CONF_USERNAME,
                        default=user_input.get(CONF_USERNAME, vol.UNDEFINED),
                    ): TEXT,
                    vol.Required(CONF_PASSWORD): PASSWORD,
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: Mapping[str, Any],  # noqa: ARG002
    ) -> ConfigFlowResult:
        """Start reauth when PowerSchool rejects the stored password."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new password."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._async_validate(
                entry.data[CONF_SERVER_URL],
                entry.data[CONF_USERNAME],
                user_input[CONF_PASSWORD],
            )
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD}),
            description_placeholders={"username": entry.data[CONF_USERNAME]},
            errors=errors,
        )

    async def _async_validate(
        self, server_url: str, username: str, password: str
    ) -> dict[str, str]:
        """Try the credentials; return form errors (empty on success)."""
        client = PowerSchoolClient(
            server_url=server_url,
            username=username,
            password=password,
            session=async_create_clientsession(self.hass),
        )
        try:
            await client.async_validate()
        except PowerSchoolAuthenticationError:
            return {"base": "invalid_auth"}
        except PowerSchoolCommunicationError as err:
            LOGGER.warning("Cannot connect to %s: %s", server_url, err)
            return {"base": "cannot_connect"}
        except PowerSchoolNotSupportedError as err:
            LOGGER.warning("Unsupported PowerSchool login at %s: %s", server_url, err)
            return {"base": "not_supported"}
        except PowerSchoolError:
            LOGGER.exception("Unexpected error validating PowerSchool login")
            return {"base": "unknown"}
        return {}
