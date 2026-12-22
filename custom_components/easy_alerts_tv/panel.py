"""Easy Alerts TV's files and page: its tab (TVs) on the Easy Alerts & Popups page, the test card, and a page behind the
integration's Configure that opens that tab."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN, EASY_ALERTS_ADDONS, PANEL_FILE, PANEL_URL_PATH, TAB_FILE, TEST_CARD_FILE, URL_BASE, VERSION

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

        bust = _bust(TEST_CARD_FILE)  # the version and the file's time: a new build is a new URL, never an old copy
        frontend.add_extra_js_url(hass, f"{URL_BASE}/{TEST_CARD_FILE}?v={VERSION}&m={bust}")
        hass.data[f"{DOMAIN}_card"] = True
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Easy Alerts TV: test card not added: %s", err)


def _bust(name: str) -> int:
    try:
        return int((FRONTEND / name).stat().st_mtime)
    except OSError:
        return 0


def async_add_tab(hass: HomeAssistant) -> None:
    """Its tab (TVs) on the Easy Alerts & Popups page, and its findings on that page's Status tab."""

    def status(_hass: HomeAssistant) -> list[dict]:
        b = _hass.data.get(DOMAIN)
        return [{"level": "problem", "key": p.get("tv") or p["what"], "name": "Easy Alerts TV",
                 "text": f"{p['what']}." + (f" {p['how']}" if p.get("how") else "")} for p in (b.problems() if b else [])]

    hass.data.setdefault(EASY_ALERTS_ADDONS, {})["tv"] = {
        "tab": "tvs", "title": "TVs", "icon": "mdi:television-guide",
        "module": f"{URL_BASE}/{TAB_FILE}?v={VERSION}&m={_bust(TAB_FILE)}", "status": status}


def async_remove_tab(hass: HomeAssistant) -> None:
    (hass.data.get(EASY_ALERTS_ADDONS) or {}).pop("tv", None)


async def async_register_panel(hass: HomeAssistant, sidebar: bool = False) -> None:
    """Behind the integration's Configure only: it opens the TVs tab on the Easy Alerts & Popups page."""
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
            sidebar_title=None, sidebar_icon=None,
            module_url=f"{URL_BASE}/{PANEL_FILE}?v={VERSION}&m={bust}", require_admin=True, config_panel_domain=DOMAIN)
    except Exception as err:  # noqa: BLE001 - no frontend (tests, safe mode)
        _LOGGER.warning("Easy Alerts TV: page not registered: %s", err)


def async_remove_panel(hass: HomeAssistant) -> None:
    try:
        from homeassistant.components import frontend  # noqa: PLC0415

        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    except Exception:  # noqa: BLE001
        pass
