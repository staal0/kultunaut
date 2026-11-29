"""Constants for the LigeHer.nu Events integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "ligehernu"

CONF_REGION: Final = "region"
CONF_AREA: Final = "area"
CONF_GENRES: Final = "genres"
CONF_LOCATIONS: Final = "locations"
CONF_DAYS_AHEAD: Final = "days_ahead"
CONF_MAX_EVENTS: Final = "max_events"

DEFAULT_DAYS_AHEAD: Final = 7
DEFAULT_MAX_EVENTS: Final = 100
MAX_PAGES: Final = 40

UPDATE_INTERVAL: Final = timedelta(hours=1)
TIME_ZONE: Final = "Europe/Copenhagen"

LIGEHERNU_URL: Final = "https://ligeher.nu"
NEWS_URL: Final = LIGEHERNU_URL + "/{region}/nyheder/events"
CALENDAR_URL: Final = "https://{region}-events.ligeher.nu"
EVENT_LIST_URL: Final = "https://www.kultunaut.dk/perl/arrlist/type-nynaut"

# Filters LigeHer.nu applies to its own calendar pages.
BASE_EVENT_PARAMS: Final = {"Rating": "5", "RemoveType": "sogndk_arr3"}

EVENT_NEW_EVENT: Final = f"{DOMAIN}_new_event"
EVENT_NEW_ARTICLE: Final = f"{DOMAIN}_new_article"

# LigeHer.nu local sites -> default KultuNaut area used by that site's calendar.
REGIONS: Final[dict[str, str]] = {
    "aalborg": "Aalborg-storkommune",
    "broenderslev": "Brønderslev-storkommune",
    "frederikshavn": "Frederikshavn-storkommune",
    "himmerland": "Vesthimmerland-storkommune",
    "hjoerring": "Hjørring-storkommune",
    "jammerbugt": "Jammerbugt-storkommune",
    "mariagerfjord": "Mariagerfjord-storkommune",
    "thy-mors": "Morsø-storkommune",
}

REGION_NAMES: Final[dict[str, str]] = {
    "aalborg": "Aalborg",
    "broenderslev": "Brønderslev",
    "frederikshavn": "Frederikshavn",
    "himmerland": "Himmerland",
    "hjoerring": "Hjørring",
    "jammerbugt": "Jammerbugt",
    "mariagerfjord": "Mariagerfjord",
    "thy-mors": "Thy-Mors",
}

AREAS: Final[dict[str, str]] = {
    "Nordjylland": "Hele Nordjylland",
    "Aalborg-storkommune": "Aalborg",
    "Hjørring-storkommune": "Hjørring",
    "Frederikshavn-storkommune": "Frederikshavn",
    "Brønderslev-storkommune": "Brønderslev",
    "Jammerbugt-storkommune": "Jammerbugt",
    "Thisted-storkommune": "Thisted",
    "Morsø-storkommune": "Morsø",
    "Rebild-storkommune": "Rebild",
    "Mariagerfjord-storkommune": "Mariagerfjord",
    "Vesthimmerland-storkommune": "Vesthimmerland",
}

# Genre filters as offered on the LigeHer.nu calendar (key -> KultuNaut value).
GENRES: Final[dict[str, str]] = {
    "musik": "Musik",
    "teater": "Teater",
    "udstilling": "Udstilling",
    "motion": "Motion",
    "sport": "Sportsturnering",
    "boern": "Børn",
    "natur": "I naturen",
    "gudstjeneste": "Gudstjeneste",
    "film": "Film",
    "diverse": (
        "Online event|Online gudstjeneste|Webinar|Andet|Auktioner|Ekskursion|"
        "Foredrag|Lyrik/Oplæsning|Åbent hus/Cafémøde|Undervisning|"
        "Konference/Seminar|Banko|Workshop|Loppemarked/Genbrug|"
        "Byfest/Torvedag/Festival|Shopping|Gastronomi"
    ),
}
