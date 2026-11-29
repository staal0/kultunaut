"""Setup, entity and bus event tests."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from custom_components.ligehernu.const import (
    CONF_AREA,
    CONF_DAYS_AHEAD,
    CONF_GENRES,
    CONF_LOCATIONS,
    CONF_MAX_EVENTS,
    CONF_REGION,
    DOMAIN,
    EVENT_LIST_URL,
    EVENT_NEW_ARTICLE,
    EVENT_NEW_EVENT,
)

from .conftest import NEWS_AALBORG


def _entry(hass: HomeAssistant, **extra) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="LigeHer.nu Aalborg",
        data={
            CONF_REGION: "aalborg",
            CONF_AREA: "Aalborg-storkommune",
            CONF_LOCATIONS: [],
            CONF_GENRES: [],
            CONF_DAYS_AHEAD: 7,
            CONF_MAX_EVENTS: 100,
            **extra,
        },
    )
    entry.add_to_hass(hass)
    return entry


async def test_setup_creates_entities(hass: HomeAssistant, mock_site, danish_time) -> None:
    """Calendar and sensors are populated from the fixtures."""
    entry = _entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    upcoming = hass.states.get("sensor.ligeher_nu_aalborg_upcoming_events")
    assert upcoming is not None
    assert int(upcoming.state) == 12
    assert upcoming.attributes["events"][0]["title"]

    next_event = hass.states.get("sensor.ligeher_nu_aalborg_next_event")
    assert next_event.state == "2026-11-29T07:45:00+00:00"  # 08:45 local
    assert next_event.attributes["title"] == "Ocr - holdtræning Indendørs"
    assert next_event.attributes["location"] == "Thorøs Gym"

    article = hass.states.get("sensor.ligeher_nu_aalborg_latest_event_news")
    assert article.state == "Orange march satte fokus på vold mod kvinder"
    assert len(article.attributes["articles"]) == 15

    calendar = hass.states.get("calendar.ligeher_nu_aalborg_events")
    assert calendar is not None
    # An all-day event on the 29th is in progress at 08:00.
    assert calendar.state == "on"

    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": calendar.entity_id,
            "start_date_time": "2026-11-29T00:00:00+01:00",
            "end_date_time": "2026-11-30T00:00:00+01:00",
        },
        blocking=True,
        return_response=True,
    )
    events = result[calendar.entity_id]["events"]
    assert len(events) == 12
    ocr = next(e for e in events if e["summary"] == "Ocr - holdtræning Indendørs")
    assert ocr["start"] == "2026-11-29T08:45:00+01:00"
    assert ocr["end"] == "2026-11-29T10:00:00+01:00"
    assert ocr["location"] == "Thorøs Gym"
    assert "ArrNr=20567176" in ocr["description"]

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retries_when_offline(hass: HomeAssistant, aioclient_mock, danish_time) -> None:
    """A failing first refresh puts the entry in setup-retry."""
    aioclient_mock.get(EVENT_LIST_URL, status=503)
    entry = _entry(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_postal_filter_is_sent(hass: HomeAssistant, mock_site, danish_time) -> None:
    """Configured postal towns replace the area parameter."""
    entry = _entry(hass, **{CONF_LOCATIONS: ["Nørresundby", "Dyssegård "]})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    event_calls = [c for c in mock_site.mock_calls if str(c[1]).startswith(EVENT_LIST_URL)]
    assert event_calls
    query = event_calls[0][1].query
    assert query["Area"] == "Nørresundby-postby|Dyssegård -postby"
    assert query["ArrStartdato"] == "29/11 2026"
    assert query["ArrSlutdato"] == "06/12 2026"
    assert query["Rating"] == "5"


async def test_new_items_fire_bus_events(
    hass: HomeAssistant,
    aioclient_mock,
    event_list_html,
    article_list_html,
    danish_time,
    freezer,
) -> None:
    """New events/articles fire bus events; the first load does not."""
    aioclient_mock.get(EVENT_LIST_URL, content=event_list_html)
    aioclient_mock.get(NEWS_AALBORG, content=article_list_html)
    new_events = async_capture_events(hass, EVENT_NEW_EVENT)
    new_articles = async_capture_events(hass, EVENT_NEW_ARTICLE)

    entry = _entry(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert new_events == []
    assert new_articles == []

    aioclient_mock.clear_requests()
    aioclient_mock.get(
        EVENT_LIST_URL,
        content=event_list_html.replace(b'data-arrnr="20567176"', b'data-arrnr="99999999"'),
    )
    aioclient_mock.get(
        NEWS_AALBORG,
        content=article_list_html.replace(b'data-article-id="6266756"', b'data-article-id="1"'),
    )
    freezer.tick(timedelta(hours=1, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert [e.data["id"] for e in new_events] == ["99999999"]
    assert new_events[0].data["title"] == "Ocr - holdtræning Indendørs"
    assert new_events[0].data["region"] == "aalborg"
    assert [e.data["id"] for e in new_articles] == ["1"]
