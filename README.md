# Easy Alerts TV (Ltek)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ltek&repository=easy-alerts-tv&category=integration)

Shows the alerts of [Easy Alerts & Popups (Ltek)](https://github.com/Ltek/easy-alert-popups) as popups on Android TV
and Fire TV, over whatever is playing, through the [PiPup integration](https://github.com/mhoogenbosch/ha-pipup)
(mhoogenbosch/ha-pipup) and its app on each TV.

- An alert starts: a popup on each TV you chose, with the alert's words as its banner shows them (the message, then
  the line under it; for a notification its title, then its message) and its priority as the border colour.
- The alert clears, or is acknowledged or snoozed on any screen: the popup closes.
- **Acknowledge** and **Snooze** on the popup, with the remote: the alert is acknowledged or snoozed everywhere, as
  its banner's ✕ and Snooze do.

It's a separate integration: Easy Alerts & Popups works the same without it, and removing it changes nothing there.

## Needs

- **Easy Alerts & Popups** 2026.12.22.67 or later (it fires `easy_alerts_alert` and has `easy_alerts.acknowledge`
  / `easy_alerts.snooze`).
- **PiPup** (mhoogenbosch/ha-pipup) 2.2.0 or later, with the PiPup app on each TV and its TVs set up there. Buttons
  need the app 0.3.0 or later.

## Install

1. HACS → ⋮ → Custom repositories → `https://github.com/Ltek/easy-alerts-tv`, type Integration. Install
   **Easy Alerts TV (Ltek)** and restart Home Assistant.
2. Settings → Devices & services → Add integration → **Easy Alerts TV**.
3. **Configure** it:

| Setting | What it does |
|---|---|
| TVs | Each TV's **Popup** sensor from the PiPup integration (`binary_sensor.<tv>_popup`) |
| Only the alerts of these targets | Easy Alerts targets (its Targets tab). Empty: every alert |
| Lowest priority shown | Alerts below it don't go to the TVs (Low: everything) |
| Notifications too | Alerts that watch notifications |
| Position | Where on the screen; the TV's own default is the one set in PiPup |
| How long | Seconds; 0 keeps it until the alert clears, is acknowledged or snoozed |
| Skip TVs whose screen is off | Uses the TV's Screen sensor from PiPup |
| Acknowledge and Snooze buttons | On the popup |
| Snooze for | How long Snooze lasts |

## What it doesn't do (yet)

- The style's design and animation, its colours and its label: a TV gets a plain PiPup popup with the priority's
  border.
- Popups made of Home Assistant cards (such as a doorbell view): the alert goes as text.

## When something doesn't show

Settings → Devices & services → Easy Alerts TV → ⋮ → **Download diagnostics**. Its `log` lists the last 100 things
done: what was shown on which TV, what was skipped and why (priority, target, screen off), and every error from
PiPup. Also check the TV's **Permission problem** sensor in the PiPup integration: without its overlay permission a
TV accepts popups and shows nothing.

## Events and actions it uses

Only public ones: Easy Alerts' event `easy_alerts_alert` and actions `easy_alerts.acknowledge` / `.snooze`; PiPup's
actions `pipup.show` / `pipup.dismiss` and its event `pipup_button`.

See [CHANGELOG.md](CHANGELOG.md) for what changed.

## License

MIT
