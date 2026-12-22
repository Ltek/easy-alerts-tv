<h1 align="center">Easy Alerts TV (Ltek)</h1>

<p align="center">
  <img src="custom_components/easy_alerts_tv/brand/icon.png" alt="Easy Alerts TV" width="128">
</p>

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

- **Easy Alerts & Popups** 2026.12.22.69 or later.
- **PiPup** (mhoogenbosch/ha-pipup) 2.2.0 or later, with the PiPup app on each TV and its TVs set up there. Buttons
  need the app 0.3.0 or later.

## Install

1. HACS → ⋮ → Custom repositories → `https://github.com/Ltek/easy-alerts-tv`, type Integration. Install
   **Easy Alerts TV (Ltek)** and restart Home Assistant.
2. Settings → Devices & services → Add integration → **Easy Alerts TV**.
3. Open **Easy Alerts TV** in the sidebar, turn on your TVs on the **TVs** tab, and press ▶ to see a test popup.

## The page

| Tab | What's on it |
|---|---|
| Status | Problems, what it needs (Easy Alerts, PiPup) and what's on the TVs now. **Catch up now** shows what's on and closes what ended; **Close every popup** clears the TVs |
| TVs | Every PiPup TV: online, screen, permissions, app version. A switch sends alerts to it; ▶ shows a test popup for 15 s |
| Alerts | Which alerts (targets, lowest priority, notifications), how they look (label, style colour, camera, position, how long, with a sketch), the buttons and Snooze, and the sidebar item. Saved at once |
| Activity | The last 200 things done: shown, closed, skipped and why, button presses, errors |

## The test card

The integration adds a card to every dashboard: **Easy Alerts TV: test** (`type: custom:easy-alerts-tv-test-card`,
for administrators). Pick the TV, tap a step, look at the TV, then **Pass** or **Fail**:

1. Test popup · 2. Easy Alerts banner (pick the look on the card) · 3. Info alert · 4. Style colour · 5. Critical alert ·
6. Notification · 7. Camera: live picture (MJPEG) · 8. Camera: video stream (HLS) (pick the camera on the card; press Up
on each to see whether the highlight stays on the buttons) · 9. Buttons (press them with the remote; the press shows on
the card) · 10. Positions (all 9) · 11. Close the test popups · 12. Catch up.

The test popups use the settings on the Alerts tab and never acknowledge or snooze a real alert. Each verdict goes
into the page's **Activity** (Tests), and the latest show at the bottom of the card.

## What a TV shows

- The alert's message as the title, with its label before it ("Leak · Sink: water!"), and the line under it; for a
  notification its title, then its message.
- A border in the style's colour, or the priority's (info, warning, critical).
- For an alert that opens a popup with a camera (such as the doorbell), that camera live.
- **Acknowledge** and **Snooze**, with the remote: done on every screen and TV.

It closes when the alert clears, or is acknowledged or snoozed anywhere. 30 seconds after Home Assistant starts, it
catches up: popups whose alert ended meanwhile close, and alerts on now show.

**Look** (Alerts tab): PiPup's own popup (above), or **Easy Alerts' banner**: the real banner, drawn by a small page
with Easy Alerts' card code (the style's colours, design and animation), in a see-through PiPup web popup. Each
banner's page has its own link, valid for 2 hours; the TV needs no login. Popups made of other cards still go as
text, and an alert with a camera as PiPup's camera popup.

## When something doesn't show

Look at the page's **Status** and **Activity** tabs: each skip says why (priority, target, screen off) and each error
is PiPup's own. Without its overlay permission a TV accepts popups and shows nothing: Status lists that. More detail:
Settings → Devices & services → Easy Alerts TV → ⋮ → **Download diagnostics**.

## Events and actions it uses

Only public ones: Easy Alerts' event `easy_alerts_alert` and actions `easy_alerts.acknowledge` / `.snooze`; PiPup's
actions `pipup.show` / `pipup.dismiss` and its event `pipup_button`.

See [CHANGELOG.md](CHANGELOG.md) for what changed.

## License

MIT
