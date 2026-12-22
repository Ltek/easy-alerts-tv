"""The page (a sidebar panel, admins only): Status, TVs, Alerts, Activity. Also behind the integration's entry."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN, PANEL_FILE, PANEL_URL_PATH, TEST_CARD_FILE, URL_BASE, VERSION

_LOGGER = logging.getLogger(__name__)
FRONTEND = Path(__file__).parent / "frontend"


async def async_register_static(hass: HomeAssistant) -> None:
    if hass.data.get(f"{DOMAIN}_static"):
        return
    try:
        from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

        await hass.http.async_register_static_paths([StaticPathConfig(URL_BASE, str(FRONTEND), False)])
        hass.data[f"{DOMAIN}_static"] = True
    except Exception as err:  # noqa: BLE001 - no http (tests): the bridge still works
        _LOGGER.debug("Easy Alerts TV: page files not served: %s", err)


def async_add_test_card(hass: HomeAssistant) -> None:
    """The test card on every dashboard (custom:easy-alerts-tv-test-card), as long as the integration is set up."""
    if hass.data.get(f"{DOMAIN}_card"):
        return
    try:
        from homeassistant.components import frontend  # noqa: PLC0415

        try:  # the version and the file's time: a new build is a new URL, so browsers never keep an old copy
            bust = int((FRONTEND / TEST_CARD_FILE).stat().st_mtime)
        except OSError:
            bust = 0
        frontend.add_extra_js_url(hass, f"{URL_BASE}/{TEST_CARD_FILE}?v={VERSION}&m={bust}")
        hass.data[f"{DOMAIN}_card"] = True
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Easy Alerts TV: test card not added: %s", err)


async def async_register_panel(hass: HomeAssistant, sidebar: bool = True) -> None:
    try:
        from homeassistant.components import frontend, panel_custom  # noqa: PLC0415
    except ImportError:
        return
    try:
        bust = int((FRONTEND / PANEL_FILE).stat().st_mtime)
    except OSError:
        bust = 0
    try:
        if PANEL_URL_PATH in hass.data.get(frontend.DATA_PANELS, {}):
            frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
        await panel_custom.async_register_panel(
            hass, frontend_url_path=PANEL_URL_PATH, webcomponent_name="easy-alerts-tv-panel",
            sidebar_title="Easy Alerts TV" if sidebar else None, sidebar_icon="mdi:television-guide" if sidebar else None,
            module_url=f"{URL_BASE}/{PANEL_FILE}?v={VERSION}&m={bust}", require_admin=True, config_panel_domain=DOMAIN)
    except Exception as err:  # noqa: BLE001 - no frontend (tests, safe mode)
        _LOGGER.warning("Easy Alerts TV: page not registered: %s", err)


def async_remove_panel(hass: HomeAssistant) -> None:
    try:
        from homeassistant.components import frontend  # noqa: PLC0415

        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    except Exception:  # noqa: BLE001
        pass
