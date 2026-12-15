"""Sensirion SHTC3 on Adafruit boards (4636): temperature and humidity
(STEMMA QT, I2C 0x70, fixed).

Driver: adafruit-circuitpython-shtc3. Its constructor wakes the chip, resets
it and checks the chip id. The chip sleeps between measurements, which the
driver handles.

A reading whose CRC fails raises RuntimeError("Invalid CRC calculated") in the
driver, which puts the chip back to sleep first; the board reports it as a
failed transfer, so the provider retries the board rather than treating it as a
provider fault. Before 1.1.23 the driver returned (None, None) instead, with no
error, and left the chip awake
(https://github.com/adafruit/Adafruit_CircuitPython_SHTC3/issues/24, fixed by
https://github.com/adafruit/Adafruit_CircuitPython_SHTC3/pull/25), so the
provider needs 1.1.23 or later.
"""

from __future__ import annotations

import errno
from collections.abc import Mapping
from typing import Any

from anolis_provider_sdk import DeviceType, Function, Signal, ValueType

from ..mock import FakeSHTC3
from .base import DeviceDriver, NotAnswering, nothing_at

TYPE = DeviceType(
    id="shtc3",
    signals=(
        Signal("temperature", ValueType.DOUBLE, unit="C", description="Air temperature"),
        Signal("relative_humidity", ValueType.DOUBLE, unit="%", description="Relative humidity"),
    ),
)


class SHTC3(DeviceDriver):
    type = TYPE
    addresses = (0x70,)  # the driver has no address argument: the chip has one address

    def __init__(self, i2c: Any, address: int) -> None:
        import adafruit_shtc3

        try:
            self._sensor = adafruit_shtc3.SHTC3(i2c)
        except ValueError as err:
            if not nothing_at(err):
                raise
            raise NotAnswering(f"nothing answers at {address:#04x}") from err
        except RuntimeError as err:
            if not str(err).startswith("Failed to find an SHTC3"):
                raise
            raise NotAnswering(f"no SHTC3 at {address:#04x}: {err}") from err

    @staticmethod
    def fake() -> FakeSHTC3:
        return FakeSHTC3()

    def read(self, signal_ids: list[str]) -> Mapping[str, Any]:
        try:
            temperature, humidity = self._sensor.measurements
        except RuntimeError as err:
            if str(err) != "Invalid CRC calculated":
                raise
            raise OSError(errno.EIO, f"SHTC3 reading failed its CRC: {err}") from err
        values = {"temperature": temperature, "relative_humidity": humidity}
        return {sid: float(values[sid]) for sid in signal_ids}

    def call(self, function: Function, args: Mapping[str, Any]) -> Mapping[str, Any] | None:
        raise NotImplementedError("the SHTC3 declares no functions")
