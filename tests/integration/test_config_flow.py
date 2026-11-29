"""Config and options flow tests."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.kultunaut.const import (
    AREA_ALL,
    CONF_AREA,
    CONF_DAYS_AHEAD,
    CONF_GENRES,
    CONF_LOCATIONS,
    CONF_MAX_EVENTS,
    DOMAIN,
    EVENT_LIST_URL,
)

FILTERS = {
    CONF_AREA: "Aalborg-storkommune",
    CONF_GENRES: [],
    CONF_DAYS_AHEAD: 7,
    CONF_MAX_EVENTS: 100,
}


async def _start(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return result["flow_id"]


async def test_full_flow(hass: HomeAssistant, mock_site, danish_time) -> None:
    """Happy path with defaults."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, FILTERS)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "KultuNaut Aalborg kommune"
    assert result["data"] == {**FILTERS, CONF_LOCATIONS: []}


async def test_flow_with_postal_codes(hass: HomeAssistant, mock_site, danish_time) -> None:
    """Postal codes and towns resolve to KultuNaut postal towns."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        {**FILTERS, CONF_LOCATIONS: "9400, hals", CONF_GENRES: ["musik", "boern"]},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "KultuNaut Nørresundby, Hals · boern, musik"
    assert result["data"][CONF_LOCATIONS] == ["Nørresundby", "Hals"]
    assert result["data"][CONF_GENRES] == ["boern", "musik"]

    event_calls = [c for c in mock_site.mock_calls if str(c[1]).startswith(EVENT_LIST_URL)]
    params = event_calls[0][1].query
    assert params["Area"] == "Nørresundby-postby|Hals-postby"
    assert params["Genre"] == "Børn|Musik"


async def test_flow_invalid_location(hass: HomeAssistant, mock_site, danish_time) -> None:
    """Unknown postal codes are reported on the field."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {**FILTERS, CONF_LOCATIONS: "9400, 1234"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_LOCATIONS: "invalid_location"}
    assert result["description_placeholders"] == {"unknown": "1234"}

    result = await hass.config_entries.flow.async_configure(
        flow_id, {**FILTERS, CONF_LOCATIONS: "9400"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_flow_all_of_denmark(hass: HomeAssistant, mock_site, danish_time) -> None:
    """The default area covers all of Denmark, sent as its five regions."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {**FILTERS, CONF_AREA: AREA_ALL}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "KultuNaut Hele Danmark"
    event_calls = [c for c in mock_site.mock_calls if str(c[1]).startswith(EVENT_LIST_URL)]
    assert event_calls[0][1].query["Area"] == (
        "Region Hovedstaden|Region Sjælland|Region Syddanmark|Region Midtjylland|Region Nordjylland"
    )


async def test_flow_cannot_connect(hass: HomeAssistant, aioclient_mock, danish_time) -> None:
    """Connection errors are shown and can be recovered from."""
    aioclient_mock.get(EVENT_LIST_URL, status=500)
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, FILTERS)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_flow_already_configured(hass: HomeAssistant, mock_site, danish_time) -> None:
    """The same filter combination can only be added once."""
    MockConfigEntry(domain=DOMAIN, unique_id="aalborg-storkommune_", data={}).add_to_hass(hass)
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, FILTERS)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant, mock_site, danish_time) -> None:
    """Options can change the filters, including postal codes."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**FILTERS, CONF_LOCATIONS: []},
        title="KultuNaut Aalborg kommune",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**FILTERS, CONF_LOCATIONS: "Atlantis"}
    )
    assert result["errors"] == {CONF_LOCATIONS: "invalid_location"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**FILTERS, CONF_LOCATIONS: "9000", CONF_DAYS_AHEAD: 14}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_LOCATIONS] == ["Aalborg"]
    assert entry.options[CONF_DAYS_AHEAD] == 14
    await hass.async_block_till_done()
    assert entry.runtime_data.locations == ["Aalborg"]
