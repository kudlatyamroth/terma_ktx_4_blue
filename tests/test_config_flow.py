"""Options schema for the rated power (no Home Assistant instance needed)."""

from __future__ import annotations

import probatio
import pytest

from custom_components.terma_moa_blue.config_flow import OPTIONS_SCHEMA
from custom_components.terma_moa_blue.const import CONF_RATED_POWER


def test_rated_power_default() -> None:
    assert OPTIONS_SCHEMA({}) == {CONF_RATED_POWER: 200}


def test_rated_power_coerced_to_int() -> None:
    assert OPTIONS_SCHEMA({CONF_RATED_POWER: 400.0}) == {CONF_RATED_POWER: 400}


@pytest.mark.parametrize("power", [100, 1200])
def test_rated_power_out_of_range(power: int) -> None:
    with pytest.raises(probatio.Invalid):
        OPTIONS_SCHEMA({CONF_RATED_POWER: power})
