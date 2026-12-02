"""Constants for Epson Printer Maintenance."""
from __future__ import annotations

DOMAIN = "epson_maintenance"

CONF_HOST = "host"
CONF_PORT = "port"
DEFAULT_PORT = 9100

EVENT_JOB = f"{DOMAIN}_job"

ACTION_NOZZLE_CHECK = "nozzle_check"
ACTION_HEAD_CLEANING = "head_cleaning"

SCHEDULE_OFF = "Off"
SCHEDULE_DAILY = "Daily"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SCHEDULE_OPTIONS = [SCHEDULE_OFF, SCHEDULE_DAILY, *WEEKDAYS]
DEFAULT_SCHEDULE_DAY = "Sunday"
DEFAULT_SCHEDULE_TIME = "10:00:00"

ONLINE_SCAN_SECONDS = 300
