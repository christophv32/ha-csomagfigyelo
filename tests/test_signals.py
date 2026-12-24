"""Nothing gets lost in silence: mails that are not understood, and mailboxes that cannot be read."""
import json

import pytest

from custom_components.csomagfigyelo.const import DOMAIN
from custom_components.csomagfigyelo.diagnostics import async_get_config_entry_diagnostics
from custom_components.csomagfigyelo.parser import outline, unrecognised_courier
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from .mails import MAILS
from .test_catch_up import entries, events, parcels_on_list, server, wait  # noqa: F401
from .test_integration import imap, setup  # noqa: F401

NEW_KIND = ("ertesites@expressone.hu", "Kovács Mária, 158000000001 számú csomagja különleges helyen várja", "Minta utca 12. Kód: 4455")


@pytest.mark.parametrize(("subject", "left"), [
    ("Csomagja átvehető a csomagautomatában", "Csomagja átvehető a csomagautomatában"),
    ("Kovács Mária, 1580001 számú csomagja úton van", "… # … csomagja úton van"),
    ("Kék sapka szállítása: ABC123, Minta utca 12.", "… szállítása # … #"),
    ("maria@example.com", "…"),
    ("", ""),
])
def test_outline(subject, left):
    assert outline(subject) == left


def test_whose_mail_it_is():
    text = "Kedves Ügyfelünk!"
    assert unrecognised_courier("info@foxpost.hu", "Csomagod máshol van", text)[0] == "foxpost"
    assert unrecognised_courier("valaki@example.com", "Csomagod máshol van", text) == ("", "")
    assert unrecognised_courier("info@kifli.hu", "Új, heti ajánlatok", text) == ("", "")
    assert unrecognised_courier("info@allegro.hu", "Csomagod máshol van", text) == ("", "")
    forwarded = ("maria@example.com", "Fwd: Csomagod máshol van", "Feladó: Foxpost <info@foxpost.hu> Tárgy: Csomagod máshol van")
    assert unrecognised_courier(*forwarded) == ("", "")
    assert unrecognised_courier(*forwarded, {"maria@example.com"})[0] == "foxpost"


async def test_unrecognised_mails_are_in_the_diagnostics(hass: HomeAssistant, server, entries, freezer, monkeypatch):  # noqa: F811
    monkeypatch.setitem(MAILS, "new_kind", NEW_KIND)
    parcels, _ = entries
    server.add("new_kind")
    await wait(hass, freezer, 400)
    for _ in range(2):  # the action, and the reading of the missed mails see it, too
        server.add("gls_today")
        await wait(hass, freezer, 400)
    assert await hass.config_entries.async_reload(parcels.entry_id)
    await wait(hass, freezer, 60)
    result = await async_get_config_entry_diagnostics(hass, parcels)
    assert result["unrecognised_mails"] == {
        "expressone": [{"time": "2027-01-15T07:00:00+00:00", "subject": "… # … csomagja … várja"}]
    }
    text = json.dumps([result, parcels.runtime_data.unrecognised], ensure_ascii=False)
    assert not [v for v in ("Kovács", "Mária", "158000000001", "Minta", "4455") if v in text]


async def test_unrecognised_mails_are_forgotten(hass: HomeAssistant, server, entries, freezer, monkeypatch):  # noqa: F811
    monkeypatch.setitem(MAILS, "new_kind", NEW_KIND)
    manager = entries[0].runtime_data
    now = dt_util.now()
    for n in range(80):
        manager.async_process(NEW_KIND[0], f"{NEW_KIND[1]} {n}", "", now, mailbox="")
    assert len(manager.unrecognised["expressone"]) == 50


def issues(hass):
    return [i for (domain, i) in ir.async_get(hass).issues if domain == DOMAIN]


async def test_unreadable_mailbox(hass: HomeAssistant, server, entries, freezer):  # noqa: F811
    parcels, account = entries
    issue = f"unreadable_mailbox_{account.entry_id}"
    await wait(hass, freezer, 60)
    server.add("gls_today")
    await wait(hass, freezer, 10)
    server.down = True
    await wait(hass, freezer, 6 * 3600)
    assert issues(hass) == []  # it can be a passing error
    await wait(hass, freezer, 20 * 3600)
    assert issues(hass) == [issue]
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue).translation_placeholders == {"mailbox": "minta@example.com"}
    diagnostics = await async_get_config_entry_diagnostics(hass, parcels)
    assert diagnostics["imap"][0]["error_since"].startswith("2027-01-15T")
    server.down = False
    server.add("fox_ready")
    await wait(hass, freezer, 3700)
    assert issues(hass) == [] and "hiba" not in parcels.runtime_data.catch_up.state[account.entry_id]


async def test_disabled_mailbox_is_not_an_error(hass: HomeAssistant, server, entries, freezer):  # noqa: F811
    parcels, account = entries
    await wait(hass, freezer, 60)
    await hass.config_entries.async_set_disabled_by(account.entry_id, ConfigEntryDisabler.USER)
    parcels.runtime_data.catch_up.async_schedule(account.entry_id)
    before = parcels.runtime_data.catch_up.state[account.entry_id]["eddig"]
    await wait(hass, freezer, 400)
    state = parcels.runtime_data.catch_up.state[account.entry_id]
    assert "hiba" not in state and state["eddig"] == before


async def test_delivered_while_not_running(hass: HomeAssistant, server, entries, events, freezer):  # noqa: F811
    """The latest mail comes first, and the earlier ones must not bring back what has already been delivered."""
    await wait(hass, freezer, 60)
    for entry in entries:
        assert await hass.config_entries.async_unload(entry.entry_id)
    for name in ("eo_today", "fox_ready", "dpd_today", "eo_done"):
        freezer.tick(600)
        server.add(name)
    for entry in entries:
        assert await hass.config_entries.async_setup(entry.entry_id)
    await wait(hass, freezer, 400)
    assert parcels_on_list(hass) == {"Foxpost": "atveheto", "DPD": "ma_erkezik"}


async def test_delivered_without_a_number(hass: HomeAssistant, server, entries, freezer):  # noqa: F811
    """Foxpost does not write which parcel it was: that is only known from the mails before it."""
    await wait(hass, freezer, 60)
    for name in ("fox_ready", "fox_done"):
        freezer.tick(1)
        server.add(name)
    await wait(hass, freezer, 400)
    assert parcels_on_list(hass) == {"Foxpost": "kezbesitve"}
