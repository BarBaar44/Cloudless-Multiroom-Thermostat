"""TRV commands checked (#220): tell a TRV's reports apart from a person's change.

What the integration sent to each TRV is kept, and every report the TRV makes
is sorted:

* confirmed: the TRV reports what was sent;
* late or double report: a sleepy TRV still reports the value from before the
  send, reports the old value once more after the new one, or only now answers
  an earlier send that a newer one has replaced; ignored;
* clamp: right after a send the TRV reports something else than was sent and
  than it had (its own minimum or maximum limited it); accepted once and not
  resent while the integration wants the same value;
* a person's change: the TRV reports a new value while nothing was sent (the
  knob, or the TRV's own app); it becomes a change by hand on the room;
* not confirmed: no report of the sent value within the check time; resent
  once, then reported. It is tried again when the TRV reports anything, and
  at the heartbeat.

No Home Assistant imports, so it is unit testable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

# How long a sleepy TRV may take to report a value that was sent
CONFIRM_S: Final = 600.0
# How long after a confirmed send the old value may come once more (double report)
ECHO_S: Final = 120.0

CONFIRMED: Final = "confirmed"
STALE: Final = "stale"
CLAMPED: Final = "clamped"
PERSON: Final = "person"
SAME: Final = "same"


def _same(a: float | None, b: float | None, step: float | None) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= (step or 0.1) / 2 + 1e-6


@dataclass
class TrvRecord:
    """What the integration knows about one TRV's target."""

    held: float | None = None  # the value the TRV holds as far as the integration knows
    sent: float | None = None  # a value sent and not confirmed yet
    sent_at: float = 0.0
    confirmed_at: float = 0.0
    before: float | None = None  # what the TRV reported when it was sent
    resent: bool = False
    clamp: tuple[float, float] | None = None  # (wanted, what the TRV holds instead)
    failed: float | None = None  # a value the TRV never confirmed, after one resend
    retry: bool = False  # try the failed value again
    # Every (value, until) sent lately: until then a report of it can be a late answer
    asked: list[tuple[float, float]] = field(default_factory=list)

    def was_sent(self, value: float, step: float | None, now: float) -> bool:
        return any(now < until and _same(value, sent, step) for sent, until in self.asked)

    def answered(self, now: float) -> None:
        """The TRV answered the newest send: earlier answers can only be trailing now."""
        self.asked = [(sent, min(until, now + ECHO_S)) for sent, until in self.asked]


class TrvChecks:
    """Sent values and the reports of every TRV of a heating system."""

    def __init__(self) -> None:
        self._trvs: dict[str, TrvRecord] = {}

    def record(self, entity_id: str) -> TrvRecord:
        return self._trvs.setdefault(entity_id, TrvRecord())

    def forget(self, entity_id: str) -> None:
        self._trvs.pop(entity_id, None)

    def report(self, entity_id: str, value: float | None, step: float | None, now: float) -> str:
        """Sort a report of the TRV's target."""
        rec = self.record(entity_id)
        if value is not None and rec.failed is not None and rec.sent is None:
            rec.retry = True  # the TRV is there again
        known = rec.sent if rec.sent is not None else rec.held  # what a report is expected to say
        if value is not None and not _same(value, known, step) and rec.was_sent(value, step, now):
            if not _same(value, rec.before, step):
                rec.held = value  # an earlier send arrived late: the TRV holds it now
            return STALE
        if value is not None and not _same(value, known, step) and _same(value, rec.failed, step):
            rec.held = value  # answered only after it was given up: still not a person
            if rec.sent is None:
                rec.failed, rec.confirmed_at = None, now
            return STALE
        if rec.sent is not None:
            return self._report_pending(rec, value, step, now)
        if _same(value, rec.before, step) and now - rec.confirmed_at < ECHO_S:
            return STALE  # the old value once more, right after the new one
        if value is None or rec.held is None or _same(value, rec.held, step):
            if value is not None and rec.held is None:
                rec.held = value
            return SAME
        rec.held = value
        rec.clamp = None
        return PERSON

    def _report_pending(self, rec: TrvRecord, value: float | None, step: float | None, now: float) -> str:
        sent = rec.sent
        if value is None or _same(value, rec.before, step):
            return STALE
        found = CONFIRMED if _same(value, sent, step) else CLAMPED
        if found == CLAMPED and sent is not None:
            rec.clamp = (sent, value)
        rec.held, rec.sent, rec.failed, rec.confirmed_at = value, None, None, now
        rec.answered(now)
        return found

    def want(
        self, entity_id: str, desired: float, reported: float | None, step: float | None, now: float
    ) -> str | None:
        """Whether to send `desired` now: "send", "resend", "failed" or None (nothing to do)."""
        rec = self.record(entity_id)
        replaced = rec.sent is not None and not _same(rec.sent, desired, step)
        # A replaced send may still arrive, so the wanted value goes out after it
        if _same(reported, desired, step) and not replaced:
            if rec.sent is not None:
                rec.confirmed_at = now
            rec.held, rec.sent, rec.failed = reported, None, None
            return None
        if rec.clamp is not None and _same(rec.clamp[0], desired, step) and _same(reported, rec.clamp[1], step):
            return None  # the TRV can't hold it; accepted
        if rec.sent is None and _same(rec.failed, desired, step) and not rec.retry:
            return None  # reported already; wait for the TRV or the heartbeat
        if rec.sent is None or not _same(rec.sent, desired, step):
            return "send"
        if now - rec.sent_at < CONFIRM_S:
            return None  # on its way
        if not rec.resent:
            return "resend"
        rec.failed, rec.sent = desired, None
        return "failed"

    def sent(self, entity_id: str, value: float, reported: float | None, now: float, *, resend: bool = False) -> None:
        rec = self.record(entity_id)
        if not resend:
            rec.before = reported
        rec.sent, rec.sent_at, rec.resent, rec.retry = value, now, resend, False
        rec.asked = [(v, until) for v, until in rec.asked if now < until and v != value]
        rec.asked.append((value, now + CONFIRM_S))

    def retry_failed(self) -> None:
        """Try every value that was never confirmed once more."""
        for rec in self._trvs.values():
            rec.retry = rec.failed is not None and rec.sent is None

    def failing(self, entity_ids: list[str]) -> list[str]:
        return [e for e in entity_ids if e in self._trvs and self._trvs[e].failed is not None]

    def clamped(self, entity_ids: list[str]) -> list[str]:
        return [e for e in entity_ids if e in self._trvs and self._trvs[e].clamp is not None]
