"""Records the last shave: when it was, how long it took and how it went."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

# The shaver itself closes a usage period this long after the last run;
# until then, another run belongs to the same shave.
PAUSE_LIMIT = timedelta(minutes=30)

# Shorter runs are not a shave (the motor also blips after a cleaning).
MIN_RUN_SECONDS = 5.0

# Longest shave whose course is kept; it goes into the store and into a
# state attribute, so it has to stay small.
MAX_SEGMENTS = 600

# States without contact: a course made only of these says nothing.
_IDLE_STATES = {"no_contact", "none", "unknown"}


def pressure_state(data: dict[str, Any]) -> str | None:
    """Rate the pressure by the limits of the active mode (0x0332)."""
    pressure = data.get("pressure")
    if pressure is None:
        return None
    settings = data.get("shaving_settings")
    if not settings:
        return "no_contact"
    if pressure < settings.get("pressure_base_value", 500):
        return "no_contact"
    if pressure < settings.get("pressure_limit_low", 1500):
        return "too_low"
    if pressure <= settings.get("pressure_limit_high", 4000):
        return "optimal"
    return "too_high"


def _verdict(data: dict[str, Any]) -> str:
    """How the shave is going right now: the OneBlade's speed, else pressure."""
    if data.get("speed") is not None:
        return data.get("speed_verdict") or "none"
    return pressure_state(data) or "no_contact"


def _add(segments: list[list[Any]], state: str, seconds: float) -> None:
    if seconds <= 0:
        return
    if segments and segments[-1][0] == state:
        segments[-1][1] = round(segments[-1][1] + seconds, 1)
    else:
        segments.append([state, round(seconds, 1)])


class ShaveRecorder:
    """Follows the coordinator data and turns each shave into a record.

    Keeps its own idea of the previous state: the coordinator changes its
    data in place on a disconnect, so old and new data cannot be compared.
    """

    def __init__(self) -> None:
        self._since: datetime | None = None
        self._state = ""
        self._segments: list[list[Any]] = []
        self._missed = 0
        self._uses: int | None = None
        # The cleaning station runs the motor too, and the shaver reports
        # that as shaving shortly before and after the cleaning itself.
        self._cleaning = False

    def update(
        self, data: dict[str, Any], now: datetime
    ) -> dict[str, Any] | None:
        """Take in new data; returns the record whenever it has changed."""
        progress = data.get("cleaning_progress")
        running = data.get("device_state") == "shaving"
        if progress is not None and 0 < progress < 100:
            self._cleaning = running
            self._since = None
            return None
        if self._cleaning:
            self._cleaning = running
            return None

        if running and self._since is None:
            self._since = now
            self._state = _verdict(data)
            self._segments = []
            self._missed = data.get("shaving_time") or 0
            self._uses = data.get("amount_of_operational_turns")
            # A run seen here must not make the record look outdated later,
            # even if it turns out to be a cleaning or too short.
            record = current_record(data)
            if record and record.get("uses") != self._uses:
                return {**record, "uses": self._uses}
            return None
        if self._since is None:
            return None
        if running:
            # The time only counts up during a run. A drop means that the
            # start still carried the value of the shave before.
            self._missed = min(self._missed, data.get("shaving_time") or 0)

        _add(self._segments, self._state, (now - self._since).total_seconds())
        self._since = now if running else None
        self._state = _verdict(data)
        return None if running else self._finish(data.get("last_shave"), now)

    def _finish(
        self, previous: dict[str, Any] | None, now: datetime
    ) -> dict[str, Any] | None:
        run = self._segments
        seconds = sum(s for _, s in run)
        if seconds < MIN_RUN_SECONDS:
            return None

        started = now - timedelta(seconds=seconds)
        before: list[list[Any]] = []
        duration = seconds
        ended = _parse(previous.get("ended")) if previous else None
        if ended and timedelta(0) <= started - ended < PAUSE_LIMIT:
            before = [list(s) for s in previous.get("segments") or []]
            duration += previous.get("duration") or 0
            if not before:
                before = [["unknown", previous.get("duration") or 0]]
        elif self._missed:
            # Connected only after the shaver had been switched on.
            duration += self._missed
            before = [["unknown", self._missed]]

        segments = before
        for state, length in run:
            _add(segments, state, length)
        if len(segments) > MAX_SEGMENTS or all(
            state in _IDLE_STATES for state, _ in segments
        ):
            segments = []
        return {
            "ended": now.isoformat(),
            "duration": round(duration),
            "segments": segments,
            "uses": self._uses,
        }


def _parse(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def current_record(data: dict[str, Any]) -> dict[str, Any] | None:
    """The recorded shave, unless the shaver has been used without us since.

    The usage counter goes up by one after each shave, so a rise of two or
    more since the recorded one began means that it is not the last anymore.
    """
    record = data.get("last_shave")
    if not isinstance(record, dict) or _parse(record.get("ended")) is None:
        return None
    before, uses = record.get("uses"), data.get("amount_of_operational_turns")
    if before is not None and uses is not None and uses > before + 1:
        return None
    return record
