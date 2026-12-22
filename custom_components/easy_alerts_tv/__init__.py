"""Easy Alerts TV (Ltek): Easy Alerts & Popups' alerts as PiPup popups on Android TVs."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later

from .bridge import Bridge
from .const import CATCH_UP_DELAY, DOMAIN
from .panel import async_add_tab, async_add_test_card, async_register_panel, async_register_static, async_remove_panel, async_remove_tab


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from . import websocket  # noqa: PLC0415

    bridge = Bridge(hass, dict(entry.options))
    await bridge.async_load()
    bridge.start()
    hass.data[DOMAIN] = bridge
    entry.runtime_data = bridge
    websocket.async_register(hass)
    if not hass.data.get(f"{DOMAIN}_view"):
        from .banner import BannerView  # noqa: PLC0415

        try:
            hass.http.register_view(BannerView(hass))
            hass.data[f"{DOMAIN}_view"] = True
        except Exception:  # noqa: BLE001 - no http (tests): banners go as PiPup popups
            pass
    await async_register_static(hass)
    await async_register_panel(hass)
    async_add_tab(hass)
    async_add_test_card(hass)

    # What's on now, onto the TVs (and what ended while Home Assistant was off, off them), once it has checked
    @callback
    def _later(_now=None) -> None:
        hass.async_create_task(bridge.sync())

    @callback
    def _started(_event=None) -> None:
        entry.async_on_unload(async_call_later(hass, CATCH_UP_DELAY, _later))

    if hass.state is CoreState.running:
        _started()
    else:
        entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _started))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    bridge: Bridge = entry.runtime_data
    bridge.stop()
    hass.data.pop(DOMAIN, None)
    async_remove_panel(hass)
    async_remove_tab(hass)
    return True
