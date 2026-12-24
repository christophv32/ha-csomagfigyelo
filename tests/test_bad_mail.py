"""One odd mail must not stop the others."""
from datetime import datetime
from unittest.mock import patch

import pytest

from custom_components.csomagfigyelo.const import DOMAIN
from custom_components.csomagfigyelo.parser import parse_mail
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .mails import MAILS
from .test_catch_up import TZ, Client, Response, entries, events, parcels_on_list, server, wait  # noqa: F401
from .test_integration import ALL, imap, mail, setup  # noqa: F401


@pytest.fixture
def odd_mails(monkeypatch):
    """The character set of the DPD mail is unknown, and the GLS mail cannot be processed."""
    fetch = Client.fetch

    async def fetch_odd(client, number, what):
        response = await fetch(client, number, what)
        if client.server.mails[int(number) - 1][0] == "dpd_today":
            response.lines[1] = response.lines[1].replace(b'charset="utf-8"', b'charset="x-unknown"')
        return response

    def parse(sender, *args):
        if "gls" in sender:
            raise ValueError("odd mail")
        return parse_mail(sender, *args)

    monkeypatch.setattr(Client, "fetch", fetch_odd)
    monkeypatch.setattr("custom_components.csomagfigyelo.manager.parse_mail", parse)


@pytest.mark.parametrize(("clock", "ig"), [("15:30", "15:50"), ("23:50", None), ("24:00", None), ("99:99", None)])
def test_strange_times(clock, ig):
    sender, subject, text = MAILS["eo_late"]
    update = parse_mail(sender, subject, text.replace("15:30", clock), datetime(2027, 1, 15, 8, 0, tzinfo=TZ))
    assert (update["allapot"], update.get("ig")) == ("ma_erkezik", ig)


async def test_at_startup(hass: HomeAssistant, imap, odd_mails):  # noqa: F811
    """The mails that came before the entry was ready are processed during its setup."""
    assert await async_setup_component(hass, DOMAIN, {})
    await mail(hass, imap, "gls_today")
    await mail(hass, imap, "fox_ready")
    await setup(hass, imap)
    assert hass.states.get(ALL).state == "1"


async def test_missed_mails(hass: HomeAssistant, server, entries, events, freezer, odd_mails):  # noqa: F811
    parcels, account = entries
    await wait(hass, freezer, 60)
    state = parcels.runtime_data.catch_up.state[account.entry_id]
    before = state["eddig"]
    for name in ("dpd_today", "gls_today", "fox_ready", "mpl_today"):
        server.add(name)
    await wait(hass, freezer, 340)
    assert parcels_on_list(hass) == {"Foxpost": "atveheto", "MPL": "ma_erkezik"}
    assert sorted(events) == [("Foxpost", "atveheto"), ("MPL", "ma_erkezik")]
    assert state["eddig"] > before  # it is not stuck at the odd ones


async def test_old_mails(hass: HomeAssistant, server, entries, odd_mails, monkeypatch):  # noqa: F811
    async def select(client, folder):  # the same mails in both folders
        return Response("OK", [])

    monkeypatch.setattr(Client, "select", select)
    for name in ("dpd_today", "gls_today", "fox_ready"):
        server.add(name)
    with patch("custom_components.csomagfigyelo.persistent_notification.async_create") as notify:
        result = await hass.services.async_call(DOMAIN, "regi_levelek", {"napok": 5}, blocking=True, return_response=True)
    assert result == {"levelek": 1, "csomagok": 1, "feladott": 0, "kihagyott": 2}
    assert notify.call_args.args[1].endswith("van a listán. 2 levelet hiba miatt kihagytam, a részletek a naplóban vannak.")
