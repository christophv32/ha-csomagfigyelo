"""What a bug report needs. Only listed fields get in, so nothing personal can slip through."""
from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .config_flow import IMAP_TEMPLATE_KEY
from .const import CONF_FORWARDERS, CONF_IMAP_ENTRIES, CONF_SETUP_IMAP, CONF_SHOW_CODES, IMAP_TEMPLATE, OLD_IMAP_TEMPLATE

_TEMPLATES = {IMAP_TEMPLATE: "current", OLD_IMAP_TEMPLATE: "old", None: "none", "": "none"}
_PARCEL_FIELDS = ("futar_kod", "allapot", "irany", "rejtve", "elso", "frissitve", "nap", "tol", "ig")


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    manager = entry.runtime_data
    mailbox = manager.mailbox
    options = {**entry.data, **entry.options}  # as in the manager; the token is among these, so never return it whole
    return {
        "options": {
            CONF_SETUP_IMAP: options.get(CONF_SETUP_IMAP),
            CONF_SHOW_CODES: options.get(CONF_SHOW_CODES),
            CONF_FORWARDERS: len(options.get(CONF_FORWARDERS) or []),
        },
        "imap": [
            _imap(hass.config_entries.async_get_entry(account), manager.catch_up.state.get(account) or {})
            for account in options.get(CONF_IMAP_ENTRIES) or []
        ],
        "m365": None if mailbox is None else {
            "last_update_success": mailbox.last_update_success,
            "last_error": type(mailbox.last_exception).__name__ if mailbox.last_exception else None,
            "read_until": manager.m365_state.get("since"),
        },
        # the usual words of the subject only, see parser.outline
        "unrecognised_mails": {
            courier: [{"time": mail["ido"], "subject": mail["targy"]} for mail in mails.values()]
            for courier, mails in manager.unrecognised.items()
        },
        "parcels": [
            {field: parcel.get(field) for field in _PARCEL_FIELDS} | {"fields": sorted(parcel)}
            for parcel in manager.book.parcels.values()
        ],
    }


def _imap(account: ConfigEntry | None, catch_up: dict[str, Any]) -> dict[str, Any]:
    if account is None:
        return {"state": "deleted"}
    return {
        "state": account.state.value,
        "template": _TEMPLATES.get(account.data.get(IMAP_TEMPLATE_KEY), "custom"),
        "read_until": catch_up.get("eddig"),
        "error_since": catch_up.get("hiba"),
        "seen_mails": len(catch_up.get("latott") or {}),
    }
