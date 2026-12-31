"""Repair issue for a shaver whose pairing with the ESP bridge fails.

The bridge reports ``auth_failed`` after three failed encryptions in a row,
and ``ready`` once the shaver is usable, but also when it only gave up
waiting; firmware from 1.16.0 on marks that ``ready`` with ``auth_failed``.
"""

from types import SimpleNamespace

import pytest
from homeassistant.helpers import issue_registry as ir

from custom_components.philips_shaver.coordinator import (
    PhilipsShaverCoordinator,
)
from custom_components.philips_shaver.transport import EspBridgeTransport

ISSUE = "esp_bridge_pairing_aa:bb:cc:dd:ee:ff"


@pytest.fixture
def calls(monkeypatch):
    seen = {"create": [], "delete": []}
    monkeypatch.setattr(
        ir, "async_create_issue",
        lambda hass, domain, issue_id, **kw: seen["create"].append((issue_id, kw)),
    )
    monkeypatch.setattr(
        ir, "async_delete_issue",
        lambda hass, domain, issue_id: seen["delete"].append(issue_id),
    )
    return seen


@pytest.fixture
def transport():
    transport = EspBridgeTransport.__new__(EspBridgeTransport)
    transport._esp_bridge_id = "xp9201"
    coord = PhilipsShaverCoordinator.__new__(PhilipsShaverCoordinator)
    coord.hass = None
    coord.address = "AA:BB:CC:DD:EE:FF"
    coord.entry = SimpleNamespace(
        title="Shaver", data={"esp_device_name": "Atom-S3R"}
    )
    transport.set_pairing_callback(coord._on_bridge_pairing)
    return transport


def test_auth_failed_raises_issue(calls, transport) -> None:
    transport._report_pairing({"status": "auth_failed", "bridge_id": "xp9201"})
    [(issue_id, kw)] = calls["create"]
    assert issue_id == ISSUE
    assert kw["translation_key"] == "esp_bridge_pairing"
    assert kw["translation_placeholders"] == {
        "device": "Shaver",
        "esp_device": "Atom-S3R",
    }
    assert calls["delete"] == []


@pytest.mark.parametrize(
    "extra", [{}, {"auth_failed": "false"}], ids=["old firmware", "1.16.0"]
)
def test_ready_clears_issue(calls, transport, extra) -> None:
    transport._report_pairing({"status": "ready", **extra})
    assert calls == {"create": [], "delete": [ISSUE]}


@pytest.mark.parametrize(
    "event",
    [
        {"status": "ready", "auth_failed": "true"},
        {"status": "connected"},
        {"status": "disconnected"},
        {"status": "heartbeat"},
        {"status": "auth_failed", "bridge_id": "oneblade"},
        {"status": "ready", "bridge_id": "oneblade"},
    ],
)
def test_other_events_leave_issue_alone(calls, transport, event) -> None:
    transport._report_pairing(event)
    assert calls == {"create": [], "delete": []}
