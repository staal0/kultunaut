# LigeHer.nu Events for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/staal0/ligehernu/actions/workflows/validate.yml/badge.svg)](https://github.com/staal0/ligehernu/actions/workflows/validate.yml)

Track local events from [LigeHer.nu](https://ligeher.nu/aalborg/nyheder/events) in Home Assistant: what's on in Aalborg (or any other North Jutland region), filtered by postal code, town and genre.

The integration combines the two parts of the LigeHer.nu events page:

- **The calendar ("Kalenderen")**: concerts, theatre, markets, exhibitions and so on. LigeHer.nu's calendar is powered by [KultuNaut](https://www.kultunaut.dk), and the integration uses the same filters as the site.
- **Event news**: the articles in the *Events* news section.

## Features

- A **calendar entity** with upcoming events, including times, venue, genre, description and a link.
- **Sensors** for the next event, the number of upcoming events and the latest event news article.
- **Filters** for municipality, **postal codes or towns** (e.g. `9400, 9000` or `Nørresundby, Hals`) and genres (music, theatre, children, …).
- **Bus events** (`ligehernu_new_event` and `ligehernu_new_article`) for building automations and notifications.
- Configured from the UI, in English and Danish.

## Installation

### HACS (recommended)

1. In HACS, open the menu (⋮) → **Custom repositories**.
2. Add `https://github.com/staal0/ligehernu` with category **Integration**.
3. Search for **LigeHer.nu Events**, install it, and restart Home Assistant.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=staal0&repository=ligehernu&category=integration)

### Manual

Copy `custom_components/ligehernu` into your Home Assistant `config/custom_components/` folder and restart.

## Configuration

**Settings → Devices & services → Add integration → LigeHer.nu Events**

| Step | Field | Description |
| --- | --- | --- |
| 1 | Region | The local LigeHer.nu site (Aalborg, Brønderslev, Frederikshavn, Himmerland, Hjørring, Jammerbugt, Mariagerfjord, Thy-Mors). Sets which event news is followed and the default calendar area. |
| 2 | Calendar area | The municipality to fetch events for, or all of North Jutland. |
| 2 | Postal codes or towns | Optional. Comma-separated postal codes and/or town names, e.g. `9400, 9000`, `Nørresundby, Hals` or `9230`. When set, it **replaces** the calendar area. All Danish postal districts are supported. |
| 2 | Genres | Optional. Leave empty for all. |
| 2 | Days ahead | How many days of events to fetch (default 7). |
| 2 | Maximum events | Upper limit per update (default 100). Aalborg alone lists several hundred events a week, so narrow with postal codes or genres if you need a longer window. |

Every filter can be changed later under **Configure**. To track several combinations, for example *children's events in 9400* and *music in all of Aalborg*, add the integration more than once.

Data refreshes every hour.

## Entities

Entity IDs are prefixed with the entry name, e.g. `sensor.ligeher_nu_aalborg_next_event`.

| Entity | State | Attributes |
| --- | --- | --- |
| `calendar.*_events` | `on` while an event is in progress | Standard calendar attributes. Use it on the calendar dashboard or with `calendar.get_events`. |
| `sensor.*_next_event` | Start time of the next event (timestamp) | `title`, `start`, `end`, `all_day`, `when`, `location`, `genre`, `description`, `url`, `image` |
| `sensor.*_upcoming_events` | Number of upcoming events | `events`: the first 20 with the fields above |
| `sensor.*_latest_event_news` | Headline of the newest article | `url`, `summary`, `image`, `articles` (latest 20) |

Events running over several days (exhibitions, Christmas markets) are shown as all-day spans. The daily opening hours are in the description (`when`).

## Dashboard: table of upcoming events

The `upcoming_events` sensor carries the next 20 events (title, time, venue, genre and a link) in its `events` attribute. A **Markdown card** can turn that into a table where each title links to the event's page.

Add a card, choose **Markdown** (or *Show code editor*), and paste one of the examples below. Replace `sensor.ligeher_nu_aalborg_upcoming_events` with your own entity ID. Change `limit` at the top to show more or fewer rows (the sensor holds up to 20 events).

### Simple table

```yaml
type: markdown
title: Kommende events
content: |
  {% set limit = 10 -%}  {#- number of events to show (max 20) -#}
  | Hvornår | Event | Sted |
  | :-- | :-- | :-- |
  {% for e in (state_attr('sensor.ligeher_nu_aalborg_upcoming_events', 'events') or [])[:limit] -%}
  | {{ e.when }} | [{{ e.title | replace('|', '/') }}]({{ e.url }}) | {{ e.location or '' }} |
  {% endfor %}
```

| Hvornår | Event | Sted |
| :-- | :-- | :-- |
| Søn. 29. nov. 2026 kl. 08.45-10 | [Ocr - holdtræning Indendørs](https://www.kultunaut.dk/perl/arrmore/type-nynaut?ArrNr=20567176) | Thorøs Gym |
| Søn. 29. nov. 2026 kl. 10 & 11.30 | [Petruskas Julehjerte](https://www.kultunaut.dk/perl/arrmore/type-nynaut?ArrNr=20006866) | Teater Nordkraft |

### Grouped by day, with genre

Multi-day events that are already running are listed under **I gang** (ongoing).

```yaml
type: markdown
title: Kommende events
content: |
  {% set limit = 10 -%}  {#- number of events to show (max 20) -#}
  {% set ns = namespace(group='') -%}
  {% for e in (state_attr('sensor.ligeher_nu_aalborg_upcoming_events', 'events') or [])[:limit] -%}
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

`ligehernu_new_event` fires when an event that hasn't been seen before shows up in the tracked window. `ligehernu_new_article` fires for new event news. Nothing fires on the first load after a restart.

The event data contains `id`, `title`, `start`, `end`, `all_day`, `when`, `location`, `genre`, `description`, `url`, `image`, plus `region`, `area`, `locations` and `config_entry_id`.

```yaml
automation:
  - alias: "Notify about new concerts nearby"
    triggers:
      - trigger: event
        event_type: ligehernu_new_event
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
          entity_id: calendar.ligeher_nu_aalborg_events
        data:
          duration: { hours: 24 }
        response_variable: today
      - action: notify.mobile_app_phone
        data:
          title: "Today in Aalborg"
          message: >
            {% for e in today['calendar.ligeher_nu_aalborg_events'].events[:5] %}
            • {{ e.summary }} ({{ e.location }})
            {% endfor %}
```

## How it works and limitations

- Neither LigeHer.nu nor KultuNaut offers a public API, so the integration reads their public HTML pages. If the sites change their markup, parsing may break until the integration is updated. Please [open an issue](https://github.com/staal0/ligehernu/issues).
- Requests are kept to a minimum: one page of event news plus about one calendar page per 12 events, once an hour.
- Postal-code filtering uses KultuNaut's postal-town (*postby*) filter, so it matches events by the venue's postal district.
- This project is not affiliated with LigeHer.nu, Det Nordjyske Mediehus or KultuNaut. All content belongs to them.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
pytest
```

`tests/test_parser.py` and `tests/test_postal.py` run without Home Assistant. `tests/integration/` uses `pytest-homeassistant-custom-component`.

## License

MIT
