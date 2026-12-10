"""BLE transport for the Terma KTX 4 Blue: short connections with manual retry.

Decoding lives in protocol.py (docs/protocol/KTX4_BLE.md). Writes are blocked until the KTX 4
write protocol is verified (SPEC-003).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection
from homeassistant.exceptions import HomeAssistantError

from .const import (
    CHAR_CLOCK,
    CHAR_DIAGNOSTIC,
    CHAR_EARLY_START,
    CHAR_ELEMENT_TEMP,
    CHAR_HEATING_COUNTER,
    CHAR_MODE,
    CHAR_RECEIVE_DATA,
    CHAR_ROOM_TEMP,
    CHAR_SEND_DATA,
    CHAR_TIMER,
    DEFAULT_RATED_POWER,
)
from .protocol import (
    ELEMENT_MODES,
    ROOM_MODES,
    TIMER_MODES,
    DeviceClock,
    KtxDeviceClass,
    KtxMode,
    decode_clock,
    decode_device_class,
    decode_heating_seconds,
    decode_mode,
    decode_mode_flag,
    decode_temperature_pair,
    decode_timer,
)
from .schedule import (
    PACKET_COUNT,
    ScheduleError,
    WeekSchedule,
    decode_week,
    frame_problem,
    frame_slots,
    read_request,
)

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
RAW_COUNTER = "counter"
RAW_CLOCK = "clock"
RAW_TIMER = "timer"
RAW_DIAGNOSTIC = "diagnostic"

# Read after the basic state in the same connection. A failed read here only drops that value.
EXTRA_CHARS = {
    RAW_COUNTER: CHAR_HEATING_COUNTER,
    RAW_CLOCK: CHAR_CLOCK,
    RAW_TIMER: CHAR_TIMER,
    RAW_DIAGNOSTIC: CHAR_DIAGNOSTIC,
}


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
        self._mode_flag: bool | None = None
        self._timer_minutes: int | None = None
        self._clock: DeviceClock | None = None
        self._device_class: KtxDeviceClass | None = None
        self._heating_seconds: int | None = None
        # Rated power of the element in W (from the config entry options), for energy.
        self.rated_power_w: int = DEFAULT_RATED_POWER
        # Weekly schedule: raw 340-byte payload + early start, decoded week (None if invalid).
        self.schedule_payload: bytes | None = None
        self.schedule_early_start: int | None = None
        self.schedule: WeekSchedule | None = None
        self.schedule_last_read: datetime | None = None  # set by the coordinator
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

    @property
    def mode_flag(self) -> bool | None:
        """Bit 7 of the mode byte; meaning unknown (hypothesis: heating right now)."""
        return self._mode_flag

    @property
    def timer_remaining(self) -> int | None:
        """Minutes until the timer ends, only while a timer mode is active."""
        return self._timer_minutes if self._mode in TIMER_MODES else None

    @property
    def clock(self) -> DeviceClock | None:
        """Heater clock (b5)."""
        return self._clock

    @property
    def device_class(self) -> KtxDeviceClass | None:
        """Device class from the diagnostic characteristic (b8)."""
        return self._device_class

    @property
    def heating_seconds(self) -> int | None:
        """Seconds of heating since the last counter reset (b4, 300 s steps)."""
        return self._heating_seconds

    @property
    def heating_energy_kwh(self) -> float | None:
        """Energy used since the last counter reset: heating time × rated power."""
        if self._heating_seconds is None:
            return None
        return round(self._heating_seconds / 3600 * self.rated_power_w / 1000, 3)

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

    async def update(self, read_schedule: bool = False) -> bool:
        """Read the basic state (b1-b3), the extra characteristics and, if asked, the schedule.

        Returns True when a requested schedule read succeeded (False if it failed or was not asked).
        """
        schedule_ok = False

        async def read_state(client: BleakClient) -> None:
            room = bytes(await client.read_gatt_char(CHAR_ROOM_TEMP))
            element = bytes(await client.read_gatt_char(CHAR_ELEMENT_TEMP))
            mode = bytes(await client.read_gatt_char(CHAR_MODE))
            raw = {RAW_ROOM: room, RAW_ELEMENT: element, RAW_MODE: mode}
            for key, char in EXTRA_CHARS.items():
                try:
                    raw[key] = bytes(await client.read_gatt_char(char))
                except BLE_ERRORS as err:
                    _LOGGER.warning("Read of %s (%s) failed: %s", key, char, err)
            self.raw = raw
            _LOGGER.debug("Raw %s", " | ".join(f"{k}: {v.hex(' ')}" for k, v in raw.items()))
            self._decode(room, element, mode)
            self._decode_extra(raw)
            if read_schedule:
                nonlocal schedule_ok
                schedule_ok = await self._read_schedule(client)

        await self._execute_with_connection(read_state)
        return schedule_ok

    async def _read_schedule(self, client: BleakClient) -> bool:
        """Read the 34 schedule packets and b7; a failure keeps the previous schedule."""
        frames: list[bytes] = []
        try:
            for number in range(1, PACKET_COUNT + 1):
                await client.write_gatt_char(CHAR_RECEIVE_DATA, read_request(number))
                frames.append(bytes(await client.read_gatt_char(CHAR_SEND_DATA)))
            early_start = bytes(await client.read_gatt_char(CHAR_EARLY_START))
            _LOGGER.debug(
                "Raw schedule frames: %s | early start: %s",
                " / ".join(f.hex(" ") for f in frames),
                early_start.hex(" "),
            )
            problems = [p for n, f in enumerate(frames, 1) if (p := frame_problem(f, n))]
            if problems:
                _LOGGER.warning(
                    "Schedule frames differ from the expected layout (%d of %d), first: %s",
                    len(problems),
                    len(frames),
                    problems[0],
                )
            payload = b"".join(frame_slots(f) for f in frames)
            if not early_start:
                raise ScheduleError("early start payload is empty")
        except (*BLE_ERRORS, ScheduleError) as err:
            _LOGGER.warning("Schedule read failed after %d frames: %s", len(frames), err)
            return False
        self.set_schedule(payload, early_start[0])
        return True

    def set_schedule(self, payload: bytes, early_start: int) -> None:
        """Store the raw schedule and decode it; an invalid week leaves `schedule` None."""
        self.schedule_payload = payload
        self.schedule_early_start = early_start
        try:
            self.schedule = decode_week(payload, early_start)
        except ScheduleError as err:
            self.schedule = None
            _LOGGER.warning("Schedule not decoded: %s (raw %s)", err, payload.hex(" "))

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
            self._mode_flag = decode_mode_flag(mode)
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

    def _decode_extra(self, raw: dict[str, bytes]) -> None:
        """Decode the extra reads; a missing or malformed payload clears that value."""
        self._timer_minutes = self._try_decode(raw, RAW_TIMER, decode_timer)
        self._clock = self._try_decode(raw, RAW_CLOCK, decode_clock)
        self._device_class = self._try_decode(raw, RAW_DIAGNOSTIC, decode_device_class)
        self._heating_seconds = self._try_decode(raw, RAW_COUNTER, decode_heating_seconds)
        _LOGGER.debug(
            "Decoded timer %s min, clock %s, device class %s, heating %s s",
            self._timer_minutes,
            self._clock,
            self._device_class,
            self._heating_seconds,
        )

    @staticmethod
    def _try_decode[T](raw: dict[str, bytes], key: str, decode: Callable[[bytes], T]) -> T | None:
        data = raw.get(key)
        if data is None:
            return None
        try:
            return decode(data)
        except ValueError as err:
            _LOGGER.warning("%s not decoded: %s", key, err)
            return None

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
