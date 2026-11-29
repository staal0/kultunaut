"""Tests for the HTML/date parser (no Home Assistant needed)."""

from __future__ import annotations

from datetime import date, datetime
import importlib.util
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"

# Import parser.py directly so the package __init__ (which needs HA) is skipped.
_spec = importlib.util.spec_from_file_location(
    "ligehernu_parser", ROOT / "custom_components/ligehernu/parser.py"
)
parser = importlib.util.module_from_spec(_spec)
sys.modules["ligehernu_parser"] = parser
_spec.loader.exec_module(parser)

TZ = ZoneInfo("Europe/Copenhagen")
TODAY = date(2026, 11, 29)


def dt(*args: int) -> datetime:
    return datetime(*args, tzinfo=TZ)


@pytest.mark.parametrize(
    ("text", "start", "end", "all_day"),
    [
        ("Søn. 29. nov. 2026", date(2026, 11, 29), date(2026, 11, 30), True),
        (
            "Søn. 29. nov. 2026 kl. 09.30-10.30",
            dt(2026, 11, 29, 9, 30),
            dt(2026, 11, 29, 10, 30),
            False,
        ),
        ("Søn. 29. nov. 2026 kl. 19", dt(2026, 11, 29, 19), dt(2026, 11, 29, 20), False),
        ("Søn. 29. nov. 2026 kl. 10:30", dt(2026, 11, 29, 10, 30), dt(2026, 11, 29, 11, 30), False),
        ("Fre. 4. dec. 2026 Kl. 11:00 - 16:00", dt(2026, 12, 4, 11), dt(2026, 12, 4, 16), False),
        ("Søn. 29. nov. 2026 kl. 14 & 16.30", dt(2026, 11, 29, 14), dt(2026, 11, 29, 15), False),
        (
            "Søn. 29. nov. 2026 kl. 10.40, 15.30, 18.10 & 19.30",
            dt(2026, 11, 29, 10, 40),
            dt(2026, 11, 29, 11, 40),
            False,
        ),
        ("Lør. 5. dec. 2026 kl. 22-02", dt(2026, 12, 5, 22), dt(2026, 12, 6, 2), False),
        # Multi-day runs become all-day spans.
        ("Tir. 1. til ons. 23. dec. 2026 kl. 10-15", date(2026, 12, 1), date(2026, 12, 24), True),
        ("Lør. 28. og søn. 29. nov. 2026 kl. 11-16", date(2026, 11, 28), date(2026, 11, 30), True),
        (
            "Lør. 28. nov. til søn. 13. dec. 2026 kl. 10:30",
            date(2026, 11, 28),
            date(2026, 12, 14),
            True,
        ),
        ("Man. 28. dec. 2026 til søn. 3. jan. 2027", date(2026, 12, 28), date(2027, 1, 4), True),
        ("Man. 28. dec. til søn. 3. jan. 2027", date(2026, 12, 28), date(2027, 1, 4), True),
        (
            "Søn. 25. okt. til ons. 30. dec. 2026 11:00 - 16.00 Fernisering : Søndag d. 25. 10. 26 kl. 13.00",
            date(2026, 10, 25),
            date(2026, 12, 31),
            True,
        ),
        # LigeHer.nu's own template omits the year.
        ("29. Nov kl. 10-12.30", dt(2026, 11, 29, 10), dt(2026, 11, 29, 12, 30), False),
        ("3. jan.", date(2027, 1, 3), date(2027, 1, 4), True),
    ],
)
def test_parse_when(text, start, end, all_day) -> None:
    when = parser.parse_when(text, TZ, TODAY)
    assert when is not None
    assert (when.start, when.end, when.all_day) == (start, end, all_day)


@pytest.mark.parametrize("text", ["", "Hver dag", "kl. 10-12", "31. feb. 2026"])
def test_parse_when_invalid(text) -> None:
    assert parser.parse_when(text, TZ, TODAY) is None


def test_all_collected_date_strings_parse() -> None:
    lines = (FIXTURES / "date_strings.txt").read_text(encoding="utf-8").splitlines()
    failures = [s for s in lines if s.strip() and parser.parse_when(s, TZ, TODAY) is None]
    assert failures == []


def test_parse_event_list() -> None:
    page = (FIXTURES / "kultunaut_arrlist.html").read_text(encoding="iso-8859-1")
    result = parser.parse_event_list(page, TZ, TODAY)
    assert result.item_count == 12
    assert len(result.events) == 12
    event = next(e for e in result.events if e.uid == "20567176")
    assert event.title == "Ocr - holdtræning Indendørs"
    assert event.location == "Thorøs Gym"
    assert event.genre == "Andet motionstilbud, Børn"
    assert event.start == dt(2026, 11, 29, 8, 45)
    assert event.end == dt(2026, 11, 29, 10)
    assert event.url.endswith("ArrNr=20567176")
    assert event.image and event.image.startswith("https://")
    assert event.description.startswith("Sjov og anderledes træning")


def test_parse_event_list_empty() -> None:
    result = parser.parse_event_list("<html><body>Ingen resultater</body></html>", TZ)
    assert result.item_count == 0
    assert result.events == []


def test_parse_article_list() -> None:
    page = (FIXTURES / "ligehernu_events.html").read_text(encoding="utf-8")
    articles = parser.parse_article_list(page)
    assert len(articles) == 15
    assert len({a.uid for a in articles}) == 15
    first = articles[0]
    assert first.uid == "6266756"
    assert first.title == "Orange march satte fokus på vold mod kvinder"
    assert first.url == (
        "https://ligeher.nu/aalborg/nyheder/events/"
        "orange-march-satte-fokus-paa-vold-mod-kvinder/6266756"
    )
    assert first.tag == "Events"
    assert first.summary.startswith("Orange Dage blev onsdag")
    assert "&amp;" not in first.image
