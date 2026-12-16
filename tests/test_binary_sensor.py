"""Tests for the native-signalling entities (problem class, relative due date).

An integration cannot set frontend colours, so urgency is signalled through
device classes and icons instead. All data here is SYNTHETIC.
"""

from __future__ import annotations

from datetime import date, datetime
from unittest.mock import patch

import pytest

pytest.importorskip("homeassistant")

from homeassistant.components.binary_sensor import (  # noqa: E402
    BinarySensorDeviceClass,
)

from custom_components.electrica.binary_sensor import BINARY_SENSORS  # noqa: E402
from aioelectricaromania import Invoice, PointData  # noqa: E402
from custom_components.electrica.sensor import (  # noqa: E402
    SENSORS,
    _due_datetime,
    _due_icon,
)

NLC = "1234567890"


def _point(*, unpaid: float = 0.0, due: date | None = date(2026, 7, 29)) -> PointData:
    point = PointData(nlc=NLC, client_code=NLC)
    point.invoices = [
        Invoice(
            invoice_id="900000001",
            fiscal_number="FF-0001",
            issue_date=date(2026, 7, 14),
            due_date=due,
            total=15.15,
            unpaid=unpaid,
            status="neachitat" if unpaid else "achitat",
        )
    ]
    return point


def _binary(key: str):
    return next(d for d in BINARY_SENSORS if d.key == key)


# ── Overdue signalling ──────────────────────────────────────────────────────
def test_overdue_uses_the_problem_device_class():
    # device_class "problem" is what makes Home Assistant render it red.
    assert _binary("overdue").device_class is BinarySensorDeviceClass.PROBLEM


@pytest.mark.parametrize(
    ("day", "unpaid", "overdue"),
    [("2026-07-29", 15.15, False), ("2026-07-30", 15.15, True), ("2026-07-30", 0.0, False)],
)
def test_overdue_means_unpaid_after_the_due_date(day, unpaid, overdue):
    point = _point(unpaid=unpaid)
    text = next(d for d in SENSORS if d.key == "overdue")
    with patch("homeassistant.util.dt.now", return_value=datetime.fromisoformat(day)):
        assert _binary("overdue").value_fn(point) is overdue
        assert text.value_fn(point) == ("yes" if overdue else "no")
        assert _due_icon(point) == ("mdi:calendar-alert" if overdue else "mdi:calendar-clock")


def test_overdue_attributes_carry_the_amount():
    attrs = _binary("overdue").attrs_fn(_point(unpaid=15.15))
    assert attrs["amount_due"] == 15.15
    assert attrs["unpaid_invoices"] == 1
    assert attrs["due_date"] == "2026-07-29"


# ── Self-reading window ─────────────────────────────────────────────────────
def test_self_reading_window_is_not_a_problem_class():
    # An open window is useful, not a fault — it must not render as an alert.
    assert _binary("self_reading_open").device_class is None


# ── Relative due date ───────────────────────────────────────────────────────
def test_due_date_timestamp_is_timezone_aware():
    value = _due_datetime(_point(unpaid=15.15))
    assert value is not None
    assert value.tzinfo is not None  # HA requires tz-aware timestamps
    assert (value.year, value.month, value.day) == (2026, 7, 29)


def test_due_date_timestamp_handles_missing_dates():
    assert _due_datetime(_point(unpaid=15.15, due=None)) is None
    assert _due_datetime(PointData(nlc=NLC, client_code=NLC)) is None



def test_plain_due_date_reports_the_next_deadline_as_iso_text():
    plain = next(d for d in SENSORS if d.key == "due_date")
    assert plain.device_class is None  # still plain text, not a timestamp
    assert plain.value_fn(_point(unpaid=15.15)) == "2026-07-29"


def test_due_dates_are_empty_once_everything_is_paid():
    # A settled account must not read like a missed payment ("23 hours ago").
    paid = _point(unpaid=0.0)
    plain = next(d for d in SENSORS if d.key == "due_date")
    assert plain.value_fn(paid) is None
    assert _due_datetime(paid) is None


def test_due_date_picks_the_earliest_unpaid_invoice():
    point = _point(unpaid=15.15)
    point.invoices.append(
        Invoice(
            invoice_id="900000002",
            fiscal_number="FF-0002",
            issue_date=date(2026, 8, 14),
            due_date=date(2026, 8, 29),
            total=20.0,
            unpaid=20.0,
            status="neachitat",
        )
    )
    # The later invoice is newer, but the earlier deadline is the one that counts.
    assert _due_datetime(point).date() == date(2026, 7, 29)


@pytest.mark.parametrize(("amount", "on"), [(15.15, True), (0.0, False)])
def test_an_unpaid_invoice_is_red_before_its_due_date(amount, on):
    sensor, point = _binary("unpaid_invoice"), _point(unpaid=amount)
    assert sensor.device_class is BinarySensorDeviceClass.PROBLEM
    assert sensor.value_fn(point) is on
    assert sensor.attrs_fn(point) == {
        "amount_due": amount,
        "unpaid_invoices": int(on),
        "next_due_date": "2026-07-29" if on else None,
    }
