"""Magyar csomagfigyelő: incoming and sent parcels from the couriers' mails."""
from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .config_flow import setup_imap, uses_old_template
from .const import CARD_URL, DOMAIN, EVENT_IMAP, SERVICE_RECEIVED, SERVICE_TEST, VERSION
from .manager import ParcelManager

CARD_SCRIPT = f"{CARD_URL}?v={VERSION}"
PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _manager(hass: HomeAssistant) -> ParcelManager:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError("A csomagfigyelő nincs beállítva.")


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the bundled card and register the actions."""
    # IMAP may deliver its first mail while the entry is still loading: keep those until it is ready
    early: list[Event] = []

    @callback
    def keep(event: Event) -> None:
        early.append(event)

    unsubscribe = hass.bus.async_listen(EVENT_IMAP, keep)
    hass.data[DOMAIN] = early, unsubscribe

    card = Path(__file__).parent / "frontend" / "csomagfigyelo-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), True)])

    async def received(call: ServiceCall) -> None:
        if not _manager(hass).async_received(call.data["id"]):
            raise ServiceValidationError(f"Nincs ilyen csomag: {call.data['id']}")

    async def test(call: ServiceCall) -> None:
        _manager(hass).async_test()

    hass.services.async_register(DOMAIN, SERVICE_RECEIVED, received, vol.Schema({vol.Required("id"): cv.string}))
    hass.services.async_register(DOMAIN, SERVICE_TEST, test, vol.Schema({}))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if uses_old_template(hass, entry):
        setup_imap(hass, {**entry.options})
    manager = ParcelManager(hass, entry)
    await manager.async_start()
    entry.runtime_data = manager
    if early := hass.data.pop(DOMAIN, None):
        mails, unsubscribe = early
        unsubscribe()
        for event in mails:
            manager.async_handle_mail(event)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    add_extra_js_url(hass, CARD_SCRIPT)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        remove_extra_js_url(hass, CARD_SCRIPT)
    return unloaded


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
