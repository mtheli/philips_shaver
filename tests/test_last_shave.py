"""Recording of the last shave.

The sequences follow what an XP9201 and a OneBlade QP4530 reported, including
the seconds of "shaving" around a run in the cleaning station.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from custom_components.philips_shaver.last_shave import (
    MAX_SEGMENTS,
    ShaveRecorder,
    current_record,
)
from custom_components.philips_shaver.sensor import PhilipsLastShaveSensor

from .test_store_restore import make_coordinator

START = datetime(2026, 12, 21, 6, 14, 58, tzinfo=timezone.utc)


class Shaver:
    """Feeds the recorder the way the coordinator does, with a clock."""

    def __init__(self, **data) -> None:
        self.recorder = ShaveRecorder()
        self.now = START
        self.data = {
            "device_state": "off",
            "cleaning_progress": 100,
            "pressure": 0,
            "shaving_settings": {
                "pressure_base_value": 500,
                "pressure_limit_low": 1500,
                "pressure_limit_high": 4000,
            },
            "shaving_time": 0,
            "amount_of_operational_turns": 162,
            "last_shave": None,
            **data,
        }

    def report(self, after: float = 0, **values) -> None:
        self.now += timedelta(seconds=after)
        self.data.update(values)
        if record := self.recorder.update(self.data, self.now):
            self.data["last_shave"] = record

    def shave(self) -> None:
        self.report(device_state="shaving")
        self.report(2, pressure=2500)
        self.report(20, pressure=5200)
        self.report(5, pressure=900)
        self.report(3, pressure=0)
        self.report(1, device_state="off")

    def clean(self) -> None:
        self.report(9, device_state="shaving")
        self.report(3, cleaning_progress=0)
        self.report(1, cleaning_progress=1)
        self.report(61, cleaning_progress=99)
        self.report(1, cleaning_progress=100, amount_of_operational_turns=163)
        self.report(0.4, device_state="off")

    @property
    def record(self):
        return self.data["last_shave"]


SHAVE = [
    ["no_contact", 2],
    ["optimal", 20],
    ["too_high", 5],
    ["too_low", 3],
    ["no_contact", 1],
]


def test_records_the_course() -> None:
    shaver = Shaver()
    shaver.shave()
    assert shaver.record == {
        "ended": (START + timedelta(seconds=31)).isoformat(),
        "duration": 31,
        "segments": SHAVE,
        "uses": 162,
    }


def test_cleaning_is_not_a_shave() -> None:
    shaver = Shaver()
    shaver.shave()
    before = shaver.record
    shaver.clean()
    assert shaver.record == before
    assert current_record(shaver.data) == before


def test_touch_up_after_cleaning_keeps_the_record() -> None:
    shaver = Shaver()
    shaver.shave()
    shaver.clean()
    shaver.report(300)
    shaver.shave()
    shaver.report(1800, amount_of_operational_turns=164)
    assert current_record(shaver.data)["duration"] == 62


def test_seen_cleaning_does_not_outdate_the_record() -> None:
    shaver = Shaver()
    shaver.shave()
    shaver.report(1800, amount_of_operational_turns=163)
    shaver.report(86400)
    shaver.clean()
    shaver.report(1800, amount_of_operational_turns=164)
    assert current_record(shaver.data)["duration"] == 31


def test_stale_time_at_the_start_is_not_counted() -> None:
    shaver = Shaver(pressure=2500, shaving_time=108)
    shaver.report(device_state="shaving")
    shaver.report(0.2, shaving_time=0)
    shaver.report(19.8, shaving_time=20)
    shaver.report(device_state="off")
    assert shaver.record["duration"] == 20
    assert shaver.record["segments"] == [["optimal", 20]]


@pytest.mark.parametrize("blip", [0.4, 20])
def test_motor_after_cleaning_is_ignored(blip: float) -> None:
    shaver = Shaver()
    shaver.report(device_state="shaving")
    shaver.report(4, cleaning_progress=1)
    shaver.report(60, cleaning_progress=100)
    shaver.report(blip, device_state="off")
    assert shaver.record is None
    # The next shave counts again.
    shaver.report(600)
    shaver.shave()
    assert shaver.record["duration"] == 31


def test_pause_continues_the_shave() -> None:
    shaver = Shaver()
    shaver.shave()
    shaver.report(600, shaving_time=31)
    shaver.shave()
    assert shaver.record["duration"] == 62
    assert sum(s for _, s in shaver.record["segments"]) == 62


def test_new_shave_after_the_pause_limit() -> None:
    shaver = Shaver()
    shaver.shave()
    shaver.report(31 * 60, shaving_time=0, amount_of_operational_turns=163)
    shaver.shave()
    assert shaver.record["duration"] == 31
    assert shaver.record["uses"] == 163


def test_link_drop_leaves_a_gap_not_a_new_shave() -> None:
    shaver = Shaver()
    shaver.report(device_state="shaving", pressure=2500)
    shaver.report(20, device_state="off")
    shaver.report(8, device_state="shaving", shaving_time=28)
    shaver.report(15, device_state="off")
    assert shaver.record["duration"] == 35


def test_connected_during_the_shave() -> None:
    shaver = Shaver(pressure=2500)
    shaver.report(device_state="shaving", shaving_time=12)
    shaver.report(20, device_state="off")
    assert shaver.record["duration"] == 32
    assert shaver.record["segments"] == [["unknown", 12], ["optimal", 20]]


def test_no_course_without_contact() -> None:
    # An attachment the shaver cannot name: no pressure during 105 s.
    shaver = Shaver()
    shaver.report(device_state="shaving")
    shaver.report(105, device_state="off")
    assert shaver.record["duration"] == 105
    assert shaver.record["segments"] == []


def test_course_is_limited() -> None:
    shaver = Shaver()
    shaver.report(device_state="shaving")
    for i in range(MAX_SEGMENTS + 5):
        shaver.report(1, pressure=2500 if i % 2 else 5000)
    shaver.report(1, device_state="off")
    assert shaver.record["duration"] == MAX_SEGMENTS + 6
    assert shaver.record["segments"] == []


def test_oneblade_rates_the_speed() -> None:
    shaver = Shaver(speed=0, speed_verdict="none", cleaning_progress=None)
    shaver.report(device_state="shaving")
    shaver.report(1, speed=90, speed_verdict="optimal")
    shaver.report(73, speed=160, speed_verdict="too_fast")
    shaver.report(4, device_state="off")
    assert shaver.record["segments"] == [
        ["none", 1],
        ["optimal", 73],
        ["too_fast", 4],
    ]


def test_dropped_when_used_without_us() -> None:
    shaver = Shaver()
    shaver.shave()
    shaver.data["amount_of_operational_turns"] = 163
    assert current_record(shaver.data)
    shaver.data["amount_of_operational_turns"] = 164
    assert current_record(shaver.data) is None


def test_sensor() -> None:
    shaver = Shaver()
    sensor = PhilipsLastShaveSensor.__new__(PhilipsLastShaveSensor)
    sensor.coordinator = SimpleNamespace(data=shaver.data)
    assert sensor.native_value is None
    assert sensor.extra_state_attributes is None
    shaver.shave()
    assert sensor.native_value == START + timedelta(seconds=31)
    assert sensor.extra_state_attributes == {"duration": 31, "segments": SHAVE}


async def test_coordinator_records_and_restores(hass, hass_storage, freezer) -> None:
    """Also when the coordinator changes its data in place, as on a drop."""
    coordinator, entry = make_coordinator(hass)
    freezer.move_to(START)
    coordinator.async_set_updated_data({**coordinator.data, "device_state": "shaving"})
    freezer.tick(40)
    coordinator.data["device_state"] = "off"
    coordinator.async_set_updated_data(coordinator.data)
    record = coordinator.data["last_shave"]
    assert record["duration"] == 40

    await coordinator._store.async_save(coordinator._data_to_save())
    coordinator.data["last_shave"] = None
    await coordinator.async_load_stored_data()
    assert coordinator.data["last_shave"] == record
