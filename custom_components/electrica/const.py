"""Constants for the Electrica România integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "electrica"

MANUFACTURER: Final = "Electrica România"
MODEL: Final = "Electrica - cont online"
ATTRIBUTION: Final = "Date furnizate de myelectrica.ro"

# ── Config / option keys ────────────────────────────────────────────────────
# CONF_USERNAME and CONF_PASSWORD come from homeassistant.const; only keys
# specific to this integration are defined here.
CONF_CLIENT_CODE: Final = "client_code"
CONF_NLC_LIST: Final = "nlc_list"
CONF_UPDATE_INTERVAL: Final = "update_interval"
CONF_HISTORY_LIMIT: Final = "history_limit"

# ── Defaults / bounds ───────────────────────────────────────────────────────
# Electrica bills monthly and meter readings change at most daily, so polling
# hard buys nothing; default to a few times a day.
DEFAULT_UPDATE_INTERVAL_HOURS: Final = 6
MIN_UPDATE_INTERVAL_HOURS: Final = 1
MAX_UPDATE_INTERVAL_HOURS: Final = 24

DEFAULT_HISTORY_LIMIT: Final = 12
MIN_HISTORY_LIMIT: Final = 1
MAX_HISTORY_LIMIT: Final = 24

CURRENCY_RON: Final = "RON"

# ── Local storage ───────────────────────────────────────────────────────────
STORAGE_VERSION: Final = 1
# The password-encryption key lives in its own store, deliberately separate from
# the config entry holding the ciphertext, so leaking one file is not enough.
STORAGE_KEY_SECRET: Final = f"{DOMAIN}_key"
# Locally recorded meter readings plus which PAC windows have been submitted.
STORAGE_KEY_READINGS: Final = f"{DOMAIN}_readings"
