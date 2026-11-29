"""Fixtures for Home Assistant integration tests."""

from __future__ import annotations

from pathlib import Path

from homeassistant.core import HomeAssistant
import pytest

from custom_components.kultunaut.const import EVENT_LIST_URL

FIXTURES = Path(__file__).parent.parent / "fixtures"
# 08:00 Copenhagen time on the day the fixtures were captured.
FROZEN_NOW = "2026-11-29T07:00:00+00:00"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Allow loading custom_components in every test."""
    return


@pytest.fixture(autouse=True)
def no_page_delay(monkeypatch):
    """Skip the delay between pages (a frozen clock would never advance it)."""
    monkeypatch.setattr("custom_components.kultunaut.api.PAGE_DELAY", 0)


@pytest.fixture
async def danish_time(hass: HomeAssistant, freezer):
    """Run tests in Danish time, frozen to when the fixtures were captured."""
    freezer.move_to(FROZEN_NOW)
    await hass.config.async_set_time_zone("Europe/Copenhagen")


@pytest.fixture
def event_list_html() -> bytes:
    """A KultuNaut arrlist page (ISO-8859-1, as served)."""
    return (FIXTURES / "kultunaut_arrlist.html").read_bytes()


@pytest.fixture
def mock_site(aioclient_mock, event_list_html):
    """Serve the event list from fixtures."""
    aioclient_mock.get(EVENT_LIST_URL, content=event_list_html)
    return aioclient_mock
