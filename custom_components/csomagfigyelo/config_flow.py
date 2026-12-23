"""Config flow: which mailboxes to watch."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import CONF_IMAP_ENTRIES, CONF_SETUP_IMAP, CONF_SHOW_CODES, DOMAIN, IMAP_TEMPLATE, OLD_IMAP_TEMPLATE

IMAP_TEMPLATE_KEY = "custom_event_data_template"


def _schema(hass: HomeAssistant, d: dict[str, Any]) -> vol.Schema:
    accounts = hass.config_entries.async_entries("imap")
    known = [a.entry_id for a in accounts]
    # a deleted mailbox is not among the options, so the form could not be saved with it
    selected = [i for i in d.get(CONF_IMAP_ENTRIES, known) if i in known]
    return vol.Schema(
        {
            vol.Required(CONF_IMAP_ENTRIES, default=selected): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[selector.SelectOptionDict(value=a.entry_id, label=a.title) for a in accounts],
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(CONF_SETUP_IMAP, default=d.get(CONF_SETUP_IMAP, True)): selector.BooleanSelector(),
            vol.Required(CONF_SHOW_CODES, default=d.get(CONF_SHOW_CODES, False)): selector.BooleanSelector(),
        }
    )


@callback
def setup_imap(hass: HomeAssistant, user_input: dict[str, Any]) -> None:
    """Give the mailboxes the template that passes on the whole mail (an existing template is left alone)."""
    if not user_input[CONF_SETUP_IMAP]:
        return
    for entry_id in user_input[CONF_IMAP_ENTRIES]:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry and entry.domain == "imap" and entry.data.get(IMAP_TEMPLATE_KEY) in (None, "", OLD_IMAP_TEMPLATE):
            hass.config_entries.async_update_entry(entry, data={**entry.data, IMAP_TEMPLATE_KEY: IMAP_TEMPLATE})
            hass.config_entries.async_schedule_reload(entry_id)


def uses_old_template(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """A mailbox that 0.1.0 set up."""
    accounts = [hass.config_entries.async_get_entry(i) for i in entry.options.get(CONF_IMAP_ENTRIES, [])]
    return any(a and a.data.get(IMAP_TEMPLATE_KEY) == OLD_IMAP_TEMPLATE for a in accounts)


class ParcelConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if not self.hass.config_entries.async_entries("imap"):
            return self.async_abort(reason="no_imap")
        errors = {}
        if user_input is not None:
            if user_input[CONF_IMAP_ENTRIES]:
                setup_imap(self.hass, user_input)
                return self.async_create_entry(title="Csomagfigyelő", data={}, options=user_input)
            errors = {CONF_IMAP_ENTRIES: "no_account"}
        return self.async_show_form(step_id="user", data_schema=_schema(self.hass, user_input or {}), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ParcelOptionsFlow()


class ParcelOptionsFlow(OptionsFlow):
    """Change the mailboxes and the pickup code setting."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input[CONF_IMAP_ENTRIES]:
                setup_imap(self.hass, user_input)
                return self.async_create_entry(data=user_input)
            errors = {CONF_IMAP_ENTRIES: "no_account"}
        return self.async_show_form(
            step_id="init", data_schema=_schema(self.hass, dict(user_input or self.config_entry.options)), errors=errors
        )
