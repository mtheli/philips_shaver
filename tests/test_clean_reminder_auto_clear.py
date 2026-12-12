"""The clean reminder is taken off once a cleaning has been counted.

The shaver sets bit 1 of 0x0110 but never clears it itself, not even after a
full run in the cleaning station. A rise of the cleaning counter means the
cleaning happened, so the coordinator clears that bit (and only that bit).
"""

from __future__ import annotations

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.philips_shaver.const import (
    CHAR_SYSTEM_NOTIFICATIONS,
    CONF_ADDRESS,
    CONF_ESP_DEVICE_NAME,
    CONF_TRANSPORT_TYPE,
    DOMAIN,
    TRANSPORT_ESP_BRIDGE,
)
from custom_components.philips_shaver.coordinator import PhilipsShaverCoordinator

ADDRESS = "AA:BB:CC:DD:EE:FF"
MOTOR_BLOCKED = 0x01
CLEAN_REMINDER = 0x02


class FakeTransport:
    """Keeps 0x0110 as the shaver would and records writes."""

    disconnect_count = 0

    def __init__(self, notifications: int, connected: bool = True) -> None:
        self.notifications = notifications
        self.is_connected = connected
        self.writes: list[int] = []

    async def read_char(self, uuid: str) -> bytes:
        assert uuid == CHAR_SYSTEM_NOTIFICATIONS
        return self.notifications.to_bytes(4, "little")

    async def write_char(self, uuid: str, data: bytes) -> None:
        assert uuid == CHAR_SYSTEM_NOTIFICATIONS
        self.notifications = int.from_bytes(data, "little")
        self.writes.append(self.notifications)


def make_coordinator(hass, transport: FakeTransport) -> PhilipsShaverCoordinator:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_ADDRESS: ADDRESS,
            CONF_TRANSPORT_TYPE: TRANSPORT_ESP_BRIDGE,
            CONF_ESP_DEVICE_NAME: "shaver-bridge",
        },
    )
    entry.add_to_hass(hass)
    coordinator = PhilipsShaverCoordinator(hass, entry, transport)
    coordinator._live_setup_done = transport.is_connected
    coordinator.data = {
        **coordinator.data,
        "cleaning_cycles": 91,
        "system_notifications": transport.notifications,
    }
    return coordinator


def push(coordinator: PhilipsShaverCoordinator, **values) -> None:
    coordinator.async_set_updated_data({**coordinator.data, **values})


async def test_counted_cleaning_clears_only_the_clean_reminder(hass) -> None:
    transport = FakeTransport(CLEAN_REMINDER | MOTOR_BLOCKED)
    coordinator = make_coordinator(hass, transport)

    push(coordinator, cleaning_cycles=92)
    await hass.async_block_till_done()

    assert transport.writes == [MOTOR_BLOCKED]
    assert coordinator.data["system_notifications"] == MOTOR_BLOCKED
    assert coordinator._clean_reminder_clear_pending is False


async def test_no_cleaning_leaves_the_reminder(hass) -> None:
    transport = FakeTransport(CLEAN_REMINDER)
    coordinator = make_coordinator(hass, transport)

    push(coordinator, battery=40)
    push(coordinator, cleaning_cycles=91)
    await hass.async_block_till_done()

    assert transport.writes == []
    assert coordinator.data["system_notifications"] == CLEAN_REMINDER


async def test_first_counter_value_is_no_cleaning(hass) -> None:
    """Without a known previous value there is nothing to compare."""
    transport = FakeTransport(CLEAN_REMINDER)
    coordinator = make_coordinator(hass, transport)
    coordinator.data = {**coordinator.data, "cleaning_cycles": None}

    push(coordinator, cleaning_cycles=92)
    await hass.async_block_till_done()

    assert transport.writes == []


async def test_reminder_off_means_nothing_to_clear(hass) -> None:
    transport = FakeTransport(0)
    coordinator = make_coordinator(hass, transport)

    push(coordinator, cleaning_cycles=92)
    await hass.async_block_till_done()

    assert transport.writes == []
    assert coordinator._clean_reminder_clear_pending is False


async def test_cleared_on_next_connect_when_offline(hass) -> None:
    transport = FakeTransport(CLEAN_REMINDER, connected=False)
    coordinator = make_coordinator(hass, transport)

    push(coordinator, cleaning_cycles=92)
    await hass.async_block_till_done()
    assert transport.writes == []
    assert coordinator._clean_reminder_clear_pending is True

    transport.is_connected = True
    coordinator._live_setup_done = True
    coordinator._maybe_clear_clean_reminder()
    await hass.async_block_till_done()

    assert transport.writes == [0]
    assert coordinator.data["system_notifications"] == 0
    assert coordinator._clean_reminder_clear_pending is False


async def test_waits_for_the_live_setup(hass) -> None:
    """The initial read must not start a write before subscriptions exist."""
    transport = FakeTransport(CLEAN_REMINDER)
    coordinator = make_coordinator(hass, transport)
    coordinator._live_setup_done = False

    push(coordinator, cleaning_cycles=92)
    await hass.async_block_till_done()
    assert transport.writes == []

    coordinator._live_setup_done = True
    coordinator._maybe_clear_clean_reminder()
    await hass.async_block_till_done()
    assert transport.writes == [0]


async def test_clear_notification_bits_is_read_modify_write(hass) -> None:
    transport = FakeTransport(CLEAN_REMINDER | MOTOR_BLOCKED | 0x10)
    coordinator = make_coordinator(hass, transport)

    assert await coordinator.async_clear_notification_bits(MOTOR_BLOCKED) is True

    assert transport.writes == [CLEAN_REMINDER | 0x10]
    assert coordinator.data["system_notifications"] == CLEAN_REMINDER | 0x10


async def test_clear_notification_bits_needs_a_connection(hass) -> None:
    transport = FakeTransport(CLEAN_REMINDER, connected=False)
    coordinator = make_coordinator(hass, transport)

    assert await coordinator.async_clear_notification_bits(CLEAN_REMINDER) is False
    assert transport.writes == []
