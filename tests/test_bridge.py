"""Easy Alerts TV: alerts (easy_alerts_alert) → PiPup popups (pipup.show / .dismiss), and the buttons back."""

from __future__ import annotations

from typing import Any

from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.easy_alerts_tv.bridge import popup_id
from custom_components.easy_alerts_tv.const import BANNER_URL, DOMAIN

LEAK = {"state": "started", "alert": "leak", "name": "Leak", "entity": "binary_sensor.sink", "key": "binary_sensor.sink||||=||\"on\"",
        "label": "Leak", "message": "Sink: water!", "secondary": "Check under the sink", "priority": "critical",
        "style": "", "look": "water", "popup": "", "targets": ["home-main"], "notification": False}


def _tv(hass: HomeAssistant, name: str, screen: str = "on") -> str:
    """A TV as ha-pipup makes it: a device with a Popup and a Screen sensor."""
    ce = MockConfigEntry(domain="pipup", title=name)
    ce.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=ce.entry_id, identifiers={("pipup", name)}, name=name)
    reg = er.async_get(hass)
    pop = reg.async_get_or_create("binary_sensor", "pipup", f"{name}_popup", device_id=dev.id, config_entry=ce,
                                  suggested_object_id=f"{name}_popup", translation_key="popup")
    scr = reg.async_get_or_create("binary_sensor", "pipup", f"{name}_screen", device_id=dev.id, config_entry=ce,
                                  suggested_object_id=f"{name}_screen", translation_key="screen")
    hass.states.async_set(pop.entity_id, "off")
    hass.states.async_set(scr.entity_id, screen)
    return pop.entity_id


ACTIVE: list[dict[str, Any]] = []


async def _setup(hass: HomeAssistant, **opts: Any) -> tuple[list[ServiceCall], list[ServiceCall]]:
    from homeassistant.core import SupportsResponse  # noqa: PLC0415

    pipup: list[ServiceCall] = []
    ea: list[ServiceCall] = []
    for s in ("show", "dismiss"):
        hass.services.async_register("pipup", s, pipup.append)
    for s in ("acknowledge", "snooze"):
        hass.services.async_register("easy_alerts", s, ea.append)
    hass.services.async_register("easy_alerts", "list_active", lambda c: {"active": list(ACTIVE)}, supports_response=SupportsResponse.ONLY)
    e = MockConfigEntry(domain=DOMAIN, title="Easy Alerts TV", options=opts)
    e.add_to_hass(hass)
    assert await hass.config_entries.async_setup(e.entry_id)
    await hass.async_block_till_done()
    return pipup, ea


async def _fire(hass: HomeAssistant, event: str, data: dict[str, Any]) -> None:
    hass.bus.async_fire(event, data)
    await hass.async_block_till_done()


async def test_an_alert_shows_on_each_tv_and_closes_when_it_clears(hass: HomeAssistant) -> None:
    lr, br = _tv(hass, "living_room"), _tv(hass, "bedroom")
    pipup, _ = await _setup(hass, tvs=[lr, br])
    await _fire(hass, "easy_alerts_alert", LEAK)
    shows = [c for c in pipup if c.service == "show"]
    assert [c.data["entity_id"] for c in shows] == [lr, br]
    d = shows[0].data
    pid = popup_id("leak", LEAK["key"])
    from custom_components.easy_alerts_tv.bridge import _mix  # noqa: PLC0415

    assert (d["popup_id"], d["title"], d["message"], d["duration"]) == (pid, "Leak · Sink: water!", "Check under the sink", 0)
    assert (d["background_color"], d["border_color"], d["corner_radius"], d["button_focus_color"]) == \
        ("#1c2333", _mix("#f44336", "#1c2333", .45), 14, _mix("#f44336", "#1c2333", .55)), "the modern look in the priority's colour"
    assert "urgency" not in d
    assert [b["id"] for b in d["buttons"]] == ["ack", "snooze"] and d["buttons"][1]["label"] == "Snooze 1 h"
    assert "position" not in d, "the TV's own default"
    await _fire(hass, "easy_alerts_alert", {**LEAK, "state": "cleared"})
    closes = [c for c in pipup if c.service == "dismiss"]
    assert [(c.data["entity_id"], c.data["popup_id"]) for c in closes] == [(lr, pid), (br, pid)]
    await _fire(hass, "easy_alerts_alert", {**LEAK, "state": "cleared"})
    assert len([c for c in pipup if c.service == "dismiss"]) == 2, "closed once"


async def test_which_alerts_go(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv], min_priority="warning", targets=["wallpanel-main"], notifications=False)
    for d in ({**LEAK, "priority": "info", "targets": ["wallpanel-main"]},      # below warning
              {**LEAK, "targets": ["home-main"]},                               # another target
              {**LEAK, "targets": ["wallpanel-main"], "notification": True}):   # a notification
        await _fire(hass, "easy_alerts_alert", d)
    assert pipup == []
    await _fire(hass, "easy_alerts_alert", {**LEAK, "targets": ["wallpanel-main", "home-main"]})
    assert len(pipup) == 1


async def test_a_tv_with_its_screen_off_is_skipped(hass: HomeAssistant) -> None:
    on, off = _tv(hass, "on_tv"), _tv(hass, "off_tv", screen="off")
    pipup, _ = await _setup(hass, tvs=[on, off])
    await _fire(hass, "easy_alerts_alert", LEAK)
    assert [c.data["entity_id"] for c in pipup] == [on]


async def test_the_buttons_acknowledge_or_snooze_the_alert(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    pipup, ea = await _setup(hass, tvs=[tv], snooze_minutes=30, position="top_right", duration=120)
    await _fire(hass, "easy_alerts_alert", LEAK)
    d = pipup[0].data
    assert (d["position"], d["duration"], d["buttons"][1]["label"]) == ("top_right", 120, "Snooze 30 min")
    pid = d["popup_id"]
    await _fire(hass, "pipup_button", {"popup_id": pid, "button": "snooze", "label": "Snooze 30 min", "device_id": "x"})
    assert [(c.service, dict(c.data)) for c in ea] == [("snooze", {"alert": "leak", "entity": "binary_sensor.sink", "minutes": 30})]
    assert [c.service for c in pipup] == ["show", "dismiss"]
    await _fire(hass, "pipup_button", {"popup_id": pid, "button": "ack"})
    assert len(ea) == 1, "already closed: nothing"
    await _fire(hass, "easy_alerts_alert", LEAK)
    await _fire(hass, "pipup_button", {"popup_id": pid, "button": "ack"})
    assert ea[-1].service == "acknowledge" and dict(ea[-1].data) == {"alert": "leak", "entity": "binary_sensor.sink"}
    await _fire(hass, "pipup_button", {"popup_id": "someone-elses", "button": "ack"})
    assert len(ea) == 2, "another popup's button: not ours"


async def test_no_pipup_logs_and_keeps_going(hass: HomeAssistant) -> None:
    e = MockConfigEntry(domain=DOMAIN, title="Easy Alerts TV", options={"tvs": ["binary_sensor.tv_popup"], "skip_off": False})
    e.add_to_hass(hass)
    assert await hass.config_entries.async_setup(e.entry_id)
    await _fire(hass, "easy_alerts_alert", LEAK)
    from custom_components.easy_alerts_tv.diagnostics import async_get_config_entry_diagnostics  # noqa: PLC0415

    diag = await async_get_config_entry_diagnostics(hass, e)
    assert diag["checks"]["pipup"] is False and "PiPup not installed" in diag["log"][0]["error"]


async def test_user_flow_once(hass: HomeAssistant) -> None:
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] == "create_entry" and r["options"]["tvs"] == []


async def test_the_look_label_colour_and_camera(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv])
    await _fire(hass, "easy_alerts_alert", {**LEAK, "color": "#00bcd4", "camera": "camera.front", "label": "sink"})
    d = pipup[-1].data
    assert d["title"] == "Sink: water!", "a label already in the message isn't repeated"
    from custom_components.easy_alerts_tv.bridge import _mix  # noqa: PLC0415

    assert (d["border_color"], d["camera_entity"], d["camera_mode"]) == (_mix("#00bcd4", "#1c2333", .45), "camera.front", "mjpeg")
    assert d["button_focus_color"] == _mix("#00bcd4", "#1c2333", .55), "a camera popup gets the look too"
    await _fire(hass, "easy_alerts_alert", {**LEAK, "key": "k2", "color": "url(x)", "camera": "light.x"})
    d = pipup[-1].data
    assert d["border_color"] == _mix("#f44336", "#1c2333", .45) and "camera_entity" not in d, "only a colour, only a camera"
    await _fire(hass, "easy_alerts_alert", {**LEAK, "key": "k3", "accent": "#8bc34a", "color": ""})
    assert pipup[-1].data["border_color"] == _mix("#8bc34a", "#1c2333", .45), "the style's design colour (Easy Alerts' accent)"


async def test_the_look_settings_off(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv], label=False, colors=False, camera=False, buttons=False, camera_mode="stream")
    await _fire(hass, "easy_alerts_alert", {**LEAK, "color": "#00bcd4", "camera": "camera.front"})
    d = pipup[-1].data
    from custom_components.easy_alerts_tv.bridge import _mix  # noqa: PLC0415

    assert d["title"] == "Sink: water!" and not {"camera_entity", "buttons"} & set(d)
    assert d["border_color"] == _mix("#f44336", "#1c2333", .45), "Style colour off: the priority's colour"


async def test_catch_up_closes_what_ended_and_shows_what_is_on(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv])
    await _fire(hass, "easy_alerts_alert", LEAK)  # shown, then Home Assistant restarts and the leak ends meanwhile
    b = hass.data[DOMAIN]
    ACTIVE[:] = [{**LEAK, "state": "active", "alert": "door", "name": "Door", "key": "door-key", "message": "Door open", "priority": "warning"}]
    try:
        res = await b.sync()
    finally:
        ACTIVE.clear()
    assert res == {"closed": 1, "shown": 1}
    assert [c.service for c in pipup] == ["show", "dismiss", "show"] and pipup[-1].data["title"] == "Leak · Door open"
    assert list(b.shown) == [popup_id("door", "door-key")]


async def test_shown_popups_and_the_log_survive_a_restart(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    tv = _tv(hass, "tv")
    await _setup(hass, tvs=[tv])
    await _fire(hass, "easy_alerts_alert", LEAK)
    b = hass.data[DOMAIN]
    await b._store.async_save({"shown": b.shown, "log": list(b.log)})  # noqa: SLF001
    from custom_components.easy_alerts_tv.bridge import Bridge  # noqa: PLC0415

    again = Bridge(hass, {"tvs": [tv]})
    await again.async_load()
    assert list(again.shown) == [popup_id("leak", LEAK["key"])] and again.log[0]["what"] == "shown"


async def test_the_test_popup_and_its_ok_button(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    pipup, ea = await _setup(hass, tvs=[tv])
    b = hass.data[DOMAIN]
    assert await b.test(tv) is None
    d = pipup[-1].data
    assert (d["popup_id"], d["duration"], d["buttons"]) == ("ea-test", 15, [{"id": "ok", "label": "OK"}])
    await _fire(hass, "pipup_button", {"popup_id": "ea-test", "button": "ok", "device_name": "Living room"})
    assert pipup[-1].service == "dismiss" and ea == [] and "it works" in b.log[0]["why"]


async def test_health_and_problems(hass: HomeAssistant) -> None:
    tv = _tv(hass, "living_room")
    reg = er.async_get(hass)
    dev = reg.async_get(tv).device_id
    ce = reg.async_get(tv).config_entry_id
    for key, state, attrs in (("connectivity", "off", {}), ("permissions", "on", {}),
                              ("app_update", "on", {"installed_version": "0.2.9", "latest_version": "1.2.0"})):
        dom = "update" if key == "app_update" else "binary_sensor"
        e = reg.async_get_or_create(dom, "pipup", f"lr_{key}", device_id=dev, config_entry=hass.config_entries.async_get_entry(ce),
                                    suggested_object_id=f"living_room_{key}", translation_key=key)
        hass.states.async_set(e.entity_id, state, attrs)
    await _setup(hass, tvs=[tv, "binary_sensor.gone_popup"])
    b = hass.data[DOMAIN]
    h = b.health(tv)
    assert (h["name"], h["online"], h["screen"], h["permission_problem"], h["app"], h["update"]) == ("living_room", False, "on", True, "0.2.9", True)
    assert len(h["problems"]) == 3, h["problems"]
    assert b.health("binary_sensor.gone_popup")["problems"] == ["This TV is gone from the PiPup integration"]
    whats = [p["what"] for p in b.problems()]
    assert "Easy Alerts & Popups isn't set up" in whats and sum("living_room:" in w for w in whats) == 3


async def test_the_pages_commands(hass: HomeAssistant, hass_ws_client) -> None:
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass)
    c = await hass_ws_client(hass)
    await c.send_json_auto_id({"type": f"{DOMAIN}/state"})
    r = (await c.receive_json())["result"]
    assert [t["entity"] for t in r["tvs"]] == [tv] and r["options"]["tvs"] == [] and r["checks"]["pipup"] is True
    await c.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"tvs": [tv], "duration": 30, "position": "top_right"}})
    r = (await c.receive_json())["result"]
    assert r["options"]["tvs"] == [tv] and r["options"]["duration"] == 30
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.options["tvs"] == [tv] and entry.options["position"] == "top_right", "kept in the entry"
    await c.send_json_auto_id({"type": f"{DOMAIN}/save", "options": {"duration": 99999}})
    assert (await c.receive_json())["error"]["code"] == "invalid"
    await _fire(hass, "easy_alerts_alert", LEAK)
    assert pipup[-1].data["position"] == "top_right" and pipup[-1].data["duration"] == 30, "a save applies at once"
    await c.send_json_auto_id({"type": f"{DOMAIN}/state"})
    r = (await c.receive_json())["result"]
    assert r["shown"][0]["name"] == "Leak" and r["log"][0]["what"] == "shown"
    await c.send_json_auto_id({"type": f"{DOMAIN}/close"})
    r = (await c.receive_json())["result"]
    assert r["closed"] == 1 and r["state"]["shown"] == [] and pipup[-1].service == "dismiss"
    await c.send_json_auto_id({"type": f"{DOMAIN}/test", "tv": tv})
    assert (await c.receive_json())["result"]["error"] is None
    await c.send_json_auto_id({"type": f"{DOMAIN}/sync"})
    assert (await c.receive_json())["result"]["shown"] == 0
    await c.send_json_auto_id({"type": f"{DOMAIN}/clear_log"})
    assert (await c.receive_json())["result"]["log"] == []


async def test_the_page_is_for_admins_only(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    c = await hass_ws_client(hass, hass_read_only_access_token)
    await c.send_json_auto_id({"type": f"{DOMAIN}/state"})
    assert (await c.receive_json())["error"]["code"] == "unauthorized"


async def _tick(hass: HomeAssistant, seconds: float = 1) -> None:
    from datetime import timedelta  # noqa: PLC0415

    from homeassistant.util import dt as dt_util  # noqa: PLC0415
    from pytest_homeassistant_custom_component.common import async_fire_time_changed  # noqa: PLC0415

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


async def test_the_test_cards_samples_verdicts_and_buttons(hass: HomeAssistant, hass_ws_client) -> None:
    tv = _tv(hass, "tv")
    pipup, ea = await _setup(hass, tvs=[tv], camera=False)
    c = await hass_ws_client(hass)

    async def ws(**m: Any) -> Any:
        await c.send_json_auto_id(m)
        r = await c.receive_json()
        return r.get("result", r.get("error"))

    assert (await ws(type=f"{DOMAIN}/sample", tv=tv, kind="styled"))["error"] is None
    d = pipup[-1].data
    from custom_components.easy_alerts_tv.bridge import _mix  # noqa: PLC0415

    assert (d["popup_id"], d["title"], d["border_color"], d["duration"]) == ("ea-test-styled", "Leak · Kitchen sink: water!", _mix("#00bcd4", "#1c2333", .45), 30)
    assert (await ws(type=f"{DOMAIN}/sample", tv=tv, kind="camera"))["error"] == "pick a camera first"
    await ws(type=f"{DOMAIN}/sample", tv=tv, kind="camera", camera="camera.front")
    assert pipup[-1].data["camera_entity"] == "camera.front", "a sample shows its camera even with Camera off"
    assert pipup[-1].data["camera_mode"] == "mjpeg"
    await ws(type=f"{DOMAIN}/sample", tv=tv, kind="camera_stream", camera="camera.front")
    d = pipup[-1].data
    assert (d["camera_entity"], d["camera_mode"], d["popup_id"]) == ("camera.front", "stream", "ea-test-camera_stream")
    assert [b["id"] for b in d["buttons"]] == ["ack", "snooze"] and d["background_color"] == "#1c2333"
    await ws(type=f"{DOMAIN}/sample", tv=tv, kind="position", position="top_left")
    d = pipup[-1].data
    assert (d["position"], d["duration"], d["title"]) == ("top_left", 4, "Position: top left") and "buttons" not in d
    await ws(type=f"{DOMAIN}/sample", tv=tv, kind="notification")
    assert (pipup[-1].data["title"], pipup[-1].data["message"]) == ("Bypasses - All Off", "All bypasses are now off.")
    await ws(type=f"{DOMAIN}/sample", tv=tv, kind="buttons")
    assert [b["id"] for b in pipup[-1].data["buttons"]] == ["ack", "snooze"]
    await _fire(hass, "pipup_button", {"popup_id": "ea-test-buttons", "button": "snooze", "device_name": "Den"})
    b = hass.data[DOMAIN]
    assert ea == [], "a test press acknowledges nothing"
    assert b.log[0]["button"] == "snooze" and "it works" in b.log[0]["why"]
    assert pipup[-1].service == "dismiss" and pipup[-1].data["popup_id"] == "ea-test-buttons"
    await ws(type=f"{DOMAIN}/verdict", step="3 Style colour", ok=True, tv=tv)
    assert (b.log[0]["what"], b.log[0]["alert"], b.log[0]["ok"]) == ("verdict", "✓ Pass: 3 Style colour", True)
    n = len(pipup)
    assert (await ws(type=f"{DOMAIN}/clear_samples"))["closed"] == 5  # styled, camera, camera_stream, position, notification
    assert {x.data["popup_id"] for x in pipup[n:]} == {"ea-test-styled", "ea-test-camera", "ea-test-camera_stream", "ea-test-position", "ea-test-notification"}
    assert (await ws(type=f"{DOMAIN}/sample", tv=tv, kind="nope"))["error"] == "no sample nope"


async def test_banner_look_a_see_through_web_popup_with_its_own_page(hass: HomeAssistant, hass_client_no_auth) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "http", {})
    hass.config.internal_url = "http://192.168.1.10:8123"
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv], look="banner", banner_width=800, banner_height=220)
    await _fire(hass, "easy_alerts_alert", {**LEAK, "style_def": {"look": "d:toxic"}, "icon": "mdi:water", "color": "#00bcd4"})
    d = pipup[-1].data
    assert d["web_url"].startswith("http://192.168.1.10:8123/api/easy_alerts_tv/banner/")
    assert (d["transparent"], d["media_width"], d["media_height"], d["background_color"], d["padding"], d["border_width"]) == (True, 800, 220, "#00000000", 0, 0)
    assert not {"title", "message", "urgency", "border_color"} & set(d) and [b["id"] for b in d["buttons"]] == ["ack", "snooze"]
    path = d["web_url"].removeprefix("http://192.168.1.10:8123")
    c = await hass_client_no_auth()
    r = await c.get(path)
    body = await r.text()
    assert r.status == 200 and "/easy_alerts/easy-alert-card.js" in body and '"look": "d:toxic"' in body and "Kitchen sink" not in body
    assert '"message": "Sink: water!"' in body and '"badge": "Leak"' in body and '"title": "Check under the sink"' in body
    assert '"color": "#00bcd4"' in body, "the style's colour"
    r = await c.post(path, json={"ok": True, "why": "design toxic"})
    b = hass.data[DOMAIN]
    assert r.status == 204 and b.log[0]["what"] == "drawn" and "design toxic" in b.log[0]["why"]
    assert (await c.get(BANNER_URL + "/nope")).status == 404
    # an alert with a camera still goes as PiPup's camera popup
    await _fire(hass, "easy_alerts_alert", {**LEAK, "key": "cam", "camera": "camera.front"})
    assert "web_url" not in pipup[-1].data and pipup[-1].data["camera_entity"] == "camera.front"


async def test_colours_go_to_pipup_as_hex(hass: HomeAssistant) -> None:
    from custom_components.easy_alerts_tv.bridge import pipup_color  # noqa: PLC0415

    assert [pipup_color(c) for c in ("#abc", "#00bcd4", "#8000bcd4", "rgba(0,0,0,.5)", "red", "")] == ["#aabbcc", "#00bcd4", "#8000bcd4", None, None, None]


async def test_the_test_banner_uses_modern_designs(hass: HomeAssistant) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    from custom_components.easy_alerts_tv.bridge import BANNER_LOOKS  # noqa: PLC0415

    assert await async_setup_component(hass, "http", {})
    hass.config.internal_url = "http://192.168.1.10:8123"
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv])
    b = hass.data[DOMAIN]
    assert BANNER_LOOKS[0].startswith("d:") and sum(not x.startswith("d:") for x in BANNER_LOOKS) == 1
    assert await b.sample(tv, "banner", look="d:water-leak") is None
    page = next(iter(b.pages.pages.values()))
    assert page["def"] == {"look": "d:water-leak"} and page["banner"]["priority"] == "critical" and "web_url" in pipup[-1].data
    await b.sample(tv, "banner", look="nope")
    assert list(b.pages.pages.values())[-1]["def"] == {"look": BANNER_LOOKS[0]}


async def test_banner_buttons_get_the_modern_look(hass: HomeAssistant) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "http", {})
    hass.config.internal_url = "http://192.168.1.10:8123"
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv], look="banner")
    await _fire(hass, "easy_alerts_alert", LEAK)  # critical, no style colour
    d = pipup[-1].data
    from custom_components.easy_alerts_tv.bridge import _mix  # noqa: PLC0415

    assert (d["button_color"], d["button_text_color"], d["button_border_color"], d["button_focus_color"], d["button_corner_radius"]) \
        == (_mix("#f44336", "#1c2333", .12), "#e8eaed", _mix("#f44336", "#1c2333", .35), _mix("#f44336", "#1c2333", .55), 14)
    assert _mix("#ffffff", "#000000", .5) == "#808080" and _mix("#f44336", "#1c2333", 1) == "#f44336"
    await _fire(hass, "easy_alerts_alert", {**LEAK, "key": "k2", "color": "#00bcd4"})
    assert pipup[-1].data["button_focus_color"] == _mix("#00bcd4", "#1c2333", .55), "the style's colour"
    from custom_components.easy_alerts_tv.bridge import BANNER_LOOK_NAMES  # noqa: PLC0415

    assert BANNER_LOOK_NAMES["d:soft"] == "Info (no animation)" and "soft" not in "".join(BANNER_LOOK_NAMES.values()).lower()


async def test_every_popup_gets_the_modern_look(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    pipup, _ = await _setup(hass, tvs=[tv])
    await _fire(hass, "easy_alerts_alert", LEAK)
    await _fire(hass, "easy_alerts_alert", {**LEAK, "key": "cam", "camera": "camera.front"})
    await hass.data[DOMAIN].test(tv)
    for c in pipup:
        assert c.data["background_color"] == "#1c2333" and c.data["button_corner_radius"] == 14 and "urgency" not in c.data


async def test_it_adds_its_tab_and_status_to_easy_alerts(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv", screen="on")
    await _setup(hass, tvs=[tv, "binary_sensor.gone_popup"])
    ad = hass.data["easy_alerts_addons"]["tv"]
    assert (ad["tab"], ad["title"]) == ("tvs", "TVs") and ad["module"].startswith("/easy_alerts_tv_static/easy-alerts-tv-tab.js?v=")
    found = ad["status"](hass)
    assert any("gone from the PiPup integration" in f["text"] for f in found) and all(f["level"] == "problem" for f in found)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "tv" not in hass.data["easy_alerts_addons"], "gone when it's removed"
