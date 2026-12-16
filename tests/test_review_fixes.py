"""Behaviour asked for in the HACS default-store review, and the 1.0.0 fixes.

All values are SYNTHETIC; only the HTTP client is stubbed.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.helpers import entity_registry as er  # noqa: E402

from custom_components.electrica.const import DOMAIN  # noqa: E402

from .test_integration_setup import NLC, entry, loaded  # noqa: E402,F401


async def test_no_invoice_link_in_state_attributes(hass: HomeAssistant, loaded):
    """State attributes land in the recorder and are visible to every user."""
    attrs = hass.states.get(f"sensor.{DOMAIN}_{NLC}_amount_due").attributes
    assert "pdf_url" not in attrs
    assert all("pdf_url" not in row for row in attrs.get("history", []))


async def test_the_button_still_finds_a_renamed_reading_entity(hass: HomeAssistant, loaded):
    registry = er.async_get(hass)
    old_id = f"number.{DOMAIN}_{NLC}_reading_to_submit"
    registry.async_update_entity(old_id, new_entity_id="number.my_meter_reading")
    await hass.async_block_till_done()

    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.my_meter_reading", "value": 800}, blocking=True
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": f"button.{DOMAIN}_{NLC}_submit_reading"}, blocking=True
    )

    store = loaded.runtime_data.reading_store
    assert [r["index"] for r in store.local_readings(NLC)] == [800.0]


async def test_a_failed_update_retries_soon_then_the_interval_returns(
    hass: HomeAssistant, loaded
):
    coordinator = loaded.runtime_data
    normal = coordinator.update_interval
    assert normal == timedelta(hours=6)

    async def down(*_args, **_kwargs):
        from aioelectricaromania import ElectricaConnectionError

        raise ElectricaConnectionError("Electrica did not answer in time")

    api = coordinator.api
    original = api.async_get_hierarchy
    api.async_get_hierarchy = down
    await coordinator.async_refresh()
    assert not coordinator.last_update_success
    assert coordinator.update_interval == timedelta(minutes=15)

    api.async_get_hierarchy = original
    await coordinator.async_refresh()
    assert coordinator.last_update_success
    assert coordinator.update_interval == normal


def test_statistics_metadata_declares_the_unit_class_where_known():
    """Sent on Home Assistant 2025.11+, withheld where older releases would reject it."""
    from homeassistant.components.recorder.models import StatisticMetaData

    from custom_components.electrica.statistics import _metadata

    metadata = _metadata("electrica:consumption_x", "x")
    if "unit_class" in StatisticMetaData.__annotations__:
        assert metadata["unit_class"] == "energy"
    else:
        assert "unit_class" not in metadata


@pytest.mark.parametrize(
    ("error", "message"),
    [("rejected", "did not accept the reading"), ("timeout", "may still have arrived")],
)
async def test_a_failed_submission_is_not_recorded_as_sent(
    hass: HomeAssistant, loaded, error, message
):
    from unittest.mock import AsyncMock

    from homeassistant.exceptions import HomeAssistantError
    from homeassistant.util import dt as dt_util

    from aioelectricaromania import ElectricaConnectionError, ElectricaError

    coordinator = loaded.runtime_data
    point = coordinator.data[NLC]
    today = dt_util.now().date()
    point.pac_start, point.pac_end = today - timedelta(days=1), today + timedelta(days=1)
    failure = ElectricaConnectionError("timed out") if error == "timeout" else ElectricaError("Index invalid")
    coordinator.api.async_set_index = AsyncMock(side_effect=failure)

    async def press():
        await hass.services.async_call(
            "button", "press", {"entity_id": f"button.{DOMAIN}_{NLC}_submit_reading"}, blocking=True
        )

    await hass.services.async_call(
        "number", "set_value", {"entity_id": f"number.{DOMAIN}_{NLC}_reading_to_submit", "value": 800},
        blocking=True,
    )
    with pytest.raises(HomeAssistantError, match=message):
        await press()
    store = coordinator.reading_store
    assert not store.already_submitted(NLC, point.pac_end)
    assert [r["index"] for r in store.local_readings(NLC)] == [800.0]

    # The next press retries, and a confirmed send is recorded.
    coordinator.api.async_set_index = AsyncMock(return_value={"status": "0", "httpCode": "200"})
    await press()
    assert store.already_submitted(NLC, point.pac_end)


@pytest.mark.parametrize(("seen", "expected"), [(728.0, 700.0), (650.0, 728.0)])
async def test_after_a_restart_only_a_newer_index_replaces_a_low_value(
    hass: HomeAssistant, loaded, seen, expected
):
    from unittest.mock import AsyncMock, MagicMock

    from homeassistant.core import State

    from custom_components.electrica.number import ElectricaReadingNumber

    coordinator = loaded.runtime_data
    coordinator.data[NLC].readings[-1].index = 728.0
    number = ElectricaReadingNumber(coordinator, loaded, NLC)
    number.async_get_last_state = AsyncMock(
        return_value=State("number.x", "700", {"last_known_index": seen})
    )
    await number.async_added_to_hass()
    assert number.native_value == expected

    number.async_write_ha_state = MagicMock()
    await number.async_set_native_value(801.7)
    assert number.native_value == 801


async def test_two_quick_presses_send_one_reading(hass: HomeAssistant, loaded):
    import asyncio

    from homeassistant.util import dt as dt_util

    coordinator = loaded.runtime_data
    point = coordinator.data[NLC]
    today = dt_util.now().date()
    point.pac_start, point.pac_end = today - timedelta(days=1), today + timedelta(days=1)
    sent = []

    async def slow(*args):
        sent.append(args[-1])
        await asyncio.sleep(0.02)
        return {"httpCode": "200"}

    coordinator.api.async_set_index = slow

    async def press(value):
        await hass.services.async_call(
            "number", "set_value",
            {"entity_id": f"number.{DOMAIN}_{NLC}_reading_to_submit", "value": value}, blocking=True,
        )
        await hass.services.async_call(
            "button", "press", {"entity_id": f"button.{DOMAIN}_{NLC}_submit_reading"}, blocking=True
        )

    await asyncio.gather(press(800), press(800))
    assert sent == [800]


async def test_a_typo_can_be_corrected_the_same_day(hass: HomeAssistant, loaded):
    async def press(value):
        await hass.services.async_call(
            "number", "set_value",
            {"entity_id": f"number.{DOMAIN}_{NLC}_reading_to_submit", "value": value}, blocking=True,
        )
        await hass.services.async_call(
            "button", "press", {"entity_id": f"button.{DOMAIN}_{NLC}_submit_reading"}, blocking=True
        )

    await press(8000)
    await press(800)
    readings = loaded.runtime_data.reading_store.local_readings(NLC)
    assert [r["index"] for r in readings] == [800.0]


async def test_a_point_without_invoices_does_not_get_its_neighbours(loaded):
    from types import SimpleNamespace

    from aioelectricaromania import Invoice, PointData

    async def get_point(point, _hierarchy):
        return PointData(nlc=point.nlc, client_code=point.client_code)

    def invoice(nlc):
        return Invoice("1", "F1", None, None, 10.0, 10.0, "neachitat", nlc=nlc)

    api = SimpleNamespace(async_get_point=get_point)
    point = SimpleNamespace(nlc="B", client_code="C")
    fetch = loaded.runtime_data._fetch_point
    assert (await fetch(api, point, {}, {"C": [invoice("A")]}, {})).invoices == []
    assert len((await fetch(api, point, {}, {"C": [invoice(None)]}, {})).invoices) == 1
