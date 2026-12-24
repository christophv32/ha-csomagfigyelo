"""The file is for public bug reports, so nothing personal may get into it."""
import json

import pytest

from custom_components.csomagfigyelo.const import DOMAIN, IMAP_TEMPLATE
from custom_components.csomagfigyelo.diagnostics import async_get_config_entry_diagnostics
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .test_integration import imap, mail, setup  # noqa: F401


async def prepare(hass, account):
    await setup(hass, account, show_codes=True)
    for name in ("fox_ready", "fox_dropped", "gls_today"):
        await mail(hass, account, name)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "forwarders": ["titkos@example.com"]})
    await hass.async_block_till_done()
    return entry


async def test_nothing_personal(hass: HomeAssistant, imap):  # noqa: F811
    entry = await prepare(hass, imap)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["options"] == {"setup_imap": False, "show_codes": True, "forwarders": 1}
    assert result["imap"] == [{"state": "not_loaded", "template": "none", "read_until": "2027-01-15T07:00:00+00:00", "error_since": None, "seen_mails": 3}]
    assert result["m365"] is None
    assert [(p["futar_kod"], p["allapot"]) for p in result["parcels"]] == [("foxpost", "atveheto"), ("foxpost", "feladva"), ("gls", "ma_erkezik")]
    text = json.dumps(result, ensure_ascii=False)
    personal = ("id", "felado", "cimzett", "hely", "cim", "kod", "targy")
    stored = [str(v) for p in entry.runtime_data.book.parcels.values() for k, v in p.items() if k in personal and v]
    assert len(stored) > 6 and not [v for v in (*stored, imap.entry_id, "titkos@example.com", "minta@example.com") if v in text]


async def test_mailboxes(hass: HomeAssistant, imap):  # noqa: F811
    entry = await prepare(hass, imap)
    for template, name in ((IMAP_TEMPLATE, "current"), ("{{ text }}", "custom")):
        hass.config_entries.async_update_entry(imap, data={**imap.data, "custom_event_data_template": template})
        assert (await async_get_config_entry_diagnostics(hass, entry))["imap"][0]["template"] == name
    await hass.config_entries.async_remove(imap.entry_id)
    assert (await async_get_config_entry_diagnostics(hass, entry))["imap"] == [{"state": "deleted"}]


async def test_download(hass: HomeAssistant, imap, hass_client):  # noqa: F811
    """As the user gets it, from the page of the integration."""
    helper = pytest.importorskip("pytest_homeassistant.components.diagnostics")
    assert await async_setup_component(hass, "diagnostics", {})
    entry = await prepare(hass, imap)
    result = await helper.get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert len(result["parcels"]) == 3
