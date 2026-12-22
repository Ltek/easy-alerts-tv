"""The bridge: an Easy Alerts alert starts → a PiPup popup on each chosen TV; it clears, is acknowledged or snoozed →
the popup closes. The popup's buttons acknowledge or snooze the alert everywhere (Easy Alerts' own actions).

Only public interfaces on both sides: Easy Alerts' event easy_alerts_alert and actions easy_alerts.acknowledge,
.snooze and .list_active; ha-pipup's actions pipup.show / pipup.dismiss, its event pipup_button and its entities (a
TV's Popup, Screen, Connectivity, Permission problem sensors and its app update entity, found by their translation
keys on the TV's device). Nothing is imported from either.
"""

from __future__ import annotations

from collections import deque
import hashlib
import logging
import re
import time
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.storage import Store

from .banner import Pages
from .const import (
    BANNER_URL, CONF_BANNER_H, CONF_BANNER_W, CONF_LOOK, APP_BUTTONS, CAMERA_MODES, CONF_BUTTONS, CONF_CAMERA, CONF_CAMERA_MODE, CONF_COLORS, CONF_DURATION, CONF_LABEL,
    CONF_MIN_PRIORITY, CONF_NOTIFICATIONS, CONF_POSITION, CONF_SKIP_OFF, CONF_SNOOZE_MIN, CONF_TARGETS, CONF_TVS,
    DEFAULTS, DOMAIN, EASY_ALERTS, EASY_ALERTS_MIN, EVENT_ALERT, EVENT_BUTTON, LOG_KEPT, PIPUP, PRIORITIES, SHOWN_KEPT,
)

_LOGGER = logging.getLogger(__name__)
# The modern designs' colours by priority (Easy Alerts' designs: info 3,169,244, warning 255,152,0, critical 244,67,54)
_ACCENT = {"critical": "#f44336", "warning": "#ff9800", "info": "#03a9f4", "low": "#9e9e9e"}
_CARD = "#1c2333"  # the modern banners' card


def _mix(c: str, base: str, t: float) -> str:
    """c blended over base (t = how much of c): PiPup takes only solid colours, so a soft tint is mixed here."""
    a, b = [tuple(int(x[i:i + 2], 16) for i in (1, 3, 5)) for x in (c[:7], base)]
    return "#" + "".join(f"{round(b[i] + (a[i] - b[i]) * t):02x}" for i in range(3))


_HEX = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


def pipup_color(c: Any) -> str | None:
    """A colour as PiPup takes it (#RRGGBB or #AARRGGBB), or None."""
    c = str(c or "").strip()
    if not _HEX.match(c):
        return None
    return "#" + "".join(x * 2 for x in c[1:]) if len(c) == 4 else c
TEST_ID = "ea-test"
# The test card's samples: what each shows (as an alert's start would say it)
SAMPLES: dict[str, dict[str, Any]] = {
    "info": {"label": "Info", "message": "Washer done", "secondary": "The laundry is ready", "priority": "info"},
    "styled": {"label": "Leak", "message": "Kitchen sink: water!", "secondary": "Check under the sink", "priority": "warning", "color": "#00bcd4"},
    "critical": {"label": "Smoke", "message": "Smoke in the kitchen", "secondary": "", "priority": "critical"},
    "notification": {"label": "", "message": "Bypasses - All Off", "secondary": "All bypasses are now off.", "priority": "info", "notification": True},
    "camera": {"label": "Doorbell", "message": "Someone is at the front door", "secondary": "Live picture (MJPEG)", "priority": "warning"},
    "camera_stream": {"label": "Doorbell", "message": "Someone is at the front door", "secondary": "Video stream (HLS)", "priority": "warning"},
    "buttons": {"label": "Test", "message": "Press Acknowledge or Snooze with the remote", "secondary": "The press shows on the test card", "priority": "info"},
    "position": {"label": "", "message": "Position", "secondary": "", "priority": "info"},
    "banner": {"label": "", "message": "Easy Alerts' own banner", "secondary": "The same drawing as on a screen", "priority": "info"},
}
# The test card's banner looks: modern designs (d:<id>, as the Styles tab's Modern ones), and one classic to compare
BANNER_LOOKS = ["d:info", "d:doorbell", "d:water-leak", "d:fire", "d:alarm-triggered", "d:toxic", "d:nuclear",
                "d:washing-machine-drum", "d:soft", "info"]
BANNER_LOOK_NAMES = {"d:info": "Info", "d:doorbell": "Doorbell", "d:water-leak": "Water leak", "d:fire": "Fire", "d:alarm-triggered": "Alarm triggered", "d:toxic": "Toxic", "d:nuclear": "Nuclear", "d:washing-machine-drum": "Washing machine (drum)", "d:soft": "Info (no animation)", "info": "Classic: Info"}
_LOOK_PRIO = {"d:doorbell": "critical", "d:water-leak": "critical", "d:fire": "critical", "d:alarm-triggered": "critical",
              "d:toxic": "critical", "d:nuclear": "critical"}


def popup_id(alert: str, key: str) -> str:
    """One popup per alert and entity, the same on every TV (sending it again only updates it)."""
    return "ea-" + hashlib.sha1(f"{alert}|{key}".encode()).hexdigest()[:16]  # noqa: S324 - an id, not security


def version_tuple(v: Any) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", str(v or ""))[:4])


def modern_look(acc: str) -> dict[str, Any]:
    """PiPup's fields for the modern banners' look in the alert's colour (PiPup takes solid colours only, so the soft
    tints are mixed into the dark card here)."""
    return {"background_color": _CARD, "title_color": "#e8eaed", "message_color": "#aab3bf", "corner_radius": 14,
            "border_color": _mix(acc, _CARD, .45), "border_width": 2,
            "button_color": _mix(acc, _CARD, .12), "button_text_color": "#e8eaed", "button_border_color": _mix(acc, _CARD, .35),
            "button_focus_color": _mix(acc, _CARD, .55), "button_corner_radius": 14}


def _dur(m: int) -> str:
    return f"{m // 60} h" if m % 60 == 0 else f"{m} min"


class Bridge:
    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        self.hass = hass
        self.opts = {**DEFAULTS, **(options or {})}
        self.shown: dict[str, dict[str, Any]] = {}  # popup id → {alert, entity, name, title, tvs, t}
        self.log: deque[dict[str, Any]] = deque(maxlen=LOG_KEPT)
        self._store: Store = Store(hass, 1, DOMAIN)
        self._unsubs: list[CALLBACK_TYPE] = []
        self._warned: set[str] = set()
        self.version = 0  # changes with anything the page shows
        self.samples: dict[str, list[str]] = {}  # the test card's popups on the TVs: id → TVs
        self.pages = Pages()  # the banners' pages (Easy Alerts' own banner on a TV)

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.shown = dict(data.get("shown") or {})
        self.log.extend(data.get("log") or [])

    def _save(self) -> None:
        self.version += 1
        self._store.async_delay_save(lambda: {"shown": self.shown, "log": list(self.log)}, 2)

    @callback
    def start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_ALERT, self._on_alert))
        self._unsubs.append(self.hass.bus.async_listen(EVENT_BUTTON, self._on_button))

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    def set_options(self, options: dict[str, Any]) -> None:
        self.opts = {**DEFAULTS, **(options or {})}
        self._save()

    def note(self, what: str, **more: Any) -> None:
        self.log.appendleft({"t": round(time.time(), 1), "what": what, **{k: v for k, v in more.items() if v not in (None, "", [])}})
        self._save()

    def clear_log(self) -> None:
        self.log.clear()
        self._save()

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

    # ── The TVs (as ha-pipup made them) ──────────────────────────────────────────────────────────────────────────
    def popup_sensors(self) -> list[str]:
        return sorted(e.entity_id for e in er.async_get(self.hass).entities.values()
                      if e.platform == PIPUP and e.domain == "binary_sensor" and e.translation_key == "popup")

    def _siblings(self, tv: str) -> dict[str, str]:
        """The TV's other PiPup entities, by translation key: screen, connectivity, permissions, app_update."""
        reg = er.async_get(self.hass)
        ent = reg.async_get(tv)
        if ent is None or not ent.device_id:
            return {}
        return {e.translation_key: e.entity_id for e in er.async_entries_for_device(reg, ent.device_id)
                if e.platform == PIPUP and e.translation_key}

    def screen_off(self, tv: str) -> bool:
        """True when ha-pipup says the TV's screen is off (its Screen sensor)."""
        sid = self._siblings(tv).get("screen")
        st = self.hass.states.get(sid) if sid else None
        return st is not None and st.state == "off"

    def health(self, tv: str) -> dict[str, Any]:
        """A TV as the page shows it: its name, whether it answers, its screen, permissions and app version."""
        reg = er.async_get(self.hass)
        ent = reg.async_get(tv)
        sib = self._siblings(tv)
        st = lambda k: self.hass.states.get(sib[k]) if k in sib else None  # noqa: E731
        dev = dr.async_get(self.hass).async_get(ent.device_id) if ent and ent.device_id else None
        app = st("app_update")
        out: dict[str, Any] = {
            "entity": tv, "exists": ent is not None, "chosen": tv in self.opts[CONF_TVS],
            "name": (dev.name_by_user or dev.name) if dev else (ent.original_name if ent else tv),
            "online": None if st("connectivity") is None else st("connectivity").state == "on",
            "screen": None if st("screen") is None else st("screen").state,
            "permission_problem": None if st("permissions") is None else st("permissions").state == "on",
            "app": (app.attributes.get("installed_version") if app else None),
            "app_latest": (app.attributes.get("latest_version") if app else None),
            "popup": None if self.hass.states.get(tv) is None else self.hass.states.get(tv).state,
        }
        problems = []
        if not out["exists"]:
            problems.append("This TV is gone from the PiPup integration")
        elif out["online"] is False:
            problems.append("Doesn't answer (off, asleep, or off the network)")
        if out["permission_problem"]:
            problems.append("PiPup app is missing a permission: it accepts popups and shows nothing")
        if self.opts[CONF_BUTTONS] and out["app"] and version_tuple(out["app"]) < version_tuple(APP_BUTTONS):
            problems.append(f"PiPup app {out['app']} has no buttons (needs {APP_BUTTONS} or later)")
        out["problems"] = problems
        out["update"] = bool(out["app"] and out["app_latest"] and version_tuple(out["app_latest"]) > version_tuple(out["app"]))
        return out

    def checks(self) -> dict[str, Any]:
        """The integrations this needs: there, and new enough."""
        try:
            from homeassistant.loader import async_get_loaded_integration  # noqa: PLC0415

            ea_ver = str(async_get_loaded_integration(self.hass, EASY_ALERTS).version or "")
        except Exception:  # noqa: BLE001 - not loaded
            ea_ver = ""
        return {"pipup": self.hass.services.has_service(PIPUP, "show"),
                "easy_alerts": self.hass.services.has_service(EASY_ALERTS, "show"),
                "easy_alerts_version": ea_ver,
                "easy_alerts_new_enough": self.hass.services.has_service(EASY_ALERTS, "list_active")
                and (not ea_ver or version_tuple(ea_ver) >= version_tuple(EASY_ALERTS_MIN)),
                "easy_alerts_min": EASY_ALERTS_MIN}

    def problems(self) -> list[dict[str, str]]:
        c = self.checks()
        out = []
        if not c["easy_alerts"]:
            out.append({"what": "Easy Alerts & Popups isn't set up", "how": "Install it and add it under Devices & services."})
        elif not c["easy_alerts_new_enough"]:
            out.append({"what": f"Easy Alerts & Popups {c['easy_alerts_version'] or ''} is too old".replace("  ", " "),
                        "how": f"Update it in HACS to {EASY_ALERTS_MIN} or later, then restart Home Assistant."})
        if not c["pipup"]:
            out.append({"what": "The PiPup integration isn't set up", "how": "Install mhoogenbosch/ha-pipup from HACS and add your TVs there."})
        if not self.opts[CONF_TVS]:
            out.append({"what": "No TVs chosen", "how": "Turn on a TV on the TVs tab."})
        for tv in self.opts[CONF_TVS]:
            h = self.health(tv)
            out += [{"what": f"{h['name']}: {p}", "how": "", "tv": tv} for p in h["problems"]]
        return out

    # ── What a TV shows ────────────────────────────────────────────────────────────────────────────────────────
    def payload(self, d: dict[str, Any], pid: str) -> dict[str, Any]:
        """pipup.show's fields for a started alert: its banner's words, its priority (or its style's colour) as the
        border, its popup's camera, and the buttons."""
        o = self.opts
        title = str(d.get("message") or d.get("name") or "Alert")
        if o[CONF_LABEL] and d.get("label") and str(d["label"]).casefold() not in title.casefold():
            title = f"{d['label']} · {title}"
        acc = self.accent(d)
        # every popup in the modern banners' look: their dark card, rounded, a soft border in the alert's colour
        out: dict[str, Any] = {"popup_id": pid, "title": title, "duration": int(o[CONF_DURATION]), **modern_look(acc)}
        if d.get("secondary"):
            out["message"] = d["secondary"]
        if o[CONF_CAMERA] and str(d.get("camera") or "").startswith("camera."):
            out["camera_entity"] = d["camera"]
            out["camera_mode"] = o[CONF_CAMERA_MODE] if o[CONF_CAMERA_MODE] in CAMERA_MODES else "mjpeg"
        if o[CONF_POSITION]:
            out["position"] = o[CONF_POSITION]
        if o[CONF_BUTTONS]:
            out["buttons"] = [{"id": "ack", "label": "Acknowledge"},
                              {"id": "snooze", "label": f"Snooze {_dur(int(o[CONF_SNOOZE_MIN]))}"}]
        if (d.get("force_look") or o[CONF_LOOK]) == "banner" and "camera_entity" not in out:
            url = self.banner_url(d, pid)
            if url:  # Easy Alerts' own banner, in a see-through web popup: no PiPup text, frame or border
                for k in ("title", "message", "border_color", "title_color", "message_color", "corner_radius"):
                    out.pop(k, None)
                out.update(web_url=url, transparent=True, media_width=int(o[CONF_BANNER_W]), media_height=int(o[CONF_BANNER_H]),
                           background_color="#00000000", padding=0, border_width=0, media_full_bleed=True)
        return out

    def accent(self, d: dict[str, Any]) -> str:
        """The alert's colour for its popup and buttons: its style's (Easy Alerts' accent: the style's colour, else its
        design's or theme's), else its priority's. With Style colour off, always the priority's."""
        if self.opts[CONF_COLORS]:
            for c in (d.get("accent"), d.get("color")):
                if (col := pipup_color(c)) and len(col) == 7:
                    return col.lower()
        return _ACCENT.get(str(d.get("priority")), _ACCENT["info"])

    def base_url(self) -> str | None:
        """Home Assistant's address as a TV on the home network reaches it."""
        from homeassistant.helpers.network import NoURLAvailableError, get_url  # noqa: PLC0415

        for kw in ({"allow_external": False, "allow_cloud": False}, {"allow_cloud": False}, {}):
            try:
                return get_url(self.hass, **kw)
            except NoURLAvailableError:
                continue
        return None

    def banner_url(self, d: dict[str, Any], pid: str) -> str | None:
        """A page that draws the alert's banner as a screen does, at an unguessable link."""
        base = self.base_url()
        if not base:
            self.note("error", alert=d.get("name"), error="No address for Home Assistant (Settings → System → Network): sent as a PiPup popup")
            return None
        label = d.get("label") if self.opts[CONF_LABEL] else ""
        banner = {"message": str(d.get("message") or d.get("name") or "Alert"), "priority": str(d.get("priority") or "info"),
                  "duration": 0, "dismissible": False, "badge": False if d.get("label_hidden") or not self.opts[CONF_LABEL] else (label or None)}
        if d.get("secondary"):
            banner["title"] = str(d["secondary"])
        if d.get("icon"):
            banner["icon"] = str(d["icon"])
        style_def = dict(d.get("style_def") or {})
        if self.opts[CONF_COLORS] and d.get("color") and "color" not in style_def:
            style_def["color"] = d["color"]
        tok = self.pages.add({k: v for k, v in banner.items() if v is not None}, style_def, pid, str(d.get("name") or "Alert"))
        return f"{base.rstrip('/')}{BANNER_URL}/{tok}"

    async def _call(self, service: str, tv: str, data: dict[str, Any]) -> str | None:
        """None when it worked, else the error."""
        if not self.hass.services.has_service(PIPUP, service):
            if service not in self._warned:
                self._warned.add(service)
                _LOGGER.warning("Easy Alerts TV: the action %s.%s isn't there. Is the PiPup integration installed?", PIPUP, service)
            return f"no {PIPUP}.{service} (PiPup not installed?)"
        try:
            await self.hass.services.async_call(PIPUP, service, {"entity_id": tv, **data}, blocking=True)
        except Exception as err:  # noqa: BLE001 - one TV's failure is logged; the others still get it
            _LOGGER.warning("Easy Alerts TV: %s.%s on %s failed: %s", PIPUP, service, tv, err)
            return str(err)[:300] or type(err).__name__
        return None

    # ── Events ─────────────────────────────────────────────────────────────────────────────────────────────────
    async def _on_alert(self, ev: Event) -> None:
        d = dict(ev.data)
        pid = popup_id(str(d.get("alert")), str(d.get("key")))
        if d.get("state") == "started":
            await self.show(d, pid)
        elif d.get("state") in ("cleared", "acknowledged", "snoozed"):
            await self.close(pid, str(d.get("state")))

    async def show(self, d: dict[str, Any], pid: str) -> list[str]:
        why = self.wanted(d)
        if why:
            self.note("skipped", alert=d.get("name"), entity=d.get("entity"), why=why)
            return []
        data = self.payload(d, pid)
        sent = []
        for tv in self.opts[CONF_TVS]:
            if self.opts[CONF_SKIP_OFF] and self.screen_off(tv):
                self.note("skipped", alert=d.get("name"), tvs=[tv], why="its screen is off")
                continue
            err = await self._call("show", tv, data)
            if err:
                self.note("error", alert=d.get("name"), tvs=[tv], error=err)
            else:
                sent.append(tv)
        if sent:
            self.shown[pid] = {"alert": d.get("alert"), "entity": d.get("entity"), "name": d.get("name"),
                               "title": data.get("title") or d.get("message"), "tvs": sent, "t": round(time.time())}
            while len(self.shown) > SHOWN_KEPT:
                self.shown.pop(next(iter(self.shown)))
            self.note("shown", alert=d.get("name"), entity=d.get("entity"), tvs=sent, title=data.get("title") or d.get("message"),
                      camera=data.get("camera_entity"))
        return sent

    async def close(self, pid: str, why: str) -> bool:
        s = self.shown.pop(pid, None)
        if s is None:
            return False
        for tv in s["tvs"]:
            err = await self._call("dismiss", tv, {"popup_id": pid})
            if err:
                self.note("error", alert=s.get("name"), tvs=[tv], error=err)
        self.note("closed", alert=s.get("name"), entity=s.get("entity"), tvs=s["tvs"], why=why)
        return True

    async def close_all(self) -> int:
        n = 0
        for pid in list(self.shown):
            n += await self.close(pid, "closed from the page")
        return n

    async def _on_button(self, ev: Event) -> None:
        pid = str(ev.data.get("popup_id") or "")
        if pid.startswith(TEST_ID):
            self.note("button", alert="Test", button=ev.data.get("button"), why=f"pressed on {ev.data.get('device_name') or 'a TV'}: it works")
            for tv in {*self.samples.get(pid, []), *(self.opts[CONF_TVS] or [])}:
                await self._call("dismiss", tv, {"popup_id": pid})
            self.samples.pop(pid, None)
            return
        s = self.shown.get(pid)
        if s is None or ev.data.get("button") not in ("ack", "snooze"):
            return
        snooze = ev.data["button"] == "snooze"
        data: dict[str, Any] = {"alert": s["alert"], "entity": s["entity"]}
        if snooze:
            data["minutes"] = int(self.opts[CONF_SNOOZE_MIN])
        self.note("button", alert=s.get("name"), entity=s.get("entity"), button=ev.data["button"],
                  why=f"pressed on {ev.data.get('device_name')}" if ev.data.get("device_name") else None)
        try:
            await self.hass.services.async_call(EASY_ALERTS, "snooze" if snooze else "acknowledge", data, blocking=True)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Easy Alerts TV: couldn't %s %s: %s", "snooze" if snooze else "acknowledge", s.get("name"), err)
            self.note("error", alert=s.get("name"), error=str(err)[:300])
        await self.close(pid, "snoozed" if snooze else "acknowledged")  # (its own event closes it too; once is enough)

    # ── Catching up (after a restart, or from the page) ──────────────────────────────────────────────────────────
    async def sync(self) -> dict[str, int]:
        """What's on the TVs = what's on now: closes popups whose alert ended while Home Assistant was down, and shows
        the alerts on now that the TVs don't have (Easy Alerts doesn't send a start again for an alert already on)."""
        if not self.hass.services.has_service(EASY_ALERTS, "list_active"):
            self.note("error", error="Easy Alerts & Popups has no easy_alerts.list_active: update it to catch up")
            return {"closed": 0, "shown": 0}
        try:
            res = await self.hass.services.async_call(EASY_ALERTS, "list_active", {}, blocking=True, return_response=True)
        except Exception as err:  # noqa: BLE001
            self.note("error", error=f"couldn't read the active alerts: {err}"[:300])
            return {"closed": 0, "shown": 0}
        active = {popup_id(str(a.get("alert")), str(a.get("key"))): a for a in (res or {}).get("active") or []}
        closed = shown = 0
        for pid in [p for p in self.shown if p not in active]:
            closed += await self.close(pid, "ended while Home Assistant was off")
        for pid, a in active.items():
            if pid not in self.shown and not self.wanted(a):
                shown += bool(await self.show(a, pid))
        if closed or shown:
            self.note("synced", why=f"{shown} shown, {closed} closed")
        return {"closed": closed, "shown": shown}

    async def sample(self, tv: str, kind: str, camera: str = "", position: str = "", look: str = "") -> str | None:
        """One of the test card's samples on one TV, with the current settings (30 s; a position 4 s)."""
        if kind not in SAMPLES:
            return f"no sample {kind}"
        d = {"alert": "test", "name": f"Test: {kind}", **SAMPLES[kind]}
        if kind in ("camera", "camera_stream"):
            if not camera.startswith("camera."):
                return "pick a camera first"
            d["camera"] = camera
        if kind == "position":
            d["message"] = f"Position: {position.replace('_', ' ')}"
        if kind == "banner":  # Easy Alerts' own banner, whatever the Look setting, in a preset style
            look = look if look in BANNER_LOOKS else BANNER_LOOKS[0]
            d.update(force_look="banner", style_def={"look": look}, label="Test", priority=_LOOK_PRIO.get(look, "info"),
                     message=f"Easy Alerts banner: {BANNER_LOOK_NAMES.get(look, look)}")
        pid = f"{TEST_ID}-{kind}"
        data = {**self.payload(d, pid), "duration": 4 if kind == "position" else 30}
        if kind in ("camera", "camera_stream"):  # whatever the Camera settings: the live picture (in a web view), or the video stream
            data.update(camera_entity=camera, camera_mode="stream" if kind == "camera_stream" else "mjpeg")
        if kind == "position":
            data["position"] = position
            data.pop("buttons", None)
        if kind == "buttons":
            data["buttons"] = [{"id": "ack", "label": "Acknowledge"}, {"id": "snooze", "label": f"Snooze {_dur(int(self.opts[CONF_SNOOZE_MIN]))}"}]
        err = await self._call("show", tv, data)
        if not err:
            self.samples.setdefault(pid, [])
            if tv not in self.samples[pid]:
                self.samples[pid].append(tv)
        if kind != "position" or err:
            self.note("error" if err else "test", alert=d["name"], tvs=[tv], title=data.get("title") or d.get("message"), error=err)
        return err

    async def clear_samples(self) -> int:
        n = 0
        for pid, tvs in list(self.samples.items()):
            for tv in tvs:
                n += not await self._call("dismiss", tv, {"popup_id": pid})
            self.samples.pop(pid, None)
        self.note("test", alert="Test", why=f"closed the test popups ({n})")
        return n

    def verdict(self, step: str, ok: bool, tv: str = "") -> None:
        self.note("verdict", alert=f"{'✓ Pass' if ok else '✗ Fail'}: {step}", tvs=[tv] if tv else [], ok=ok)

    async def test(self, tv: str) -> str | None:
        """A sample popup on one TV, with the current settings (15 s)."""
        d = {"alert": "test", "name": "Test", "label": "Test", "message": "Easy Alerts TV works",
             "secondary": "This is how an alert looks on this TV.", "priority": "info", "color": ""}
        data = {**self.payload(d, TEST_ID), "duration": 15}
        if self.opts[CONF_BUTTONS]:
            data["buttons"] = [{"id": "ok", "label": "OK"}]
        err = await self._call("show", tv, data)
        self.note("error" if err else "test", alert="Test", tvs=[tv], error=err)
        return err
