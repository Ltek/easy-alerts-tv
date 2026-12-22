"""End to end with the real Easy Alerts & Popups (its working copy next to this one): an alert starts → the TV gets
it; the TV's Acknowledge → acknowledged on every screen → the popup closes."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import pytest

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component

EA = Path(__file__).parents[2] / "easy-alert-popups"
pytestmark = pytest.mark.skipif(not (EA / "custom_components" / "easy_alerts").is_dir(), reason="Easy Alerts' working copy isn't here")
if str(EA) not in sys.path:
    sys.path.append(str(EA))

from .test_bridge import _fire, _tv  # noqa: E402


async def test_end_to_end(hass: HomeAssistant) -> None:
    import custom_components  # noqa: PLC0415

    custom_components.__path__.append(str(EA / "custom_components"))  # both repos' integrations
    from pytest_homeassistant_custom_component.common import MockConfigEntry  # noqa: PLC0415

    assert await async_setup_component(hass, "easy_alerts", {})
    ea = MockConfigEntry(domain="easy_alerts", title="Easy Alerts & Popups", data={})
    ea.add_to_hass(hass)
    assert await hass.config_entries.async_setup(ea.entry_id)
    await hass.async_block_till_done()
    hub = hass.data["easy_alerts"]
    sent: list[dict[str, Any]] = []
    from custom_components.easy_alerts.hub import Screen  # noqa: PLC0415

    hub.add(Screen("u", "Kitchen", "d", "tab", sent.append))
    pipup: list[ServiceCall] = []
    for s in ("show", "dismiss"):
        hass.services.async_register("pipup", s, pipup.append)
    tv = _tv(hass, "living_room")
    from custom_components.easy_alerts_tv.const import DOMAIN  # noqa: PLC0415

    tve = MockConfigEntry(domain=DOMAIN, title="Easy Alerts TV", options={"tvs": [tv]})
    tve.add_to_hass(hass)
    assert await hass.config_entries.async_setup(tve.entry_id)
    await hass.async_block_till_done()

    hass.states.async_set("binary_sensor.sink", "off", {"friendly_name": "Sink"})
    hub.set_alerts([{"id": "leak", "name": "Leak", "entity": "binary_sensor.sink", "state": "on", "message": "{name}: water!",
                     "badge_text": "Leak", "priority": "critical"}])
    hub.set_target("all", {"everyone": True, "alerts": ["leak"]})
    from .test_bridge import _tick  # noqa: PLC0415

    await _tick(hass)
    await _tick(hass)
    hass.states.async_set("binary_sensor.sink", "on", {"friendly_name": "Sink"})
    await _tick(hass)
    shows = [c for c in pipup if c.service == "show"]
    assert len(shows) == 1 and shows[0].data["title"] == "Leak · Sink: water!" and shows[0].data["border_color"] == "#7d3134"
    pid = shows[0].data["popup_id"]
    await _fire(hass, "pipup_button", {"popup_id": pid, "button": "ack", "device_name": "Living room"})
    await hass.async_block_till_done()
    assert [c.service for c in pipup] == ["show", "dismiss"]
    syncs = [m["data"] for m in sent if m["type"] == "sync"]
    assert syncs and syncs[-1]["action"] == "dismiss", "acknowledged on the screens too"
    res = await hass.services.async_call("easy_alerts", "list_active", {}, blocking=True, return_response=True)
    assert res == {"active": []}, "an acknowledged alert isn't active"
