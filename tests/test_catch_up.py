"""Mails that the IMAP integration skips, with the real one on a made-up server."""
from collections import namedtuple
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import format_datetime
import re
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

try:  # Home Assistant's own test package, from 2026.11
    from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
except ImportError:
    from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.csomagfigyelo.const import DOMAIN, EVENT_PARCEL

from .mails import MAILS

TZ = ZoneInfo("Europe/Budapest")
ALL = "sensor.csomagfigyelo_parcels"
Response = namedtuple("Response", "result lines")


class Server:
    """A mailbox. Every connection is a new client."""

    def __init__(self):
        self.mails = []
        self.read_back = 0
        self.down = False
        self.long = False

    def add(self, name, when=None):
        self.mails.append((name, when or datetime.now(TZ)))

    async def connect(self, data):
        if self.down:
            raise TimeoutError
        return Client(self)


class Client:
    def __init__(self, server):
        self.server = server
        self.protocol = Mock()  # Home Assistant closes its transport, from 2026.12

    def has_capability(self, name):
        return False  # so it polls

    def has_pending_idle(self):
        return False

    async def noop(self):
        if self.server.down:
            raise TimeoutError

    async def stop_wait_server_push(self):
        pass

    async def close(self):
        pass

    async def logout(self):
        pass

    async def select(self, folder):
        assert folder == "Csomag"  # nothing else is watched
        self.server.read_back += 1
        return Response("OK", [])

    async def search(self, criteria, charset=None):
        term = re.search(r'FROM "(.+?)"', criteria)
        hits = [
            str(n) for n, (name, _) in enumerate(self.server.mails, 1)
            if (term[1] in (MAILS[name][0], MAILS[name][0].split("@")[1]) if term else "SUBJECT" not in criteria)
        ]
        return Response("OK", [" ".join(hits).encode(), b"done"] if hits else [b"done"])

    async def fetch(self, number, what):
        assert what == "BODY.PEEK[]"  # must not mark it as read
        name, when = self.server.mails[int(number) - 1]
        mail = EmailMessage()
        mail["From"], mail["Subject"], text = MAILS[name]
        mail["Message-ID"], mail["Date"] = f"<{number}@x>", format_datetime(when)
        mail.set_content("<p></p>" * 400 + text if self.server.long else text)
        return Response("OK", [b"1 FETCH", mail.as_bytes(), b")"])


@pytest.fixture
async def server(hass: HomeAssistant, freezer):
    await hass.config.async_set_time_zone("Europe/Budapest")
    freezer.move_to(datetime(2027, 1, 15, 8, 0, tzinfo=TZ))
    made_up = Server()
    with (
        patch("homeassistant.components.imap.connect_to_server", made_up.connect),
        patch("homeassistant.components.imap.coordinator.connect_to_server", made_up.connect),
    ):
        yield made_up


@pytest.fixture
async def entries(hass: HomeAssistant, server):
    imap = MockConfigEntry(domain="imap", title="minta@example.com", data={
        "server": "imap.example.com", "port": 993, "username": "minta@example.com", "password": "x",
        "charset": "utf-8", "folder": "Csomag", "search": "UnSeen UnDeleted",
    })
    imap.add_to_hass(hass)
    parcels = MockConfigEntry(domain=DOMAIN, title="Csomagfigyelő", data={"imap_entries": [imap.entry_id]})
    parcels.add_to_hass(hass)
    for entry in (parcels, imap):
        if entry.state is ConfigEntryState.NOT_LOADED:
            assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert imap.state is ConfigEntryState.LOADED
    yield parcels, imap
    for entry in (parcels, imap):
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.fixture
def events(hass: HomeAssistant):
    seen = []
    hass.bus.async_listen(EVENT_PARCEL, callback(lambda e: seen.append((e.data["futar"], e.data["allapot"]))))
    return seen


async def wait(hass, freezer, seconds):
    """Time passes in steps, as the polling needs it."""
    for _ in range(0, seconds, 10):
        freezer.tick(10)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done(wait_background_tasks=True)


def parcels_on_list(hass):
    return {i["futar"]: i["allapot"] for i in hass.states.get(ALL).attributes["csomagok"]}


async def test_mails_between_two_checks(hass: HomeAssistant, server, entries, events, freezer):
    await wait(hass, freezer, 60)
    for name in ("gls_today", "fox_ready", "dpd_today"):
        server.add(name)
    await wait(hass, freezer, 10)
    assert parcels_on_list(hass) == {"DPD": "ma_erkezik"}  # the latest one only
    await wait(hass, freezer, 330)
    assert parcels_on_list(hass) == {"DPD": "ma_erkezik", "GLS": "ma_erkezik", "Foxpost": "atveheto"}
    assert sorted(events) == [("DPD", "ma_erkezik"), ("Foxpost", "atveheto"), ("GLS", "ma_erkezik")]


async def test_mails_while_not_running(hass: HomeAssistant, server, entries, events, freezer):
    parcels, imap = entries
    server.add("dpd_today")
    await wait(hass, freezer, 60)
    for entry in entries:
        assert await hass.config_entries.async_unload(entry.entry_id)
    for name in ("gls_today", "fox_way", "fox_ready", "allegro_bought"):
        freezer.tick(600)
        server.add(name)
    freezer.tick(3600)
    for entry in entries:
        assert await hass.config_entries.async_setup(entry.entry_id)
    await wait(hass, freezer, 60)
    assert parcels_on_list(hass) == {"DPD": "ma_erkezik", "GLS": "ma_erkezik", "Foxpost": "atveheto"}
    # one event for a parcel, about its latest state, and none again about DPD
    assert sorted(events) == [("DPD", "ma_erkezik"), ("Foxpost", "atveheto"), ("GLS", "ma_erkezik")]


async def test_not_too_often_and_nothing_twice(hass: HomeAssistant, server, entries, events, freezer):
    await wait(hass, freezer, 60)
    server.read_back = 0
    for _ in range(12):
        server.add("gls_today")
        await wait(hass, freezer, 50)
    assert server.read_back <= 2
    await wait(hass, freezer, 600)
    done = server.read_back
    await wait(hass, freezer, 1800)
    assert server.read_back == done  # no new mail, no connection
    assert events == [("GLS", "ma_erkezik")]


async def test_taken_off_and_forgotten_parcel_stays_off(hass: HomeAssistant, server, entries, freezer):
    parcels, _ = entries
    server.add("gls_today")
    await wait(hass, freezer, 60)
    parcels.runtime_data.book.parcels.clear()
    server.add("dpd_today")
    await wait(hass, freezer, 400)
    assert parcels_on_list(hass) == {"DPD": "ma_erkezik"}


async def test_older_than_the_integration_is_left_alone(hass: HomeAssistant, server, entries, freezer):
    server.add("fox_ready", datetime.now(TZ) - timedelta(hours=3))
    server.add("gls_today", datetime.now(TZ) + timedelta(seconds=5))
    await wait(hass, freezer, 400)
    assert parcels_on_list(hass) == {"GLS": "ma_erkezik"}


async def test_tries_again_after_an_error(hass: HomeAssistant, server, entries, freezer):
    parcels, imap = entries
    await wait(hass, freezer, 60)
    account = parcels.runtime_data.catch_up.state[imap.entry_id]
    server.add("gls_today")
    server.add("dpd_today")
    await wait(hass, freezer, 10)
    before = account["eddig"]
    server.down = True
    await wait(hass, freezer, 900)
    assert account["eddig"] == before
    assert parcels_on_list(hass) == {"DPD": "ma_erkezik"}
    server.down = False
    await wait(hass, freezer, 3600)
    assert parcels_on_list(hass) == {"DPD": "ma_erkezik", "GLS": "ma_erkezik"}


async def test_number_missing_from_a_cut_mail(hass: HomeAssistant, server, entries, events, freezer):
    """Without the template only the beginning of the mail comes, and Foxpost writes the number at its end."""
    await wait(hass, freezer, 60)
    server.add("fox_way")
    await wait(hass, freezer, 400)
    assert parcels_on_list(hass) == {"Foxpost": "uton"}
    server.long = True
    server.add("fox_ready")
    await wait(hass, freezer, 400)
    parcels = hass.states.get(ALL).attributes["csomagok"]
    assert [(p["id"], p["allapot"], p["hely"]) for p in parcels] == [("CLFOX100000000000001", "atveheto", "FOXPOST A-BOX Minta utca")]
    assert events == [("Foxpost", "uton"), ("Foxpost", "atveheto")]


async def test_mail_that_imap_does_not_tell_about(hass: HomeAssistant, server, entries, freezer):
    """It drops the too large events, for example."""
    await wait(hass, freezer, 60)
    with patch("homeassistant.components.imap.coordinator.MAX_EVENT_DATA_BYTES", 10):
        server.add("fox_ready")
        await wait(hass, freezer, 60)
        assert parcels_on_list(hass) == {}
        await wait(hass, freezer, 3700)
    assert parcels_on_list(hass) == {"Foxpost": "atveheto"}
