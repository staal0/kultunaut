"""Config flow for KultuNaut Events."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .api import KultuNautClient, KultuNautError
from .const import (
    AREA_ALL,
    AREAS,
    CONF_AREA,
    CONF_DAYS_AHEAD,
    CONF_GENRES,
    CONF_LOCATIONS,
    CONF_MAX_EVENTS,
    DEFAULT_DAYS_AHEAD,
    DEFAULT_MAX_EVENTS,
    DOMAIN,
    GENRES,
    TIME_ZONE,
)
from .postal import resolve_locations

_LOGGER = logging.getLogger(__name__)


def _filters_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_AREA, default=defaults[CONF_AREA]): SelectSelector(
                SelectSelectorConfig(
                    options=[SelectOptionDict(value=k, label=v) for k, v in AREAS.items()],
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_LOCATIONS,
                description={"suggested_value": defaults.get(CONF_LOCATIONS, "")},
            ): TextSelector(),
            vol.Optional(CONF_GENRES, default=defaults.get(CONF_GENRES, [])): SelectSelector(
                SelectSelectorConfig(
                    options=list(GENRES),
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                    translation_key=CONF_GENRES,
                )
            ),
            vol.Required(
                CONF_DAYS_AHEAD,
                default=defaults.get(CONF_DAYS_AHEAD, DEFAULT_DAYS_AHEAD),
            ): NumberSelector(
                NumberSelectorConfig(min=1, max=90, step=1, mode=NumberSelectorMode.BOX)
            ),
            vol.Required(
                CONF_MAX_EVENTS,
                default=defaults.get(CONF_MAX_EVENTS, DEFAULT_MAX_EVENTS),
            ): NumberSelector(
                NumberSelectorConfig(min=10, max=500, step=10, mode=NumberSelectorMode.BOX)
            ),
        }
    )


def _validate(
    user_input: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str], dict[str, str]]:
    """Normalise form input. Returns (settings, errors, placeholders)."""
    towns, unknown = resolve_locations(user_input.get(CONF_LOCATIONS) or "")
    settings = {
        CONF_AREA: user_input[CONF_AREA],
        CONF_LOCATIONS: towns,
        CONF_GENRES: sorted(user_input.get(CONF_GENRES, [])),
        CONF_DAYS_AHEAD: int(user_input[CONF_DAYS_AHEAD]),
        CONF_MAX_EVENTS: int(user_input[CONF_MAX_EVENTS]),
    }
    if unknown:
        return settings, {CONF_LOCATIONS: "invalid_location"}, {"unknown": ", ".join(unknown)}
    return settings, {}, {}


async def _test_connection(hass: HomeAssistant, settings: dict[str, Any]) -> str | None:
    """Fetch one page with the chosen filters. Returns an error key or None."""
    tz = await dt_util.async_get_time_zone(TIME_ZONE) or dt_util.UTC
    client = KultuNautClient(
        async_get_clientsession(hass),
        settings[CONF_AREA],
        settings[CONF_GENRES],
        tz,
        settings[CONF_LOCATIONS],
    )
    try:
        await client.async_get_events(dt_util.now(tz).date(), 1, 1)
    except KultuNautError:
        return "cannot_connect"
    except Exception:
        _LOGGER.exception("Unexpected error validating KultuNaut")
        return "unknown"
    return None


def _form_defaults(values: dict[str, Any]) -> dict[str, Any]:
    """Turn stored settings back into form defaults."""
    defaults = {k: v for k, v in values.items() if v is not None}
    locations = defaults.get(CONF_LOCATIONS)
    if isinstance(locations, list):
        defaults[CONF_LOCATIONS] = ", ".join(t.strip() for t in locations)
    return defaults


def _title(settings: dict[str, Any]) -> str:
    if settings[CONF_LOCATIONS]:
        where = ", ".join(t.strip() for t in settings[CONF_LOCATIONS])
    else:
        where = AREAS.get(settings[CONF_AREA], settings[CONF_AREA])
    title = f"KultuNaut {where}"
    if settings[CONF_GENRES]:
        title += " · " + ", ".join(settings[CONF_GENRES])
    return title


class KultuNautConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for KultuNaut Events."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose area, postal codes/towns and genre filters."""
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            settings, errors, placeholders = _validate(user_input)
            if not errors:
                where = "+".join(t.strip() for t in settings[CONF_LOCATIONS]) or settings[CONF_AREA]
                await self.async_set_unique_id(f"{where}_{'-'.join(settings[CONF_GENRES])}".lower())
                self._abort_if_unique_id_configured()
                if error := await _test_connection(self.hass, settings):
                    errors["base"] = error
            if not errors:
                return self.async_create_entry(title=_title(settings), data=settings)

        return self.async_show_form(
            step_id="user",
            data_schema=_filters_schema(_form_defaults(user_input or {CONF_AREA: AREA_ALL})),
            errors=errors,
            description_placeholders=placeholders,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return KultuNautOptionsFlow()


class KultuNautOptionsFlow(OptionsFlow):
    """Change filters after setup."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Manage the options."""
        entry = self.config_entry
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            settings, errors, placeholders = _validate(user_input)
            if not errors:
                return self.async_create_entry(data=settings)
            defaults = _form_defaults(user_input)
        else:
            defaults = _form_defaults(
                {
                    key: entry.options.get(key, entry.data.get(key))
                    for key in (
                        CONF_AREA,
                        CONF_LOCATIONS,
                        CONF_GENRES,
                        CONF_DAYS_AHEAD,
                        CONF_MAX_EVENTS,
                    )
                }
            )
        defaults.setdefault(CONF_AREA, AREA_ALL)
        return self.async_show_form(
            step_id="init",
            data_schema=_filters_schema(defaults),
            errors=errors,
            description_placeholders=placeholders,
        )
