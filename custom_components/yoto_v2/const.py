"""Constants for the Yoto v2 integration."""

from datetime import timedelta

DOMAIN = "yoto_v2"

# MQTT does not publish offline; REST refresh surfaces disconnect.
SCAN_INTERVAL = timedelta(minutes=5)

CONF_TOKEN = "token"

CLIENT_ID = "KFLTf5PCpTh0yOuDuyQ5C3LEU9PSbult"
