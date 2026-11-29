"""HTML and date parsing for LigeHer.nu / KultuNaut pages.

This module is deliberately free of Home Assistant imports so it can be
unit tested on its own.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, tzinfo
import html
import re

MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "maj": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "okt": 10,
    "nov": 11,
    "dec": 12,
}

DEFAULT_DURATION = timedelta(hours=1)

_DATE_TOKEN = re.compile(
    r"(?<!\d)(\d{1,2})\.\s*"
    r"(?:(jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)[a-zæøå]*\.?)?\s*"
    r"(\d{4})?",
    re.IGNORECASE,
)
_YEAR = re.compile(r"\b(20\d{2})\b")
_KL = re.compile(r"\bkl\b\.?", re.IGNORECASE)
_TIME_HINT = re.compile(r"\bkl\b|\d[.:]\d{2}", re.IGNORECASE)
_TIME_RANGE = re.compile(
    r"^\s*(?:kl\.?\s*)?(\d{1,2})(?:[.:](\d{2}))?"
    r"(?:\s*-\s*(\d{1,2})(?:[.:](\d{2}))?)?",
    re.IGNORECASE,
)
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


@dataclass(slots=True)
class ParsedWhen:
    """Start and end of an event as parsed from KultuNaut's date text."""

    start: date | datetime
    end: date | datetime
    all_day: bool


@dataclass(slots=True)
class Event:
    """A calendar event from KultuNaut."""

    uid: str
    title: str
    url: str
    when_text: str
    start: date | datetime
    end: date | datetime
    all_day: bool
    location: str | None = None
    genre: str | None = None
    description: str | None = None
    image: str | None = None

    def as_dict(self) -> dict:
        """Serialisable representation for attributes and bus events."""
        return {
            "id": self.uid,
            "title": self.title,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "all_day": self.all_day,
            "when": self.when_text,
            "location": self.location,
            "genre": self.genre,
            "description": self.description,
            "url": self.url,
            "image": self.image,
        }


@dataclass(slots=True)
class Article:
    """A news article teaser from the LigeHer.nu events section."""

    uid: str
    title: str
    url: str
    summary: str | None = None
    image: str | None = None
    tag: str | None = None

    def as_dict(self) -> dict:
        """Serialisable representation for attributes and bus events."""
        return {
            "id": self.uid,
            "title": self.title,
            "url": self.url,
            "summary": self.summary,
            "image": self.image,
            "tag": self.tag,
        }


@dataclass(slots=True)
class EventPage:
    """One page of KultuNaut results."""

    events: list[Event] = field(default_factory=list)
    item_count: int = 0


def clean_text(value: str | None) -> str | None:
    """Strip tags, unescape entities and collapse whitespace."""
    if value is None:
        return None
    text = _WS.sub(" ", html.unescape(_TAG.sub(" ", value))).strip()
    return text or None


def _parse_time(match_h: str | None, match_m: str | None) -> time | None:
    if match_h is None:
        return None
    hour = int(match_h)
    minute = int(match_m) if match_m else 0
    if hour == 24 and minute == 0:
        return time(23, 59)
    if hour > 23 or minute > 59:
        return None
    return time(hour, minute)


def parse_when(text: str, tz: tzinfo, today: date | None = None) -> ParsedWhen | None:
    """Parse KultuNaut date text such as.

    - ``Søn. 29. nov. 2026``
    - ``Søn. 29. nov. 2026 kl. 09.30-10.30``
    - ``Tir. 1. til ons. 23. dec. 2026 kl. 10-15``
    - ``Lør. 28. nov. til søn. 13. dec. 2026 kl. 10:30``
    - ``Søn. 25. okt. til ons. 30. dec. 2026 11:00 - 16.00 Fernisering ...``

    Multi-day ranges become one event from the first day's start time to the
    last day's end time. When several showings are listed (``kl. 14 & 16.30``)
    the first one is used.
    """
    text = _WS.sub(" ", text).strip()
    if not text:
        return None

    # The date part ends at the last year printed before any time info
    # ("28. dec. 2026 til søn. 3. jan. 2027 kl. 10"); the rest is time info.
    year_matches = list(_YEAR.finditer(text))
    if year_matches:
        date_end = year_matches[0].end()
        for match in year_matches[1:]:
            if _TIME_HINT.search(text[date_end : match.start()]):
                break
            date_end = match.end()
        date_part = text[:date_end]
        rest = text[date_end:]
    else:
        kl = _KL.search(text)
        date_part = text[: kl.start()] if kl else text
        rest = text[kl.start() :] if kl else ""

    tokens = [
        (int(d), MONTHS[m.lower()[:3]] if m else None, int(y) if y else None)
        for d, m, y in _DATE_TOKEN.findall(date_part)
    ]
    if not tokens:
        return None

    end_day, end_month, end_year = tokens[-1]
    if end_month is None:
        return None
    today = today or datetime.now(tz).date()
    if end_year is None:
        # No year printed: pick the nearest occurrence that is not long past.
        end_year = today.year
        try:
            if date(end_year, end_month, end_day) < today - timedelta(days=60):
                end_year += 1
        except ValueError:
            return None

    start_day, start_month, start_year = tokens[0]
    start_month = start_month or end_month
    start_year = start_year or end_year
    try:
        end_date = date(end_year, end_month, end_day)
        start_date = date(start_year, start_month, start_day)
    except ValueError:
        return None
    if start_date > end_date:
        try:
            start_date = start_date.replace(year=start_date.year - 1)
        except ValueError:
            return None

    time_match = _TIME_RANGE.match(rest) if rest.strip() else None
    start_time = end_time = None
    if time_match:
        start_time = _parse_time(time_match.group(1), time_match.group(2))
        end_time = _parse_time(time_match.group(3), time_match.group(4))

    if start_time is None or start_date != end_date:
        # No time given, or a multi-day run (exhibitions, markets) where the
        # time is daily opening hours: model as an all-day span.
        return ParsedWhen(start_date, end_date + timedelta(days=1), all_day=True)

    start = datetime.combine(start_date, start_time, tzinfo=tz)
    if end_time is not None:
        end = datetime.combine(end_date, end_time, tzinfo=tz)
        if end <= start:
            # e.g. "kl. 22-02": ends after midnight.
            end += timedelta(days=1)
    else:
        end = datetime.combine(end_date, start_time, tzinfo=tz) + DEFAULT_DURATION
    return ParsedWhen(start, end, all_day=False)


_EVENT_SPLIT = re.compile(r'<div data-arrnr="(\d+)"')
_HREF = re.compile(r'<a href="([^"]+)"')
_IMG = re.compile(r'<img[^>]*\ssrc="([^"]+)"')
_GENRE = re.compile(r'class="genre_cat[^"]*">(.*?)</span>', re.S)
_TITLE = re.compile(r"<h3>(.*?)</h3>", re.S)
_DESC = re.compile(r'class="arr-description">\s*<span>(.*?)</span>', re.S)
_TIME_EL = re.compile(r"<time>(.*?)</time>", re.S)
_LOCATION = re.compile(r"<b[^>]*>(.*?)</b>", re.S)


def parse_event_list(page: str, tz: tzinfo, today: date | None = None) -> EventPage:
    """Parse a KultuNaut ``arrlist`` page (type-nynaut template)."""
    result = EventPage()
    parts = _EVENT_SPLIT.split(page)
    # parts = [prefix, id1, block1, id2, block2, ...]
    for uid, block in zip(parts[1::2], parts[2::2], strict=False):
        result.item_count += 1
        title = clean_text(m.group(1)) if (m := _TITLE.search(block)) else None
        time_el = _TIME_EL.search(block)
        if not title or not time_el:
            continue
        time_html = time_el.group(1)
        loc_match = _LOCATION.search(time_html)
        location = clean_text(loc_match.group(1)) if loc_match else None
        when_html = time_html[: loc_match.start()] if loc_match else time_html
        when_text = (clean_text(when_html) or "").rstrip(", ").strip()
        when = parse_when(when_text, tz, today)
        if when is None:
            continue

        href = _HREF.search(block)
        img = _IMG.search(block)
        genre = _GENRE.search(block)
        desc = _DESC.search(block)
        result.events.append(
            Event(
                uid=uid,
                title=title,
                url=html.unescape(href.group(1))
                if href
                else f"https://www.kultunaut.dk/perl/arrmore/type-nynaut?ArrNr={uid}",
                when_text=when_text,
                start=when.start,
                end=when.end,
                all_day=when.all_day,
                location=location,
                genre=clean_text(genre.group(1)) if genre else None,
                description=clean_text(desc.group(1)) if desc else None,
                image=html.unescape(img.group(1)) if img else None,
            )
        )
    return result


_ARTICLE = re.compile(r'<article class="teaser[^"]*".*?</article>', re.S)
_ARTICLE_HREF = re.compile(r'<a href="([^"]+)"[^>]*itemprop="url"')
_ARTICLE_ID = re.compile(r'data-article-id="(\d+)"')
_ARTICLE_TITLE = re.compile(r'class="teaser__title"[^>]*>(.*?)</h\d>', re.S)
_ARTICLE_TAG = re.compile(r'class="teaser__tag"[^>]*>(.*?)</span>', re.S)
_ARTICLE_IMG = re.compile(r'<img class="teaser__image[^"]*" src="([^"]+)"[^>]*?alt="([^"]*)"')


def parse_article_list(page: str, base_url: str = "https://ligeher.nu") -> list[Article]:
    """Parse news teasers from a LigeHer.nu section page."""
    articles: list[Article] = []
    seen: set[str] = set()
    for match in _ARTICLE.finditer(page):
        block = match.group(0)
        href = _ARTICLE_HREF.search(block)
        title = _ARTICLE_TITLE.search(block)
        if not href or not title:
            continue
        url = html.unescape(href.group(1))
        if url.startswith("/"):
            url = base_url.rstrip("/") + url
        id_match = _ARTICLE_ID.search(block)
        uid = id_match.group(1) if id_match else url.rstrip("/").rsplit("/", 1)[-1]
        if uid in seen:
            continue
        seen.add(uid)
        img = _ARTICLE_IMG.search(block)
        tag = _ARTICLE_TAG.search(block)
        articles.append(
            Article(
                uid=uid,
                title=clean_text(title.group(1)) or "",
                url=url,
                summary=clean_text(img.group(2)) if img else None,
                image=html.unescape(img.group(1)) if img else None,
                tag=clean_text(tag.group(1)) if tag else None,
            )
        )
    return articles
