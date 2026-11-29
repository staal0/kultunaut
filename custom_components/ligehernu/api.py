"""HTTP client for LigeHer.nu and the KultuNaut calendar behind it."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta, tzinfo
import logging

import aiohttp

from .const import (
    BASE_EVENT_PARAMS,
    EVENT_LIST_URL,
    GENRES,
    LIGEHERNU_URL,
    MAX_PAGES,
    NEWS_URL,
)
from .parser import Article, Event, parse_article_list, parse_event_list

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=30)
PAGE_DELAY = 0.2  # seconds between paginated requests


class LigeHerNuError(Exception):
    """Raised when LigeHer.nu or KultuNaut cannot be reached or parsed."""


class LigeHerNuClient:
    """Fetch events and event news for one region/area."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        region: str,
        area: str,
        genres: list[str],
        tz: tzinfo,
        locations: list[str] | None = None,
    ) -> None:
        """Initialise the client.

        ``locations`` are KultuNaut postal-town names; when given they replace
        the municipality ``area`` filter.
        """
        self._session = session
        self.region = region
        self.area = area
        self.genres = genres
        self.tz = tz
        self.locations = locations or []

    @property
    def area_param(self) -> str:
        """Value for KultuNaut's ``Area`` parameter."""
        if self.locations:
            return "|".join(f"{town}-postby" for town in self.locations)
        return self.area

    async def _get(self, url: str, params: dict[str, str] | None, encoding: str) -> str:
        try:
            async with self._session.get(url, params=params, timeout=TIMEOUT) as resp:
                resp.raise_for_status()
                raw = await resp.read()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise LigeHerNuError(f"Error fetching {url}: {err}") from err
        return raw.decode(encoding, errors="replace")

    def _event_params(self, today: date, days_ahead: int) -> dict[str, str]:
        params = {
            **BASE_EVENT_PARAMS,
            "Area": self.area_param,
            "ArrStartdato": today.strftime("%d/%m %Y"),
            "ArrSlutdato": (today + timedelta(days=days_ahead)).strftime("%d/%m %Y"),
        }
        if self.genres:
            params["Genre"] = "|".join(GENRES[g] for g in self.genres if g in GENRES)
        return params

    async def async_get_events(self, today: date, days_ahead: int, max_events: int) -> list[Event]:
        """Fetch upcoming events, following pagination up to ``max_events``."""
        params = self._event_params(today, days_ahead)
        events: dict[str, Event] = {}
        start_nr = 1
        for _ in range(MAX_PAGES):
            page_html = await self._get(
                EVENT_LIST_URL, {**params, "startnr": str(start_nr)}, "iso-8859-1"
            )
            page = parse_event_list(page_html, self.tz, today)
            if page.item_count == 0:
                break
            new = 0
            for event in page.events:
                if event.uid not in events:
                    events[event.uid] = event
                    new += 1
            if new == 0 or len(events) >= max_events:
                break
            start_nr += page.item_count
            await asyncio.sleep(PAGE_DELAY)  # be polite to the server
        if not events and start_nr == 1:
            _LOGGER.debug("No events returned for %s", params)
        return sorted(events.values(), key=_sort_key)[:max_events]

    async def async_get_articles(self) -> list[Article]:
        """Fetch the latest articles from the region's events news section."""
        page_html = await self._get(NEWS_URL.format(region=self.region), None, "utf-8")
        return parse_article_list(page_html, LIGEHERNU_URL)


def _sort_key(event: Event) -> tuple[str, str]:
    return (event.start.isoformat()[:16], event.title)
