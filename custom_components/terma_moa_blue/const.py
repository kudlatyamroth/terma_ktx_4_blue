"""Constants for the Terma KTX 4 Blue integration (domain still terma_moa_blue until SPEC-001)."""

DOMAIN = "terma_moa_blue"

MANUFACTURER = "Terma"
MODEL = "KTX 4 Blue"

# BLE service and characteristic UUIDs (docs/protocol/KTX4_BLE.md)
SERVICE_UUID = "d97352b0-d19e-11e2-9e96-0800200c9a66"
CHAR_ROOM_TEMP = "d97352b1-d19e-11e2-9e96-0800200c9a66"
CHAR_ELEMENT_TEMP = "d97352b2-d19e-11e2-9e96-0800200c9a66"
CHAR_MODE = "d97352b3-d19e-11e2-9e96-0800200c9a66"
CHAR_HEATING_COUNTER = "d97352b4-d19e-11e2-9e96-0800200c9a66"  # app: POWER_CONSUMPTION
CHAR_CLOCK = "d97352b5-d19e-11e2-9e96-0800200c9a66"  # app: DATE
CHAR_TIMER = "d97352b6-d19e-11e2-9e96-0800200c9a66"
CHAR_DIAGNOSTIC = "d97352b8-d19e-11e2-9e96-0800200c9a66"

# Pairing passkey (verified, docs/esphome/ktx4-pairing.yaml)
DEFAULT_PAIRING_CODE = "123456"

# Poll interval in seconds; the heater accepts one connection at a time, so keep polls sparse.
UPDATE_INTERVAL = 300

# Rated power of the heating element, for the energy sensor (options flow). The default is the
# owner's 200 W element; the app accepts 120-1000 W.
CONF_RATED_POWER = "rated_power"
DEFAULT_RATED_POWER = 200
MIN_RATED_POWER = 120
MAX_RATED_POWER = 1000

# Setpoint ranges, same as the BlueLine app (owner 2026-12-10, APP_ANALYSIS.md).
MIN_ROOM_TEMP = 15
MAX_ROOM_TEMP = 30
MIN_ELEMENT_TEMP = 30
MAX_ELEMENT_TEMP = 60
