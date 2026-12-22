"""Easy Alerts TV: Easy Alerts & Popups' alerts as PiPup popups on Android TVs."""

from typing import Final

DOMAIN: Final = "easy_alerts_tv"
VERSION: Final = "2026.12.22.1"

EASY_ALERTS: Final = "easy_alerts"
EVENT_ALERT: Final = "easy_alerts_alert"   # from Easy Alerts & Popups (2026.12.22.67 or later)
PIPUP: Final = "pipup"
EVENT_BUTTON: Final = "pipup_button"       # from ha-pipup: a button on a popup was pressed

# Options
CONF_TVS: Final = "tvs"                    # the TVs' Popup sensors (binary_sensor.<tv>_popup, from ha-pipup)
CONF_TARGETS: Final = "targets"            # only the alerts of these Easy Alerts targets (empty: every alert)
CONF_MIN_PRIORITY: Final = "min_priority"  # low, info, warning, critical
CONF_NOTIFICATIONS: Final = "notifications"
CONF_POSITION: Final = "position"          # "" = the TV's own default
CONF_DURATION: Final = "duration"          # seconds; 0 = until the alert clears
CONF_SKIP_OFF: Final = "skip_off"          # not to a TV whose screen is off
CONF_BUTTONS: Final = "buttons"            # Acknowledge and Snooze on the popup
CONF_SNOOZE_MIN: Final = "snooze_minutes"

DEFAULTS: Final = {CONF_TVS: [], CONF_TARGETS: [], CONF_MIN_PRIORITY: "low", CONF_NOTIFICATIONS: True, CONF_POSITION: "",
                   CONF_DURATION: 0, CONF_SKIP_OFF: True, CONF_BUTTONS: True, CONF_SNOOZE_MIN: 60}
PRIORITIES: Final = ["low", "info", "warning", "critical"]
POSITIONS: Final = ["top_left", "top_center", "top_right", "center_left", "center", "center_right",
                    "bottom_left", "bottom_center", "bottom_right"]
LOG_KEPT: Final = 100
