# Changelog

## v2026.12.22.11

- **Its settings moved to the Easy Alerts & Popups page, TVs tab** (after Targets), drawn with that page's own parts,
  so it looks exactly like the other tabs: the TVs as a list with their state chips, a switch and ▶ test; then
  sections that fold (On the TVs now, Which alerts, How they look, On the TV, Activity, Needs). Its problems also
  show on that page's Status tab.
- Its own page and sidebar item are gone; Configure under Devices & services opens the TVs tab.
- Needs Easy Alerts & Popups 2026.12.22.71 or later.

## v2026.12.22.10

- **Test card: two camera steps,** to compare: 7. the live picture (MJPEG, as now, shown in a web view) and 8. the
  video stream (HLS). Each asks you to press Up, to see whether the highlight stays on the buttons.
- **The test card is always the newest:** its address carries the build and the file's time, so a browser can't keep
  an old copy, and a card older than the integration reloads the page once (and says so if it's still old). The
  card shows its version.

## v2026.12.22.9

- **Every popup in the modern look:** the PiPup popups too (Look: PiPup's popup, the live camera popups and the test
  popups), not only the banner's buttons: the modern banners' dark card, rounded corners, a soft border, and the
  soft buttons. PiPup's own urgency frame is no longer used.
- **The colour comes from the style:** its own colour, else its design's (as the banner shows it), else the
  priority's. Needs Easy Alerts & Popups 2026.12.22.70 for the design's colour; older ones give the priority's.

## v2026.12.22.8

- **Softer TV buttons** (Look: Easy Alerts' banner): the alert's colour is blended into the banner's dark card
  instead of used at full strength: a faint tint for the button, a dimmer border, and a mid tone (not the bright
  colour) for the selected one.

## v2026.12.22.7

- **Its own icon:** in the integration's brand folder (shown under Devices & services, icon.png and icon@2x.png), at
  the top of the README, and full size in `logos/easy-alerts-tv.png`.

## v2026.12.22.6

- **The TV's buttons in the modern look** (Look: Easy Alerts' banner): Acknowledge and Snooze under the banner get
  the modern banners' dark card, rounded corners and the alert's colour (its style's, else its priority's) for their
  border and the focused one. Needs the PiPup app 0.28.0 or later; an older app keeps its own buttons.
- **Test card, step 2:** the looks are shown by their names, as on the Styles tab, under "a modern design (or the
  classic one, to compare)". The design called soft in the code shows as Info (no animation).

## v2026.12.22.5

- **Test card, step 2 uses the modern designs** (as the Styles tab's Modern ones): info, doorbell, water leak, fire,
  alarm triggered, toxic, nuclear, washing machine (drum) and soft, with one classic look to compare. Before, three
  of its five looks were the classic themes.
- Activity says what the TV really drew: "modern design …", or "classic look: the design … didn't load on this TV".

## v2026.12.22.4

- **Easy Alerts' own banner on the TV** (Alerts tab → Look → Easy Alerts' banner). A small page draws the banner with
  Easy Alerts' card code, as on a screen: the style's colours, design and animation, its icon and label. PiPup shows
  it as a see-through web popup, with no frame of its own; the buttons stay under it. Banner size is a setting.
  Each page has its own unguessable link (2 hours), so the TV needs no login. The page reports back when it has
  drawn the banner: Activity says "Drawn on the TV", or why not. An alert with a camera still goes as PiPup's camera
  popup. The default stays PiPup's popup until it's tried on a TV.
- **Test card, step 2: Easy Alerts banner**, in a look picked on the card (info, water, fire, toxic, radiate),
  whatever the Look setting.
- Colours go to PiPup as it takes them (#RRGGBB): a style's colour in another form is left out instead of failing.
- Needs Easy Alerts & Popups 2026.12.22.69 or later (its event carries the style's whole look).

## v2026.12.22.3

- **A test card**, added to every dashboard by the integration: `custom:easy-alerts-tv-test-card` (Easy Alerts TV:
  test). One row per step (a test popup, info, style colour, critical, a notification, the doorbell camera, the
  remote's buttons, the 9 positions, closing, catching up), with Pass and Fail. Verdicts go into Activity (new
  filter: Tests) and show at the bottom of the card.

## v2026.12.22.2

- **Its own page**, Easy Alerts TV in the sidebar (admins only; also opened from the integration's entry):
  - **Status:** problems (a TV offline, a missing PiPup permission, an app too old for buttons, Easy Alerts too old),
    what each needs, and what's on the TVs now, with ✕ to close one; Catch up now and Close every popup.
  - **TVs:** every PiPup TV with its state (online, screen, permissions, app version and updates), a switch to send
    alerts to it, and ▶ for a test popup.
  - **Alerts:** which alerts (targets, lowest priority, notifications), how they look (label, style colour, camera,
    position, how long) with a sketch of a TV popup, the buttons and Snooze, and the sidebar item. Saved at once.
  - **Activity:** the last 200 things done, filtered by shown, skipped and errors. Kept across restarts.
- **The look:** the alert's label before its message, the style's colour as the border, and for an alert that opens
  a popup with a camera (the doorbell), that camera live on the TV.
- **Catch up:** 30 s after Home Assistant starts, popups whose alert ended meanwhile close and alerts on now show.
- What's on the TVs is kept across restarts, so they still close when their alert ends.
- The settings moved from Configure to the page. Needs Easy Alerts & Popups 2026.12.22.68 or later.

## v2026.12.22.1

- First build. An Easy Alerts & Popups alert starts → a PiPup popup on each chosen TV, with its banner's words
  (message, then the line under it) and its priority as the border. It clears, is acknowledged or snoozed (on any
  screen) → the popup closes.
- **Acknowledge** and **Snooze** buttons on the popup, pressed with the remote: the alert is acknowledged or snoozed
  on every screen and TV.
- Settings (Configure): the TVs, only some targets' alerts, the lowest priority, notifications on or off, position,
  how long, skip TVs whose screen is off, the buttons and how long Snooze lasts.
- Diagnostics: the settings, what's on the TVs now and the last 100 things done (shown, closed, skipped, errors).
