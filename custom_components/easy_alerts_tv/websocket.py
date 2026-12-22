"""The page's websocket commands (admins only): state, save, test, sync, close, clear_log."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import (
    CAMERA_MODES, CONF_BUTTONS, CONF_CAMERA, CONF_CAMERA_MODE, CONF_COLORS, CONF_DURATION, CONF_LABEL, CONF_MIN_PRIORITY,
    CONF_NOTIFICATIONS, CONF_POSITION, CONF_SIDEBAR, CONF_SKIP_OFF, CONF_SNOOZE_MIN, CONF_TARGETS, CONF_TVS, DEFAULTS,
    DOMAIN, EASY_ALERTS, POSITIONS, PRIORITIES, VERSION, CONF_LOOK, CONF_BANNER_W, CONF_BANNER_H, LOOKS,
)

OPTIONS_SCHEMA = vol.Schema({
    vol.Optional(CONF_TVS): [vol.All(str, vol.Match(r"^binary_sensor\.[a-z0-9_]+$"))],
    vol.Optional(CONF_TARGETS): [vol.All(str, vol.Length(max=60))],
    vol.Optional(CONF_MIN_PRIORITY): vol.In(PRIORITIES),
    vol.Optional(CONF_NOTIFICATIONS): bool, vol.Optional(CONF_LABEL): bool, vol.Optional(CONF_COLORS): bool,
    vol.Optional(CONF_CAMERA): bool, vol.Optional(CONF_CAMERA_MODE): vol.In(CAMERA_MODES),
    vol.Optional(CONF_POSITION): vol.In(["", *POSITIONS]),
    vol.Optional(CONF_DURATION): vol.All(vol.Coerce(int), vol.Range(min=0, max=3600)),
    vol.Optional(CONF_SKIP_OFF): bool, vol.Optional(CONF_BUTTONS): bool,
    vol.Optional(CONF_SNOOZE_MIN): vol.All(vol.Coerce(int), vol.Range(min=5, max=1440)),
    vol.Optional(CONF_SIDEBAR): bool,
    vol.Optional(CONF_LOOK): vol.In(LOOKS),
    vol.Optional(CONF_BANNER_W): vol.All(vol.Coerce(int), vol.Range(min=200, max=1920)),
    vol.Optional(CONF_BANNER_H): vol.All(vol.Coerce(int), vol.Range(min=60, max=1080)),
})


from .bridge import BANNER_LOOK_NAMES, BANNER_LOOKS  # noqa: E402


def _bridge(hass: HomeAssistant):
    return hass.data.get(DOMAIN)


@callback
def async_register(hass: HomeAssistant) -> None:
    if hass.data.get(f"{DOMAIN}_ws"):
        return
    hass.data[f"{DOMAIN}_ws"] = True
    for h in (ws_state, ws_save, ws_test, ws_sync, ws_close, ws_clear_log, ws_sample, ws_clear_samples, ws_verdict):
        websocket_api.async_register_command(hass, h)


def state(hass: HomeAssistant) -> dict[str, Any]:
    b = _bridge(hass)
    hub = hass.data.get(EASY_ALERTS)
    tvs = sorted({*b.popup_sensors(), *b.opts[CONF_TVS]})
    return {"version": VERSION, "options": b.opts, "defaults": DEFAULTS, "positions": POSITIONS, "camera_modes": CAMERA_MODES, "banner_looks": BANNER_LOOKS, "banner_look_names": BANNER_LOOK_NAMES,
            "tvs": [b.health(t) for t in tvs], "targets": sorted(getattr(hub, "targets", None) or {}),
            "shown": [{"popup_id": k, **v} for k, v in reversed(list(b.shown.items()))], "log": list(b.log),
            "checks": b.checks(), "problems": b.problems(), "rev": b.version}


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/state"})
@websocket_api.require_admin
@callback
def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if _bridge(hass) is None:
        connection.send_error(msg["id"], "not_set_up", "Easy Alerts TV isn't set up: add it under Devices & services.")
        return
    connection.send_result(msg["id"], state(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/save", vol.Required("options"): dict})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    if b is None:
        connection.send_error(msg["id"], "not_set_up", "Easy Alerts TV isn't set up.")
        return
    try:
        new = OPTIONS_SCHEMA({k: v for k, v in msg["options"].items() if k in DEFAULTS})
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid", f"Not saved: {err}")
        return
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    opts = {**DEFAULTS, **entry.options, **new}
    sidebar_changed = bool(opts[CONF_SIDEBAR]) != bool({**DEFAULTS, **entry.options}[CONF_SIDEBAR])
    b.set_options(opts)
    hass.config_entries.async_update_entry(entry, options=opts)
    if sidebar_changed:
        from .panel import async_register_panel  # noqa: PLC0415

        await async_register_panel(hass, bool(opts[CONF_SIDEBAR]))
    connection.send_result(msg["id"], state(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/test", vol.Required("tv"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    err = await b.test(msg["tv"]) if b else "not set up"
    connection.send_result(msg["id"], {"error": err, "state": state(hass) if b else None})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/sync"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_sync(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    res = await b.sync() if b else {}
    connection.send_result(msg["id"], {**res, "state": state(hass) if b else None})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/close", vol.Optional("popup_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_close(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    n = (await b.close(msg["popup_id"], "closed from the page") if msg.get("popup_id") else await b.close_all()) if b else 0
    connection.send_result(msg["id"], {"closed": int(n), "state": state(hass) if b else None})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/clear_log"})
@websocket_api.require_admin
@callback
def ws_clear_log(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    if b:
        b.clear_log()
    connection.send_result(msg["id"], state(hass) if b else None)


# ── The test card (custom:easy-alerts-tv-test-card) ──────────────────────────────────────────────────────────────
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/sample", vol.Required("tv"): str, vol.Required("kind"): str,
                                  vol.Optional("camera", default=""): str, vol.Optional("position", default=""): vol.In(["", *POSITIONS]),
                                  vol.Optional("look", default=""): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_sample(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    err = await b.sample(msg["tv"], msg["kind"], msg["camera"], msg["position"], msg["look"]) if b else "not set up"
    connection.send_result(msg["id"], {"error": err})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/clear_samples"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_clear_samples(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    connection.send_result(msg["id"], {"closed": await b.clear_samples() if b else 0})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/verdict", vol.Required("step"): vol.All(str, vol.Length(max=80)),
                                  vol.Required("ok"): bool, vol.Optional("tv", default=""): str})
@websocket_api.require_admin
@callback
def ws_verdict(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    b = _bridge(hass)
    if b:
        b.verdict(msg["step"], msg["ok"], msg["tv"])
    connection.send_result(msg["id"])
