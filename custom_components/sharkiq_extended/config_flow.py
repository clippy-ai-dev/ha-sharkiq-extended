"""Config flow for Shark IQ Extended."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from sharkiq import AylaApi, SharkIqAuthError

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_EUROPE, DOMAIN, LOGGER

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
        vol.Optional(CONF_EUROPE, default=True): bool,
    }
)


class SharkIqExtConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Shark IQ Extended."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                ayla_api = await self._test_credentials(user_input)
            except SharkIqAuthError:
                errors["base"] = "invalid_auth"
            except Exception:
                LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                # Use the username as unique ID
                await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=user_input[CONF_USERNAME],
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def _test_credentials(self, user_input: dict[str, Any]) -> AylaApi:
        """Validate credentials by signing in."""
        europe = user_input.get(CONF_EUROPE, True)

        ayla_api = AylaApi(
            username=user_input[CONF_USERNAME],
            password=user_input[CONF_PASSWORD],
            europe=europe,
        )

        await ayla_api.async_sign_in()
        return ayla_api
