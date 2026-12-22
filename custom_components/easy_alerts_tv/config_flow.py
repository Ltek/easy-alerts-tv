"""Add Easy Alerts TV (one entry). Its settings are on its own page (the sidebar, or the entry's Configure)."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DEFAULTS, DOMAIN


class EasyAlertsTvConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="Easy Alerts TV", data={}, options=dict(DEFAULTS))
        return self.async_show_form(step_id="user")
