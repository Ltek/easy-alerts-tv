"""Add Easy Alerts TV (one entry). Configure: the TVs, which alerts, and how the popups look."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, selector

from .const import (
    CONF_BUTTONS, CONF_DURATION, CONF_MIN_PRIORITY, CONF_NOTIFICATIONS, CONF_POSITION, CONF_SKIP_OFF, CONF_SNOOZE_MIN,
    CONF_TARGETS, CONF_TVS, DEFAULTS, DOMAIN, EASY_ALERTS, PIPUP, POSITIONS, PRIORITIES,
)


class EasyAlertsTvConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="Easy Alerts TV", data={}, options=dict(DEFAULTS))
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EasyAlertsTvOptionsFlow()


def popup_sensors(hass: HomeAssistant) -> list[str]:
    """ha-pipup's Popup sensors: one per TV (what pipup.show is aimed at)."""
    return sorted(e.entity_id for e in er.async_get(hass).entities.values()
                  if e.platform == PIPUP and e.domain == "binary_sensor" and e.translation_key == "popup")


def target_names(hass: HomeAssistant) -> list[str]:
    hub = hass.data.get(EASY_ALERTS)
    return sorted(getattr(hub, "targets", None) or {})


class EasyAlertsTvOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        tvs = popup_sensors(self.hass)
        if user_input is not None:
            bad = [t for t in user_input.get(CONF_TVS) or [] if t not in tvs]
            if bad:
                errors[CONF_TVS] = "not_a_tv"
            else:
                user_input[CONF_POSITION] = "" if user_input.get(CONF_POSITION) in (None, "default") else user_input[CONF_POSITION]
                return self.async_create_entry(data={**DEFAULTS, **user_input})
        o = {**DEFAULTS, **self.config_entry.options, **(user_input or {})}
        opt = lambda v, k: selector.SelectOptionDict(value=v, label=k)  # noqa: E731
        schema = vol.Schema({
            vol.Optional(CONF_TVS, default=o[CONF_TVS]): selector.EntitySelector(selector.EntitySelectorConfig(
                integration=PIPUP, domain="binary_sensor", multiple=True, **({"include_entities": tvs} if tvs else {}))),
            vol.Optional(CONF_TARGETS, default=o[CONF_TARGETS]): selector.SelectSelector(selector.SelectSelectorConfig(
                options=target_names(self.hass), multiple=True, custom_value=True)),
            vol.Required(CONF_MIN_PRIORITY, default=o[CONF_MIN_PRIORITY]): selector.SelectSelector(selector.SelectSelectorConfig(
                options=PRIORITIES, translation_key="priority", mode=selector.SelectSelectorMode.DROPDOWN)),
            vol.Required(CONF_NOTIFICATIONS, default=o[CONF_NOTIFICATIONS]): selector.BooleanSelector(),
            vol.Required(CONF_POSITION, default=o[CONF_POSITION] or "default"): selector.SelectSelector(selector.SelectSelectorConfig(
                options=["default", *POSITIONS], translation_key="position", mode=selector.SelectSelectorMode.DROPDOWN)),
            vol.Required(CONF_DURATION, default=o[CONF_DURATION]): selector.NumberSelector(selector.NumberSelectorConfig(
                min=0, max=3600, step=1, unit_of_measurement="s", mode=selector.NumberSelectorMode.BOX)),
            vol.Required(CONF_SKIP_OFF, default=o[CONF_SKIP_OFF]): selector.BooleanSelector(),
            vol.Required(CONF_BUTTONS, default=o[CONF_BUTTONS]): selector.BooleanSelector(),
            vol.Required(CONF_SNOOZE_MIN, default=o[CONF_SNOOZE_MIN]): selector.NumberSelector(selector.NumberSelectorConfig(
                min=5, max=1440, step=5, unit_of_measurement="min", mode=selector.NumberSelectorMode.BOX)),
        })
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors,
                                    description_placeholders={"count": str(len(tvs))})
