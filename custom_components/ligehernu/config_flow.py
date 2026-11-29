"""Config flow for LigeHer.nu Events."""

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

from .api import LigeHerNuClient, LigeHerNuError
from .const import (
    AREAS,
    CONF_AREA,
    CONF_DAYS_AHEAD,
    CONF_GENRES,
    CONF_LOCATIONS,
    CONF_MAX_EVENTS,
    CONF_REGION,
    DEFAULT_DAYS_AHEAD,
    DEFAULT_MAX_EVENTS,
    DOMAIN,
    GENRES,
    REGION_NAMES,
    REGIONS,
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


async def _test_connection(
    hass: HomeAssistant, region: str, settings: dict[str, Any]
) -> str | None:
    """Fetch one page with the chosen filters. Returns an error key or None."""
    tz = await dt_util.async_get_time_zone(TIME_ZONE) or dt_util.UTC
    client = LigeHerNuClient(
        async_get_clientsession(hass),
        region,
        settings[CONF_AREA],
        settings[CONF_GENRES],
        tz,
        settings[CONF_LOCATIONS],
    )
    try:
        await client.async_get_events(dt_util.now(tz).date(), 1, 1)
    except LigeHerNuError:
        return "cannot_connect"
    except Exception:
        _LOGGER.exception("Unexpected error validating LigeHer.nu")
        return "unknown"
    return None


def _form_defaults(values: dict[str, Any]) -> dict[str, Any]:
    """Turn stored settings back into form defaults."""
    defaults = {k: v for k, v in values.items() if v is not None}
    locations = defaults.get(CONF_LOCATIONS)
    if isinstance(locations, list):
        defaults[CONF_LOCATIONS] = ", ".join(t.strip() for t in locations)
    return defaults


class LigeHerNuConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for LigeHer.nu Events."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialise the flow."""
        self._region: str | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the LigeHer.nu region."""
        if user_input is not None:
            self._region = user_input[CONF_REGION]
            return await self.async_step_filters()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_REGION, default="aalborg"): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(value=k, label=v) for k, v in REGION_NAMES.items()
                            ],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_filters(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose area, postal codes/cities and genre filters."""
        assert self._region is not None
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            settings, errors, placeholders = _validate(user_input)
            if not errors:
                where = "+".join(t.strip() for t in settings[CONF_LOCATIONS]) or settings[CONF_AREA]
                await self.async_set_unique_id(
                    f"{self._region}_{where}_{'-'.join(settings[CONF_GENRES])}".lower()
                )
                self._abort_if_unique_id_configured()
                if error := await _test_connection(self.hass, self._region, settings):
                    errors["base"] = error
            if not errors:
                return self.async_create_entry(
                    title=self._title(settings),
                    data={CONF_REGION: self._region, **settings},
                )

        defaults = user_input or {CONF_AREA: REGIONS[self._region]}
        return self.async_show_form(
            step_id="filters",
            data_schema=_filters_schema(defaults),
            errors=errors,
            description_placeholders=placeholders,
        )

    def _title(self, settings: dict[str, Any]) -> str:
        assert self._region is not None
        title = f"LigeHer.nu {REGION_NAMES[self._region]}"
        if settings[CONF_LOCATIONS]:
            title += f" ({', '.join(t.strip() for t in settings[CONF_LOCATIONS])})"
        elif settings[CONF_AREA] != REGIONS[self._region]:
            title += f" ({AREAS[settings[CONF_AREA]]})"
        if settings[CONF_GENRES]:
            title += " · " + ", ".join(settings[CONF_GENRES])
        return title

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return LigeHerNuOptionsFlow()


class LigeHerNuOptionsFlow(OptionsFlow):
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
        defaults.setdefault(CONF_AREA, REGIONS[entry.data[CONF_REGION]])
        return self.async_show_form(
            step_id="init",
            data_schema=_filters_schema(defaults),
            errors=errors,
            description_placeholders=placeholders,
        )
