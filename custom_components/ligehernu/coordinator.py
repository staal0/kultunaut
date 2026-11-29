"""Data update coordinator for LigeHer.nu Events."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import LigeHerNuClient, LigeHerNuError
from .const import (
    CONF_AREA,
    CONF_DAYS_AHEAD,
    CONF_GENRES,
    CONF_LOCATIONS,
    CONF_MAX_EVENTS,
    CONF_REGION,
    DEFAULT_DAYS_AHEAD,
    DEFAULT_MAX_EVENTS,
    DOMAIN,
    EVENT_NEW_ARTICLE,
    EVENT_NEW_EVENT,
    REGIONS,
    TIME_ZONE,
    UPDATE_INTERVAL,
)
from .parser import Article, Event

_LOGGER = logging.getLogger(__name__)

type LigeHerNuConfigEntry = ConfigEntry[LigeHerNuCoordinator]


@dataclass(slots=True)
class LigeHerNuData:
    """Data returned by the coordinator."""

    events: list[Event] = field(default_factory=list)
    articles: list[Article] = field(default_factory=list)


def entry_option(entry: ConfigEntry, key: str, default=None):
    """Read a setting from options, falling back to entry data."""
    return entry.options.get(key, entry.data.get(key, default))


class LigeHerNuCoordinator(DataUpdateCoordinator[LigeHerNuData]):
    """Poll LigeHer.nu for events and event news."""

    config_entry: LigeHerNuConfigEntry

    def __init__(self, hass: HomeAssistant, entry: LigeHerNuConfigEntry) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.region: str = entry.data[CONF_REGION]
        self.area: str = entry_option(entry, CONF_AREA, REGIONS[self.region])
        self.genres: list[str] = entry_option(entry, CONF_GENRES, [])
        self.locations: list[str] = entry_option(entry, CONF_LOCATIONS, [])
        self.days_ahead = int(entry_option(entry, CONF_DAYS_AHEAD, DEFAULT_DAYS_AHEAD))
        self.max_events = int(entry_option(entry, CONF_MAX_EVENTS, DEFAULT_MAX_EVENTS))
        self.tz = dt_util.get_default_time_zone()
        self.client: LigeHerNuClient | None = None
        self._known_events: set[str] | None = None
        self._known_articles: set[str] | None = None

    async def _async_setup(self) -> None:
        """Load the Danish time zone without blocking the event loop."""
        self.tz = await dt_util.async_get_time_zone(TIME_ZONE) or self.tz
        self.client = LigeHerNuClient(
            async_get_clientsession(self.hass),
            self.region,
            self.area,
            self.genres,
            self.tz,
            self.locations,
        )

    async def _async_update_data(self) -> LigeHerNuData:
        assert self.client is not None
        today = dt_util.now(self.tz).date()
        try:
            events = await self.client.async_get_events(today, self.days_ahead, self.max_events)
        except LigeHerNuError as err:
            raise UpdateFailed(f"Could not fetch events: {err}") from err

        try:
            articles = await self.client.async_get_articles()
        except LigeHerNuError as err:
            # News is secondary; keep the previous articles rather than failing.
            _LOGGER.warning("Could not fetch LigeHer.nu articles: %s", err)
            articles = self.data.articles if self.data else []

        self._fire_new(events, articles)
        return LigeHerNuData(events=events, articles=articles)

    def _fire_new(self, events: list[Event], articles: list[Article]) -> None:
        """Fire bus events for items not seen before (skipped on first load)."""
        base = {
            "config_entry_id": self.config_entry.entry_id,
            "region": self.region,
            "area": self.area,
            "locations": self.locations,
        }
        event_ids = {e.uid for e in events}
        if self._known_events is not None:
            for event in events:
                if event.uid not in self._known_events:
                    self.hass.bus.async_fire(EVENT_NEW_EVENT, {**base, **event.as_dict()})
            self._known_events |= event_ids
        else:
            self._known_events = event_ids

        article_ids = {a.uid for a in articles}
        if self._known_articles is not None:
            for article in articles:
                if article.uid not in self._known_articles:
                    self.hass.bus.async_fire(EVENT_NEW_ARTICLE, {**base, **article.as_dict()})
            self._known_articles |= article_ids
        else:
            self._known_articles = article_ids

    def as_datetime(self, value: date | datetime) -> datetime:
        """Convert an all-day date to midnight local time."""
        if isinstance(value, datetime):
            return value
        return datetime.combine(value, time.min, tzinfo=self.tz)
