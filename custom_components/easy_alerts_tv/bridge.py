"""The bridge: an Easy Alerts alert starts → a PiPup popup on each chosen TV; it clears, is acknowledged or snoozed →
the popup closes. The popup's buttons acknowledge or snooze the alert everywhere (Easy Alerts' own actions).

Only public interfaces on both sides: Easy Alerts' event easy_alerts_alert and actions easy_alerts.acknowledge /
.snooze; ha-pipup's actions pipup.show / pipup.dismiss and its event pipup_button. Nothing is imported from either.
"""

from __future__ import annotations

from collections import deque
import hashlib
import logging
import time
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_BUTTONS, CONF_DURATION, CONF_MIN_PRIORITY, CONF_NOTIFICATIONS, CONF_POSITION, CONF_SKIP_OFF, CONF_SNOOZE_MIN,
    CONF_TARGETS, CONF_TVS, DEFAULTS, EASY_ALERTS, EVENT_ALERT, EVENT_BUTTON, LOG_KEPT, PIPUP, PRIORITIES,
)

_LOGGER = logging.getLogger(__name__)
_URGENCY = {"critical": "critical", "warning": "warning", "info": "info", "low": "info"}


def popup_id(alert: str, key: str) -> str:
    """One popup per alert and entity, the same on every TV (sending it again only updates it)."""
    return "ea-" + hashlib.sha1(f"{alert}|{key}".encode()).hexdigest()[:16]  # noqa: S324 - an id, not security


class Bridge:
    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        self.hass = hass
        self.opts = {**DEFAULTS, **(options or {})}
        self.shown: dict[str, dict[str, Any]] = {}  # popup id → {alert, entity, name, tvs}
        self.log: deque[dict[str, Any]] = deque(maxlen=LOG_KEPT)
        self._unsubs: list[CALLBACK_TYPE] = []
        self._warned: set[str] = set()

    @callback
    def start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_ALERT, self._on_alert))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_BUTTON, self._on_button))

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    def _note(self, what: str, **more: Any) -> None:
        self.log.appendleft({"t": round(time.time(), 1), "what": what, **{k: v for k, v in more.items() if v not in (None, "", [])}})

    # ── Which alerts ───────────────────────────────────────────────────────────────────────────────────────────
    def wanted(self, d: dict[str, Any]) -> str | None:
        """None when the alert goes to the TVs, else why not."""
        o = self.opts
        if not o[CONF_TVS]:
            return "no TVs chosen"
        if d.get("notification") and not o[CONF_NOTIFICATIONS]:
            return "notifications are off"
        p = str(d.get("priority") or "info")
        if PRIORITIES.index(p if p in PRIORITIES else "info") < PRIORITIES.index(o[CONF_MIN_PRIORITY]):
            return f"priority {p} is below {o[CONF_MIN_PRIORITY]}"
        if o[CONF_TARGETS] and not set(o[CONF_TARGETS]) & set(d.get("targets") or []):
            return "not in the chosen targets"
        return None

    # ── The TVs ────────────────────────────────────────────────────────────────────────────────────────────────
    def screen_off(self, tv: str) -> bool:
        """True when ha-pipup says the TV's screen is off (its Screen sensor, on the same device)."""
        reg = er.async_get(self.hass)
        ent = reg.async_get(tv)
        if ent is None or not ent.device_id:
            return False
        for e in er.async_entries_for_device(reg, ent.device_id):
            if e.platform == PIPUP and e.domain == "binary_sensor" and e.translation_key == "screen":
                st = self.hass.states.get(e.entity_id)
                return st is not None and st.state == "off"
        return False

    def payload(self, d: dict[str, Any], pid: str) -> dict[str, Any]:
        """pipup.show's fields for a started alert: its banner's words, its priority as the border."""
        o = self.opts
        out: dict[str, Any] = {"popup_id": pid, "title": d.get("message") or d.get("name") or "Alert",
                               "urgency": _URGENCY.get(str(d.get("priority")), "info"), "duration": int(o[CONF_DURATION])}
        if d.get("secondary"):
            out["message"] = d["secondary"]
        if o[CONF_POSITION]:
            out["position"] = o[CONF_POSITION]
        if o[CONF_BUTTONS]:
            out["buttons"] = [{"id": "ack", "label": "Acknowledge"},
                              {"id": "snooze", "label": f"Snooze {_dur(int(o[CONF_SNOOZE_MIN]))}"}]
        return out

    async def _call(self, service: str, tv: str, data: dict[str, Any]) -> bool:
        if not self.hass.services.has_service(PIPUP, service):
            if service not in self._warned:
                self._warned.add(service)
                _LOGGER.warning("Easy Alerts TV: the action %s.%s isn't there. Is the PiPup integration installed?", PIPUP, service)
            self._note("error", tv=tv, error=f"no {PIPUP}.{service} (PiPup not installed?)")
            return False
        try:
            await self.hass.services.async_call(PIPUP, service, {"entity_id": tv, **data}, blocking=True)
        except Exception as err:  # noqa: BLE001 - one TV's failure is logged; the others still get it
            _LOGGER.warning("Easy Alerts TV: %s.%s on %s failed: %s", PIPUP, service, tv, err)
            self._note("error", tv=tv, action=service, error=str(err)[:300])
            return False
        return True

    # ── Events ─────────────────────────────────────────────────────────────────────────────────────────────────
    async def _on_alert(self, ev: Event) -> None:
        d = dict(ev.data)
        pid = popup_id(str(d.get("alert")), str(d.get("key")))
        if d.get("state") == "started":
            await self.show(d, pid)
        elif d.get("state") in ("cleared", "acknowledged", "snoozed"):
            await self.close(pid, str(d.get("state")))

    async def show(self, d: dict[str, Any], pid: str) -> None:
        why = self.wanted(d)
        if why:
            self._note("skipped", alert=d.get("name"), entity=d.get("entity"), why=why)
            return
        data = self.payload(d, pid)
        sent = []
        for tv in self.opts[CONF_TVS]:
            if self.opts[CONF_SKIP_OFF] and self.screen_off(tv):
                self._note("skipped", alert=d.get("name"), tv=tv, why="its screen is off")
                continue
            if await self._call("show", tv, data):
                sent.append(tv)
        if sent:
            self.shown[pid] = {"alert": d.get("alert"), "entity": d.get("entity"), "name": d.get("name"), "tvs": sent}
            while len(self.shown) > 200:
                self.shown.pop(next(iter(self.shown)))
            self._note("shown", alert=d.get("name"), entity=d.get("entity"), tvs=sent, title=data["title"])

    async def close(self, pid: str, why: str) -> None:
        s = self.shown.pop(pid, None)
        if s is None:
            return
        for tv in s["tvs"]:
            await self._call("dismiss", tv, {"popup_id": pid})
        self._note("closed", alert=s.get("name"), entity=s.get("entity"), tvs=s["tvs"], why=why)

    async def _on_button(self, ev: Event) -> None:
        pid = str(ev.data.get("popup_id") or "")
        s = self.shown.get(pid)
        if s is None or ev.data.get("button") not in ("ack", "snooze"):
            return
        snooze = ev.data["button"] == "snooze"
        data: dict[str, Any] = {"alert": s["alert"], "entity": s["entity"]}
        if snooze:
            data["minutes"] = int(self.opts[CONF_SNOOZE_MIN])
        self._note("button", alert=s.get("name"), entity=s.get("entity"), button=ev.data["button"], tv=ev.data.get("device_name"))
        try:
            await self.hass.services.async_call(EASY_ALERTS, "snooze" if snooze else "acknowledge", data, blocking=True)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Easy Alerts TV: couldn't %s %s: %s", "snooze" if snooze else "acknowledge", s.get("name"), err)
            self._note("error", alert=s.get("name"), error=str(err)[:300])
        await self.close(pid, "snoozed" if snooze else "acknowledged")  # (its own event closes it too; once is enough)


def _dur(m: int) -> str:
    return f"{m // 60} h" if m % 60 == 0 else f"{m} min"
