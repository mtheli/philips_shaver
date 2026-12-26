"""Remaining shaves estimate and the speed threshold attribute.

The properties only touch ``self.coordinator.data``, so the sensors are
instantiated without their HA-bound ``__init__`` and fed a coordinator stub.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.philips_shaver.coordinator import UNPERSISTED_KEYS
from custom_components.philips_shaver.sensor import (
    PhilipsRemainingShavesSensor,
    PhilipsSpeedSensor,
    motor_minutes_per_use,
)


def shaves_for(data: dict, oneblade: bool = False) -> int | None:
    sensor = PhilipsRemainingShavesSensor.__new__(PhilipsRemainingShavesSensor)
    sensor.coordinator = SimpleNamespace(data=data)
    sensor._is_oneblade = oneblade
    return sensor.native_value


@pytest.mark.parametrize("oneblade", [False, True])
def test_unknown_without_battery(oneblade: bool) -> None:
    assert shaves_for({}, oneblade) is None


def test_shaver_uses_own_average() -> None:
    # 381 min over 164 uses = 2.3 min each; 80 % of 50 min = 40 min
    data = {
        "battery": 80,
        "total_running_motor": 381,
        "amount_of_operational_turns": 164,
    }
    assert shaves_for(data) == 17


def test_oneblade_uses_own_average() -> None:
    # 64 min over 39 uses = 1.6 min each instead of the default 3 min
    data = {
        "battery": 88,
        "total_running_motor": 64,
        "amount_of_operational_turns": 39,
    }
    assert shaves_for(data, oneblade=True) == 33


def test_oneblade_prefers_fetched_history() -> None:
    data = {
        "battery": 88,
        "total_running_motor": 64,
        "amount_of_operational_turns": 39,
        "history_sessions": [{"avg_current_ma": 200, "duration_seconds": 180}],
    }
    assert shaves_for(data, oneblade=True) == 18


@pytest.mark.parametrize(
    "counters",
    [
        {},  # characteristic missing on the model
        {"total_running_motor": None, "amount_of_operational_turns": 40},
        {"total_running_motor": 80, "amount_of_operational_turns": None},
        {"total_running_motor": 0, "amount_of_operational_turns": 40},
        {"total_running_motor": 80, "amount_of_operational_turns": 0},
        {"total_running_motor": 8, "amount_of_operational_turns": 4},  # too few
        {"total_running_motor": 4, "amount_of_operational_turns": 40},  # too short
        {"total_running_motor": 900, "amount_of_operational_turns": 40},  # too long
    ],
)
def test_falls_back_to_defaults(counters: dict) -> None:
    assert motor_minutes_per_use(counters) is None
    assert shaves_for({"battery": 80, **counters}) == 12
    assert shaves_for({"battery": 88, **counters}, oneblade=True) == 18


def test_speed_exposes_threshold() -> None:
    sensor = PhilipsSpeedSensor.__new__(PhilipsSpeedSensor)
    sensor.coordinator = SimpleNamespace(data={"speed": 0, "speed_threshold_high": 150})
    assert sensor.extra_state_attributes == {"threshold_high": 150}
    sensor.coordinator = SimpleNamespace(data={"speed": 0})
    assert sensor.extra_state_attributes is None


def test_speed_threshold_survives_a_restart() -> None:
    assert "speed_threshold_high" not in UNPERSISTED_KEYS
