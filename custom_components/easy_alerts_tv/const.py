"""Easy Alerts TV: Easy Alerts & Popups' alerts as PiPup popups on Android TVs."""

from typing import Final

DOMAIN: Final = "easy_alerts_tv"
VERSION: Final = "2026.12.22.11"

EASY_ALERTS: Final = "easy_alerts"
EVENT_ALERT: Final = "easy_alerts_alert"   # from Easy Alerts & Popups (2026.12.22.67 or later)
EASY_ALERTS_MIN: Final = "2026.12.22.71"   # list_active, the popup's camera and the style's colour in the event
PIPUP: Final = "pipup"
EVENT_BUTTON: Final = "pipup_button"       # from ha-pipup: a button on a popup was pressed
APP_BUTTONS: Final = "0.3.0"               # the PiPup app version that has buttons

# Behind the integration's Configure: opens the TVs tab on the Easy Alerts & Popups page
PANEL_URL_PATH: Final = "easy-alerts-tv"
PANEL_FILE: Final = "easy-alerts-tv-panel.js"
TEST_CARD_FILE: Final = "easy-alerts-tv-test-card.js"   # custom:easy-alerts-tv-test-card, on every dashboard
TAB_FILE: Final = "easy-alerts-tv-tab.js"   # its tab (TVs) on the Easy Alerts & Popups page
EASY_ALERTS_ADDONS: Final = "easy_alerts_addons"   # where Easy Alerts & Popups (2026.12.22.71+) finds its add-ons
EASY_ALERTS_PAGE: Final = "/easy-alerts?tab=tvs"
URL_BASE: Final = "/easy_alerts_tv_static"

# Settings
CONF_TVS: Final = "tvs"                    # the TVs' Popup sensors (binary_sensor.<tv>_popup, from ha-pipup)
CONF_TARGETS: Final = "targets"            # only the alerts of these Easy Alerts targets (empty: every alert)
CONF_MIN_PRIORITY: Final = "min_priority"  # low, info, warning, critical
CONF_NOTIFICATIONS: Final = "notifications"
CONF_LABEL: Final = "label"                # the alert's label before its message
CONF_COLORS: Final = "colors"              # the style's colour as the border
CONF_CAMERA: Final = "camera"              # an alert whose popup has a camera: that camera, live
CONF_CAMERA_MODE: Final = "camera_mode"    # mjpeg, stream, snapshot (PiPup's camera_mode)
CONF_POSITION: Final = "position"          # "" = the TV's own default
CONF_DURATION: Final = "duration"          # seconds; 0 = until the alert clears
CONF_SKIP_OFF: Final = "skip_off"          # not to a TV whose screen is off
CONF_BUTTONS: Final = "buttons"            # Acknowledge and Snooze on the popup
CONF_SNOOZE_MIN: Final = "snooze_minutes"
CONF_SIDEBAR: Final = "sidebar"
CONF_LOOK: Final = "look"                  # banner: Easy Alerts' own banner, in a see-through web popup; pipup: PiPup's popup
CONF_BANNER_W: Final = "banner_width"      # the web popup's size on the TV (px, as PiPup sizes media)
CONF_BANNER_H: Final = "banner_height"
LOOKS: Final = ["pipup", "banner"]
BANNER_TTL: Final = 7200                   # s a banner page's link works (the TV reloads it when it wakes)
BANNER_URL: Final = "/api/easy_alerts_tv/banner"
EASY_ALERTS_CARD: Final = "/easy_alerts/easy-alert-card.js"  # Easy Alerts' card: draws the banner (public, as a resource)

DEFAULTS: Final = {CONF_TVS: [], CONF_TARGETS: [], CONF_MIN_PRIORITY: "low", CONF_NOTIFICATIONS: True, CONF_LABEL: True,
                   CONF_COLORS: True, CONF_CAMERA: True, CONF_CAMERA_MODE: "mjpeg", CONF_POSITION: "", CONF_DURATION: 0,
                   CONF_SKIP_OFF: True, CONF_BUTTONS: True, CONF_SNOOZE_MIN: 60, CONF_SIDEBAR: False,
                   CONF_LOOK: "pipup", CONF_BANNER_W: 720, CONF_BANNER_H: 200}
PRIORITIES: Final = ["low", "info", "warning", "critical"]
POSITIONS: Final = ["top_left", "top_center", "top_right", "center_left", "center", "center_right",
                    "bottom_left", "bottom_center", "bottom_right"]
CAMERA_MODES: Final = ["mjpeg", "stream", "snapshot"]
LOG_KEPT: Final = 200
SHOWN_KEPT: Final = 200
CATCH_UP_DELAY: Final = 30                 # s after Home Assistant starts: what's on now, onto the TVs
