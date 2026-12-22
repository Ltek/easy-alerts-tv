"""Diagnostics: the settings, each TV's health, what's on the TVs now and the last 200 things done."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import VERSION


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    b = entry.runtime_data
    return {"version": VERSION, "options": b.opts, "checks": b.checks(), "problems": b.problems(),
            "tvs": [b.health(t) for t in sorted({*b.popup_sensors(), *b.opts["tvs"]})],
            "on_tvs_now": b.shown, "log": list(b.log)}
