"""Constants for the KultuNaut Events integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "kultunaut"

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

EVENT_LIST_URL: Final = "https://www.kultunaut.dk/perl/arrlist/type-nynaut"

# Default quality filters, as used by KultuNaut's partner calendars.
BASE_EVENT_PARAMS: Final = {"Rating": "5", "RemoveType": "sogndk_arr3"}

EVENT_NEW_EVENT: Final = f"{DOMAIN}_new_event"

# Sentinel area for all of Denmark. KultuNaut has no single value for it (an
# empty filter also includes Sweden, Germany and Greenland), so it is sent as
# the five regions.
AREA_ALL: Final = "Danmark"
DENMARK_REGIONS: Final = (
    "Region Hovedstaden",
    "Region Sjælland",
    "Region Syddanmark",
    "Region Midtjylland",
    "Region Nordjylland",
)

# KultuNaut areas (value -> label), in KultuNaut's own order:
# region, then sub-region, then municipality.
AREAS: Final[dict[str, str]] = {
    AREA_ALL: "Hele Danmark",
    "Region Hovedstaden": "Region Hovedstaden",
    "Storkøbenhavn": "Storkøbenhavn",
    "Kbh. og Frederiksberg": "Kbh. og Frederiksberg",
    "Frederiksberg-storkommune": "Frederiksberg kommune",
    "Albertslund-storkommune": "Albertslund kommune",
    "Ballerup-storkommune": "Ballerup kommune",
    "Brøndby-storkommune": "Brøndby kommune",
    "Dragør-storkommune": "Dragør kommune",
    "Gentofte-storkommune": "Gentofte kommune",
    "Gladsaxe-storkommune": "Gladsaxe kommune",
    "Glostrup-storkommune": "Glostrup kommune",
    "Herlev-storkommune": "Herlev kommune",
    "Hvidovre-storkommune": "Hvidovre kommune",
    "Høje-Taastrup-storkommune": "Høje-Taastrup kommune",
    "Ishøj-storkommune": "Ishøj kommune",
    "Lyngby-Taarbæk-storkommune": "Lyngby-Taarbæk kommune",
    "Rødovre-storkommune": "Rødovre kommune",
    "Tårnby-storkommune": "Tårnby kommune",
    "Vallensbæk-storkommune": "Vallensbæk kommune",
    "Bornholm-storkommune": "Bornholm kommune",
    "Nordsjælland": "Nordsjælland",
    "Allerød-storkommune": "Allerød kommune",
    "Egedal-storkommune": "Egedal kommune",
    "Fredensborg-storkommune": "Fredensborg kommune",
    "Frederikssund-storkommune": "Frederikssund kommune",
    "Halsnæs-storkommune": "Halsnæs kommune",
    "Furesø-storkommune": "Furesø kommune",
    "Gribskov-storkommune": "Gribskov kommune",
    "Helsingør-storkommune": "Helsingør kommune",
    "Hillerød-storkommune": "Hillerød kommune",
    "Hørsholm-storkommune": "Hørsholm kommune",
    "Rudersdal-storkommune": "Rudersdal kommune",
    "Region Sjælland": "Region Sjælland",
    "Køge/Roskilde": "Køge/Roskilde",
    "Greve-storkommune": "Greve kommune",
    "Køge-storkommune": "Køge kommune",
    "Lejre-storkommune": "Lejre kommune",
    "Roskilde-storkommune": "Roskilde kommune",
    "Solrød-storkommune": "Solrød kommune",
    "Nordvestsjælland": "Nordvestsjælland",
    "Odsherred-storkommune": "Odsherred kommune",
    "Holbæk-storkommune": "Holbæk kommune",
    "Kalundborg-storkommune": "Kalundborg kommune",
    "Slagelse-storkommune": "Slagelse kommune",
    "Sorø-storkommune": "Sorø kommune",
    "Sydsjælland": "Sydsjælland",
    "Faxe-storkommune": "Faxe kommune",
    "Næstved-storkommune": "Næstved kommune",
    "Ringsted-storkommune": "Ringsted kommune",
    "Stevns-storkommune": "Stevns kommune",
    "Vordingborg-storkommune": "Vordingborg kommune",
    "Lolland/Falster": "Lolland/Falster",
    "Guldborgsund-storkommune": "Guldborgsund kommune",
    "Lolland-storkommune": "Lolland kommune",
    "Region Syddanmark": "Region Syddanmark",
    "Fyn": "Fyn",
    "Assens-storkommune": "Assens kommune",
    "Faaborg-Midtfyn-storkommune": "Faaborg-Midtfyn kommune",
    "Kerteminde-storkommune": "Kerteminde kommune",
    "Langeland-storkommune": "Langeland kommune",
    "Middelfart-storkommune": "Middelfart kommune",
    "Nordfyn-storkommune": "Nordfyn kommune",
    "Nyborg-storkommune": "Nyborg kommune",
    "Odense-storkommune": "Odense kommune",
    "Svendborg-storkommune": "Svendborg kommune",
    "Ærø-storkommune": "Ærø kommune",
    "Sydlige jylland": "Sydlige Jylland",
    "Aabenraa-storkommune": "Aabenraa kommune",
    "Billund-storkommune": "Billund kommune",
    "Esbjerg-storkommune": "Esbjerg kommune",
    "Fanø-storkommune": "Fanø kommune",
    "Fredericia-storkommune": "Fredericia kommune",
    "Haderslev-storkommune": "Haderslev kommune",
    "Kolding-storkommune": "Kolding kommune",
    "Sønderborg-storkommune": "Sønderborg kommune",
    "Tønder-storkommune": "Tønder kommune",
    "Varde-storkommune": "Varde kommune",
    "Vejen-storkommune": "Vejen kommune",
    "Vejle-storkommune": "Vejle kommune",
    "Region Midtjylland": "Region Midtjylland",
    "Østjylland": "Østjylland",
    "Favrskov-storkommune": "Favrskov kommune",
    "Hedensted-storkommune": "Hedensted kommune",
    "Horsens-storkommune": "Horsens kommune",
    "Norddjurs-storkommune": "Norddjurs kommune",
    "Odder-storkommune": "Odder kommune",
    "Randers-storkommune": "Randers kommune",
    "Samsø-storkommune": "Samsø kommune",
    "Silkeborg-storkommune": "Silkeborg kommune",
    "Skanderborg-storkommune": "Skanderborg kommune",
    "Syddjurs-storkommune": "Syddjurs kommune",
    "Aarhus-storkommune": "Aarhus kommune",
    "Midtvestjylland": "Midtvestjylland",
    "Herning-storkommune": "Herning kommune",
    "Holstebro-storkommune": "Holstebro kommune",
    "Ikast-Brande-storkommune": "Ikast-Brande kommune",
    "Lemvig-storkommune": "Lemvig kommune",
    "Ringkøbing-Skjern-storkommune": "Ringkøbing-Skjern kommune",
    "Skive-storkommune": "Skive kommune",
    "Struer-storkommune": "Struer kommune",
    "Viborg-storkommune": "Viborg kommune",
    "Region Nordjylland": "Region Nordjylland",
    "Læsø-storkommune": "Læsø kommune",
    "Nordjylland": "Nordjylland",
    "Aalborg-storkommune": "Aalborg kommune",
    "Brønderslev-storkommune": "Brønderslev kommune",
    "Frederikshavn-storkommune": "Frederikshavn kommune",
    "Hjørring-storkommune": "Hjørring kommune",
    "Mariagerfjord-storkommune": "Mariagerfjord kommune",
    "Rebild-storkommune": "Rebild kommune",
    "Vesthimmerland-storkommune": "Vesthimmerland kommune",
    "Nordvestjylland": "Nordvestjylland",
    "Jammerbugt-storkommune": "Jammerbugt kommune",
    "Morsø-storkommune": "Morsø kommune",
    "Thisted-storkommune": "Thisted kommune",
}

# Genre filters (key -> KultuNaut value).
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
