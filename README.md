# KultuNaut Events for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/staal0/kultunaut/actions/workflows/validate.yml/badge.svg)](https://github.com/staal0/kultunaut/actions/workflows/validate.yml)

Track cultural events from [KultuNaut](https://www.kultunaut.dk) in Home Assistant: concerts, theatre, markets, exhibitions, children's events and more from all over Denmark, filtered by region, municipality, postal code, town and genre.

## Features

- A **calendar entity** with upcoming events, including times, venue, genre, description and a link.
- **Sensors** for the next event and the number of upcoming events.
- **Filters** for all of Denmark, a region or a municipality, **postal codes or towns** (e.g. `2100, 8000` or `Svendborg, Ribe`) and genres (music, theatre, children, …).
- A **bus event** (`kultunaut_new_event`) for building automations and notifications.
- Configured from the UI, in English and Danish.

## Installation

### HACS (recommended)

1. In HACS, open the menu (⋮) → **Custom repositories**.
2. Add `https://github.com/staal0/kultunaut` with category **Integration**.
3. Search for **KultuNaut Events**, install it, and restart Home Assistant.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=staal0&repository=kultunaut&category=integration)

### Manual

Copy `custom_components/kultunaut` into your Home Assistant `config/custom_components/` folder and restart.

## Configuration

**Settings → Devices & services → Add integration → KultuNaut Events**

| Field | Description |
| --- | --- |
| Calendar area | *Hele Danmark* (all of Denmark, the default), a region (e.g. *Region Syddanmark*), a sub-region (e.g. *Fyn*, *Nordsjælland*) or a municipality. |
| Postal codes or towns | Optional. Comma-separated postal codes and/or town names, e.g. `2100, 8000`, `Svendborg, Ribe` or `6700`. When set, it **replaces** the calendar area. All Danish postal districts are supported. |
| Genres | Optional. Leave empty for all. |
| Days ahead | How many days of events to fetch (default 7). |
| Maximum events | Upper limit per update (default 100). A big city or all of Denmark lists hundreds or thousands of events a week, so narrow with an area, postal codes or genres if you need a longer window. |

Every filter can be changed later under **Configure**. To track several combinations, for example *children's events in 2100* and *music in all of Region Syddanmark*, add the integration more than once.

Data refreshes every hour.

## Entities

Entity IDs are prefixed with the entry name, e.g. `sensor.kultunaut_hele_danmark_next_event`.

| Entity | State | Attributes |
| --- | --- | --- |
| `calendar.*_events` | `on` while an event is in progress | Standard calendar attributes. Use it on the calendar dashboard or with `calendar.get_events`. |
| `sensor.*_next_event` | Start time of the next event (timestamp) | `title`, `start`, `end`, `all_day`, `when`, `location`, `genre`, `description`, `url`, `image` |
| `sensor.*_upcoming_events` | Number of upcoming events | `events`: the first 20 with the fields above |

Events running over several days (exhibitions, Christmas markets) are shown as all-day spans. The daily opening hours are in the description (`when`).

## Dashboard: table of upcoming events

The `upcoming_events` sensor carries the next 20 events (title, time, venue, genre and a link) in its `events` attribute. A **Markdown card** can turn that into a table where each title links to the event's page.

Add a card, choose **Markdown** (or *Show code editor*), and paste one of the examples below. Replace `sensor.kultunaut_hele_danmark_upcoming_events` with your own entity ID. Change `limit` at the top to show more or fewer rows (the sensor holds up to 20 events).

### Simple table

```yaml
type: markdown
title: Kommende events
content: |
  {% set limit = 10 -%}  {#- number of events to show (max 20) -#}
  | Hvornår | Event | Sted |
  | :-- | :-- | :-- |
  {% for e in (state_attr('sensor.kultunaut_hele_danmark_upcoming_events', 'events') or [])[:limit] -%}
  | {{ e.when }} | [{{ e.title | replace('|', '/') }}]({{ e.url }}) | {{ e.location or '' }} |
  {% endfor %}
```

| Hvornår | Event | Sted |
| :-- | :-- | :-- |
| Søn. 29. nov. 2026 kl. 10 | [Classical Mornings. Brunch og klassisk musik](https://www.kultunaut.dk/perl/arrmore/type-nynaut?ArrNr=20097836) | Musikhuset Aarhus |
| Søn. 29. nov. 2026 kl. 10-15 | [Lirekassemusik](https://www.kultunaut.dk/perl/arrmore/type-nynaut?ArrNr=20490060) | Den Fynske Landsby |
| Søn. 29. nov. 2026 kl. 12.30 | [Gavefabrikken - Scenekunst Julekoncert 2026](https://www.kultunaut.dk/perl/arrmore/type-nynaut?ArrNr=20369980) | MusikTeatret Albertslund |

### Grouped by day, with genre

Multi-day events that are already running are listed under **I gang** (ongoing).

```yaml
type: markdown
title: Kommende events
content: |
  {% set limit = 10 -%}  {#- number of events to show (max 20) -#}
  {% set ns = namespace(group='') -%}
  {% for e in (state_attr('sensor.kultunaut_hele_danmark_upcoming_events', 'events') or [])[:limit] -%}
  {% set start = as_datetime(e.start) | as_local -%}
  {% if start.date() < now().date() -%}
    {% set group = 'I gang' -%}
  {% else -%}
    {% set group = ['Mandag','Tirsdag','Onsdag','Torsdag','Fredag','Lørdag','Søndag'][start.weekday()] ~ ' ' ~ start.strftime('%d/%m') -%}
  {% endif -%}
  {% if group != ns.group %}{% set ns.group = group %}
  ### {{ group }}

  | Tid | Event | Sted | Genre |
  | :-- | :-- | :-- | :-- |
  {% endif -%}
  | {{ e.when if e.all_day else start.strftime('%H:%M') }} | [{{ e.title | replace('|', '/') }}]({{ e.url }}) | {{ e.location or '' }} | {{ e.genre or '' }} |
  {% endfor %}
```

> The card updates when the integration refreshes (hourly). To show more or different events, change the filters under **Configure**. For example, add postal codes so the 20 listed events are the ones near you.

## Automations

`kultunaut_new_event` fires when an event that hasn't been seen before shows up in the tracked window. Nothing fires on the first load after a restart.

The event data contains `id`, `title`, `start`, `end`, `all_day`, `when`, `location`, `genre`, `description`, `url`, `image`, plus `area`, `locations` and `config_entry_id`.

```yaml
automation:
  - alias: "Notify about new concerts nearby"
    triggers:
      - trigger: event
        event_type: kultunaut_new_event
    conditions:
      - condition: template
        value_template: "{{ 'Musik' in (trigger.event.data.genre or '') or 'koncert' in trigger.event.data.title | lower }}"
    actions:
      - action: notify.mobile_app_phone
        data:
          title: "{{ trigger.event.data.title }}"
          message: "{{ trigger.event.data.when }} · {{ trigger.event.data.location }}"
          data:
            url: "{{ trigger.event.data.url }}"
```

```yaml
  - alias: "Morning summary of today's events"
    triggers:
      - trigger: time
        at: "07:30:00"
    actions:
      - action: calendar.get_events
        target:
          entity_id: calendar.kultunaut_hele_danmark_events
        data:
          duration: { hours: 24 }
        response_variable: today
      - action: notify.mobile_app_phone
        data:
          title: "Today's events"
          message: >
            {% for e in today['calendar.kultunaut_hele_danmark_events'].events[:5] %}
            • {{ e.summary }} ({{ e.location }})
            {% endfor %}
```

## How it works and limitations

- KultuNaut doesn't offer a public API, so the integration reads its public event list pages. If the site changes its markup, parsing may break until the integration is updated. Please [open an issue](https://github.com/staal0/kultunaut/issues).
- Requests are kept to a minimum: about one page per 12 events, once an hour.
- Postal-code filtering uses KultuNaut's postal-town (*postby*) filter, so it matches events by the venue's postal district.
- This project is not affiliated with KultuNaut. All content belongs to KultuNaut and the event organisers.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
pytest
```

`tests/test_parser.py` and `tests/test_postal.py` run without Home Assistant. `tests/integration/` uses `pytest-homeassistant-custom-component`.

## License

MIT
