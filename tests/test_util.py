"""Shared helpers."""

from datetime import UTC, datetime

import pytest

from custom_components.cloudless_multiroom_thermostat.util import parse_dt


def test_parse_dt_reads_stored_timestamps() -> None:
    assert parse_dt("2026-12-01T12:00:00+00:00") == datetime(2026, 12, 1, 12, tzinfo=UTC)


def test_parse_dt_refuses_anything_else() -> None:
    with pytest.raises(ValueError, match="Not a timestamp"):
        parse_dt("tomorrow")
