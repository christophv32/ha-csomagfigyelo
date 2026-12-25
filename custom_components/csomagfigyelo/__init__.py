"""Magyar csomagfigyelő: incoming and sent parcels from the couriers' mails."""
from __future__ import annotations

from functools import partial
import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.components import persistent_notification
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import CONF_TOKEN, Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.config_entry_oauth2_flow import OAuth2Session, async_get_config_entry_implementation
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .application_credentials import tenant_context
from .card import async_add_card, async_remove_card
from .config_flow import setup_imap, uses_old_template
from .const import CARD_URL, CONF_ACCOUNT_NAME, CONF_TENANT, DOMAIN, EVENT_IMAP, SERVICE_MESSAGE, SERVICE_OLD_MAILS, SERVICE_RECEIVED, SERVICE_TEST, VERSION
from .m365 import M365Mailbox
from .manager import ParcelManager

_LOGGER = logging.getLogger(__name__)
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

    async def old_mails(call: ServiceCall) -> ServiceResponse:
        result = await _manager(hass).async_read_old(call.data["napok"])
        persistent_notification.async_create(
            hass,
            f"{result['levelek']} futárlevelet találtam az elmúlt {call.data['napok']} napból. "
            f"Most {result['csomagok']} érkező és {result['feladott']} feladott csomag van a listán."
            + (f" {result['kihagyott']} levelet hiba miatt kihagytam, a részletek a naplóban vannak." if result["kihagyott"] else ""),
            title="Csomagfigyelő: régi levelek",
            notification_id=f"{DOMAIN}_regi_levelek",
        )
        return result if call.return_response else None

    async def message(call: ServiceCall) -> ServiceResponse:
        known = _manager(hass).async_message(call.data["futar"] or "", call.data["szoveg"], call.data["postafiok"])
        return {"felismert": known} if call.return_response else None

    hass.services.async_register(
        DOMAIN, SERVICE_MESSAGE, message,
        vol.Schema({
            vol.Required("szoveg"): cv.string,
            vol.Optional("futar", default=""): vol.Any(None, cv.string),
            vol.Optional("postafiok", default=""): cv.string,
        }),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_OLD_MAILS, old_mails,
        vol.Schema({vol.Optional("napok", default=14): vol.All(vol.Coerce(int), vol.Range(min=1, max=30))}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(DOMAIN, SERVICE_RECEIVED, received, vol.Schema({vol.Required("id"): cv.string}))
    hass.services.async_register(DOMAIN, SERVICE_TEST, test, vol.Schema({}))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await async_add_card(hass, CARD_URL, VERSION)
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
    if CONF_TOKEN in entry.data:
        await _async_start_m365(hass, entry, manager)

    options = dict(entry.options)

    async def reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
        if entry.options != options:  # the renewed Microsoft 365 token is in the data
            await hass.config_entries.async_reload(entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(reload))
    return True


async def _async_start_m365(hass: HomeAssistant, entry: ConfigEntry, manager: ParcelManager) -> None:
    """Watch the Microsoft 365 mailbox. A problem with it does not stop the rest."""
    try:
        with tenant_context(entry.data[CONF_TENANT]):
            implementation = await async_get_config_entry_implementation(hass, entry)
    except ValueError:
        _LOGGER.warning("The application credentials of Microsoft 365 have been deleted")
        entry.async_start_reauth(hass)
        return
    mailbox = M365Mailbox(
        hass, entry, OAuth2Session(hass, entry, implementation), manager.m365_state,
        partial(manager.async_process, mailbox=entry.data.get(CONF_ACCOUNT_NAME) or ""),
        manager.forwarders,
    )
    manager.mailbox = mailbox

    @callback
    def checked() -> None:
        manager.async_save_m365_state()

    entry.async_on_unload(mailbox.async_add_listener(checked))
    # the first import can take a while, so the start does not wait for it
    entry.async_create_background_task(hass, mailbox.async_refresh(), f"{DOMAIN} first import")


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_save_now()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Deleted by the user: the card and the stored parcels go with the last entry."""
    if not any(e.entry_id != entry.entry_id for e in hass.config_entries.async_entries(DOMAIN)):
        await async_remove_card(hass, CARD_URL)
        await Store(hass, 1, DOMAIN).async_remove()
