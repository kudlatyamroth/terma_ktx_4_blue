"""BLE transport for the Terma KTX 4 Blue: short connections with manual retry.

Decoding lives in protocol.py (docs/protocol/KTX4_BLE.md). Writes are blocked until the KTX 4
write protocol is verified (SPEC-003).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection
from homeassistant.exceptions import HomeAssistantError

from .const import CHAR_ELEMENT_TEMP, CHAR_MODE, CHAR_ROOM_TEMP
from .protocol import ELEMENT_MODES, ROOM_MODES, KtxMode, decode_mode, decode_temperature_pair

_LOGGER = logging.getLogger(__name__)

# One BLE operation at a time across all heaters, so several devices do not overload the
# adapter / proxy. The KTX 4 itself also accepts only one connection at a time.
BT_SERIAL_LOCK = asyncio.Lock()

MAX_CONNECT_ATTEMPTS = 5
CONNECTION_TIMEOUT = 20.0
RETRY_DELAY = 3.0

# Errors that mean "the BLE link failed, try again". Anything else is a bug and propagates.
BLE_ERRORS = (BleakError, TimeoutError, OSError)

WRITES_DISABLED = (
    "Control is disabled: the Terma KTX 4 write protocol is not verified yet. "
    "Use the BlueLine app to change settings."
)

# Characteristic keys used for raw diagnostics.
RAW_ROOM = "room"
RAW_ELEMENT = "element"
RAW_MODE = "mode"


class TermaMoaBlueDevice:
    """State and BLE access for one Terma KTX 4 Blue heater."""

    def __init__(self, ble_device: BLEDevice) -> None:
        """Initialize the device."""
        self._ble_device = ble_device
        self.address = ble_device.address

        self._current_room_temp: float | None = None
        self._target_room_temp: float | None = None
        self._current_element_temp: float | None = None
        self._target_element_temp: float | None = None
        self._mode: KtxMode | None = None
        # Last raw payload per characteristic (RAW_* keys), for diagnostics and captures.
        self.raw: dict[str, bytes] = {}

    @property
    def name(self) -> str:
        """Return device name."""
        return self._ble_device.name or f"Terma ({self.address})"

    @property
    def current_room_temp(self) -> float | None:
        """Return current room temperature."""
        return self._current_room_temp

    @property
    def target_room_temp(self) -> float | None:
        """Return target room temperature."""
        return self._target_room_temp

    @property
    def current_element_temp(self) -> float | None:
        """Return current element temperature."""
        return self._current_element_temp

    @property
    def target_element_temp(self) -> float | None:
        """Return target element temperature."""
        return self._target_element_temp

    @property
    def room_setpoint(self) -> float | None:
        """Room target, only while a room mode is active (b1 mirrors the element target otherwise)."""
        return self._target_room_temp if self._mode in ROOM_MODES else None

    @property
    def element_setpoint(self) -> float | None:
        """Element target, only while an element mode is active (b2 mirrors the room target otherwise)."""
        return self._target_element_temp if self._mode in ELEMENT_MODES else None

    @property
    def mode(self) -> KtxMode | None:
        """Return the operating mode, or None if unknown (see raw[RAW_MODE])."""
        return self._mode

    async def _execute_with_connection(
        self, operation: Callable[[BleakClient], Awaitable[None]]
    ) -> None:
        """Connect, run one operation, disconnect; retry on BLE errors."""
        async with BT_SERIAL_LOCK:
            last_error: Exception | None = None

            for attempt in range(1, MAX_CONNECT_ATTEMPTS + 1):
                client: BleakClient | None = None
                try:
                    _LOGGER.debug(
                        "Attempt %d/%d: connecting to %s",
                        attempt,
                        MAX_CONNECT_ATTEMPTS,
                        self.address,
                    )
                    client = await establish_connection(
                        BleakClient,
                        self._ble_device,
                        self.address,
                        max_attempts=1,  # retries are handled here
                        timeout=CONNECTION_TIMEOUT,
                    )

                    # The bond normally exists already (paired once from the ESP32);
                    # pair() then fails or is a no-op, which is fine.
                    try:
                        await client.pair()
                    except (*BLE_ERRORS, NotImplementedError) as pair_err:
                        _LOGGER.debug("Pairing skipped for %s: %s", self.address, pair_err)

                    if not client.is_connected:
                        raise BleakError("Failed to establish connection")

                    await operation(client)
                    return

                except BLE_ERRORS as err:
                    last_error = err
                    _LOGGER.warning(
                        "BLE error on attempt %d/%d for %s: %s (%s)",
                        attempt,
                        MAX_CONNECT_ATTEMPTS,
                        self.address,
                        err,
                        type(err).__name__,
                    )
                finally:
                    if client is not None and client.is_connected:
                        try:
                            await client.disconnect()
                        except BLE_ERRORS as disconnect_err:
                            _LOGGER.debug(
                                "Error during disconnect from %s: %s", self.address, disconnect_err
                            )

                if attempt < MAX_CONNECT_ATTEMPTS:
                    await asyncio.sleep(RETRY_DELAY)

            error_msg = f"Failed to communicate with device after {MAX_CONNECT_ATTEMPTS} attempts"
            if last_error:
                error_msg = f"{error_msg}: {last_error}"
            raise BleakError(error_msg)

    async def update(self) -> None:
        """Read room, element and mode characteristics and decode them."""

        async def read_state(client: BleakClient) -> None:
            room = bytes(await client.read_gatt_char(CHAR_ROOM_TEMP))
            element = bytes(await client.read_gatt_char(CHAR_ELEMENT_TEMP))
            mode = bytes(await client.read_gatt_char(CHAR_MODE))
            self.raw = {RAW_ROOM: room, RAW_ELEMENT: element, RAW_MODE: mode}
            _LOGGER.debug(
                "Raw room: %s | element: %s | mode: %s",
                room.hex(" "),
                element.hex(" "),
                mode.hex(" "),
            )
            self._decode(room, element, mode)

        await self._execute_with_connection(read_state)

    def _decode(self, room: bytes, element: bytes, mode: bytes) -> None:
        """Decode raw payloads; a malformed payload keeps the previous value."""
        try:
            pair = decode_temperature_pair(room)
            self._current_room_temp, self._target_room_temp = pair.current, pair.target
        except ValueError as err:
            _LOGGER.warning("Room temperature not decoded: %s", err)
        try:
            pair = decode_temperature_pair(element)
            self._current_element_temp, self._target_element_temp = pair.current, pair.target
        except ValueError as err:
            _LOGGER.warning("Element temperature not decoded: %s", err)
        try:
            self._mode = decode_mode(mode)
            if self._mode is None:
                _LOGGER.warning("Unknown mode byte: 0x%02x", mode[0])
        except ValueError as err:
            _LOGGER.warning("Mode not decoded: %s", err)

        _LOGGER.debug(
            "Decoded room %s / %s °C, element %s / %s °C, mode %s",
            self._current_room_temp,
            self._target_room_temp,
            self._current_element_temp,
            self._target_element_temp,
            self._mode.name if self._mode is not None else None,
        )

    # --- Writes: blocked until the KTX 4 write protocol is verified -------------------------

    async def set_room_temperature(self, temperature: float) -> None:
        """Set target room temperature (disabled)."""
        raise HomeAssistantError(WRITES_DISABLED)

    async def set_element_temperature(self, temperature: float) -> None:
        """Set target element temperature (disabled)."""
        raise HomeAssistantError(WRITES_DISABLED)

    async def turn_on(self, use_room_temp: bool = True) -> None:
        """Turn on the heater (disabled)."""
        raise HomeAssistantError(WRITES_DISABLED)

    async def turn_off(self) -> None:
        """Turn off the heater (disabled)."""
        raise HomeAssistantError(WRITES_DISABLED)
