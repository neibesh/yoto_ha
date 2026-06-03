"""Config flow for Yoto v2 integration."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from typing import Any

from homeassistant import config_entries
from homeassistant.config_entries import SOURCE_REAUTH
from homeassistant.exceptions import HomeAssistantError

from .const import CLIENT_ID, CONF_TOKEN, DOMAIN

_LOGGER = logging.getLogger(__name__)

try:
    from homeassistant.config_entries import ConfigFlowResult
except ImportError:
    from homeassistant.data_entry_flow import FlowResult as ConfigFlowResult


def _import_yoto_api() -> tuple[Any, Any, Any]:
    """Import dependencies lazily so the config flow handler can register."""
    import aiohttp
    from yoto_api import YotoClient, get_account_id

    return aiohttp, YotoClient, get_account_id


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Yoto v2."""

    VERSION = 1
    MINOR_VERSION = 1

    def __init__(self) -> None:
        """Initialize flow handler."""
        super().__init__()
        self._login_task: asyncio.Task[None] | None = None
        self._token: str | None = None
        self._client: Any = None
        self._session: Any = None
        self._auth_result: dict[str, Any] | None = None
        self._verification_url: str | None = None

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle reauth on credential failure."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Prepare reauth."""
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Device code login flow."""
        try:
            aiohttp, YotoClient, _get_account_id = _import_yoto_api()
        except ImportError:
            _LOGGER.exception("yoto-api is not available")
            return self.async_abort(reason="unknown")

        if self._client is None:
            _LOGGER.debug("Initiating device activation")
            self._session = aiohttp.ClientSession()
            self._client = YotoClient(CLIENT_ID, session=self._session)
            self._auth_result = await self._client.device_code_flow_start()
            self._verification_url = self._auth_result.get(
                "verification_uri_complete"
            ) or self._auth_result.get("verification_uri", "")

        async def _wait_for_login() -> None:
            assert self._client is not None
            assert self._auth_result is not None
            _LOGGER.debug("Waiting for device activation")
            await self._client.device_code_flow_complete(self._auth_result)
            if self._client.token is None:
                raise HomeAssistantError("Device activation failed")
            await self._client.refresh()
            if not self._client.players:
                raise HomeAssistantError("No Yoto players found on this account")

        if self._login_task is None:
            self._login_task = self.hass.async_create_task(_wait_for_login())

        if self._login_task.done():
            exc = self._login_task.exception()
            if exc is not None:
                _LOGGER.error("Device activation failed: %s", exc)
                self._login_task = None
                return self.async_show_progress_done(next_step_id="timeout")
            assert self._client is not None and self._client.token is not None
            self._token = self._client.token.refresh_token
            return self.async_show_progress_done(next_step_id="finish_login")

        return self.async_show_progress(
            step_id="user",
            progress_action="wait_for_device",
            description_placeholders={"url": self._verification_url or ""},
            progress_task=self._login_task,
        )

    async def async_step_finish_login(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create or update config entry after login."""
        _LOGGER.debug("Finalizing login")
        assert self._client is not None and self._token is not None

        _, _, get_account_id = _import_yoto_api()

        try:
            access_token = self._client.token.access_token
            unique_id = (
                get_account_id(access_token)
                if access_token
                else next(iter(self._client.players)).id
            )
        except (ValueError, TypeError, StopIteration):
            unique_id = next(iter(self._client.players)).id

        await self._client.close()
        if self._session and not self._session.closed:
            await self._session.close()
        self._client = None
        self._session = None

        if self.source != SOURCE_REAUTH:
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title="Yoto",
                data={CONF_TOKEN: self._token},
            )

        self._abort_if_unique_id_mismatch(reason="reauth_account_mismatch")
        return self.async_update_reload_and_abort(
            self._get_reauth_entry(),
            data={CONF_TOKEN: self._token},
        )

    async def async_step_timeout(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle login timeout."""
        if user_input is None:
            return self.async_show_form(step_id="timeout")
        self._login_task = None
        self._client = None
        self._session = None
        self._auth_result = None
        return await self.async_step_user()
