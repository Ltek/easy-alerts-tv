"""Easy Alerts TV: alerts (easy_alerts_alert) → PiPup popups (pipup.show / .dismiss), and the buttons back."""

from __future__ import annotations

from typing import Any

from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.easy_alerts_tv.bridge import popup_id
from custom_components.easy_alerts_tv.const import DOMAIN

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


async def _setup(hass: HomeAssistant, **opts: Any) -> tuple[list[ServiceCall], list[ServiceCall]]:
    pipup: list[ServiceCall] = []
    ea: list[ServiceCall] = []
    for s in ("show", "dismiss"):
        hass.services.async_register("pipup", s, pipup.append)
    for s in ("acknowledge", "snooze"):
        hass.services.async_register("easy_alerts", s, ea.append)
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
    assert (d["popup_id"], d["title"], d["message"], d["urgency"], d["duration"]) == (pid, "Sink: water!", "Check under the sink", "critical", 0)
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
    assert diag["pipup_show"] is False and "PiPup not installed" in diag["log"][0]["error"]


async def test_options_flow_only_takes_pipup_popup_sensors(hass: HomeAssistant) -> None:
    tv = _tv(hass, "tv")
    await _setup(hass)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["description_placeholders"] == {"count": "1"}
    base = {"min_priority": "low", "notifications": True, "position": "default", "duration": 0, "skip_off": True,
            "buttons": True, "snooze_minutes": 60, "targets": []}
    import pytest  # noqa: PLC0415
    from homeassistant.data_entry_flow import InvalidData  # noqa: PLC0415

    with pytest.raises(InvalidData):  # the picker offers only the Popup sensors
        await hass.config_entries.options.async_configure(r["flow_id"], {**base, "tvs": ["binary_sensor.tv_screen"]})
    r = await hass.config_entries.options.async_configure(r["flow_id"], {**base, "tvs": [tv]})
    assert r["type"] == "create_entry" and r["data"]["tvs"] == [tv] and r["data"]["position"] == ""


async def test_user_flow_once(hass: HomeAssistant) -> None:
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] == "create_entry" and r["options"]["tvs"] == []
