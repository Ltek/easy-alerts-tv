"""Diagnostics: the settings, what's on the TVs now, and the last 100 things done (shown, closed, skipped, errors)."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import EASY_ALERTS, PIPUP, VERSION


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    b = entry.runtime_data
    return {"version": VERSION, "options": b.opts, "on_tvs_now": b.shown, "log": list(b.log),
            "pipup_show": hass.services.has_service(PIPUP, "show"),
            "easy_alerts_acknowledge": hass.services.has_service(EASY_ALERTS, "acknowledge")}
