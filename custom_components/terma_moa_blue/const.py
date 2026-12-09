"""Constants for the Terma KTX 4 Blue integration (domain still terma_moa_blue until SPEC-001)."""

DOMAIN = "terma_moa_blue"

MANUFACTURER = "Terma"
MODEL = "KTX 4 Blue"

# BLE service and characteristic UUIDs (docs/protocol/KTX4_BLE.md)
SERVICE_UUID = "d97352b0-d19e-11e2-9e96-0800200c9a66"
CHAR_ROOM_TEMP = "d97352b1-d19e-11e2-9e96-0800200c9a66"
CHAR_ELEMENT_TEMP = "d97352b2-d19e-11e2-9e96-0800200c9a66"
CHAR_MODE = "d97352b3-d19e-11e2-9e96-0800200c9a66"

# Pairing passkey (verified, docs/esphome/ktx4-pairing.yaml)
DEFAULT_PAIRING_CODE = "123456"

# Poll interval in seconds; the heater accepts one connection at a time, so keep polls sparse.
UPDATE_INTERVAL = 300

# UI ranges only (writes are disabled). Room 30 °C was accepted by the app (capture 002);
# element range is the MOA / gist value, unverified on KTX 4.
MIN_ROOM_TEMP = 15
MAX_ROOM_TEMP = 30
MIN_ELEMENT_TEMP = 30
MAX_ELEMENT_TEMP = 60
