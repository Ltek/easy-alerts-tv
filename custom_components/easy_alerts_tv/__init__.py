"""Easy Alerts TV (Ltek): Easy Alerts & Popups' alerts as PiPup popups on Android TVs."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .bridge import Bridge
from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    bridge = Bridge(hass, dict(entry.options))
    bridge.start()
    hass.data[DOMAIN] = bridge
    entry.runtime_data = bridge
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    bridge: Bridge = entry.runtime_data
    bridge.stop()
    hass.data.pop(DOMAIN, None)
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
