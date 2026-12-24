"""Config flow, mails through the IMAP event, actions."""
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.template import Template

try:  # Home Assistant's own test package, from 2026.11
    from pytest_homeassistant.common import MockConfigEntry, MockModule, mock_integration
except ImportError:
    from pytest_homeassistant_custom_component.common import MockConfigEntry, MockModule, mock_integration

from custom_components.csomagfigyelo.const import (
    CARD_URL, DOMAIN, EVENT_PARCEL, EVENT_SENT, IMAP_TEMPLATE, OLD_IMAP_TEMPLATE, VERSION,
)

from .mails import MAILS

TZ = ZoneInfo("Europe/Budapest")
TODAY = "sensor.csomagfigyelo_parcels_arriving_today"
ALL = "sensor.csomagfigyelo_parcels"


@pytest.fixture
async def imap(hass: HomeAssistant, freezer):
    await hass.config.async_set_time_zone("Europe/Budapest")
    freezer.move_to(datetime(2027, 1, 15, 8, 0, tzinfo=TZ))
    entry = MockConfigEntry(domain="imap", title="minta@example.com", data={"server": "imap.example.com"})
    entry.add_to_hass(hass)
    return entry


async def setup(hass, imap, **extra):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "imap"})
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"imap_entries": [imap.entry_id], "setup_imap": False, "show_codes": False, **extra}
    )
    await hass.async_block_till_done()
    return result


async def mail(hass, imap, name, **extra):
    sender, subject, text = MAILS[name]
    hass.bus.async_fire(
        "imap_content",
        {"entry_id": imap.entry_id, "sender": sender, "subject": subject, "text": text, "date": datetime.now(TZ), **extra},
    )
    await hass.async_block_till_done()


async def test_needs_imap(hass: HomeAssistant):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "imap"})
    assert flow["type"] is FlowResultType.ABORT and flow["reason"] == "no_imap"


async def test_mail_to_sensor(hass: HomeAssistant, imap):
    events = []
    hass.bus.async_listen(EVENT_PARCEL, callback(lambda e: events.append(e.data)))
    assert (await setup(hass, imap))["type"] is FlowResultType.CREATE_ENTRY
    assert hass.states.get(TODAY).state == "0"
    await mail(hass, imap, "gls_today")
    state = hass.states.get(TODAY)
    assert state.state == "1"
    assert state.attributes["osszefoglalo"] == "GLS (11:00–14:00)"
    assert hass.states.get("binary_sensor.csomagfigyelo_parcel_arrives_today").state == "on"
    await mail(hass, imap, "gls_today")
    assert [(e["futar"], e["allapot"]) for e in events] == [("GLS", "ma_erkezik")]


async def test_other_mailbox_and_custom_text(hass: HomeAssistant, imap):
    await setup(hass, imap)
    await mail(hass, imap, "gls_today", entry_id="masik")
    assert hass.states.get(ALL).state == "0"
    # the cut text is useless, the template's result has it all
    await mail(hass, imap, "dpd_today", text="<html><he", custom=MAILS["dpd_today"][2])
    assert hass.states.get(TODAY).attributes["osszefoglalo"] == "DPD (14:32–15:32)"


async def test_old_mail_is_not_news(hass: HomeAssistant, imap):
    events = []
    hass.bus.async_listen(EVENT_PARCEL, callback(lambda e: events.append(e.data)))
    await setup(hass, imap)
    await mail(hass, imap, "fox_ready", date=datetime(2027, 1, 14, 9, 0, tzinfo=TZ))
    assert hass.states.get("sensor.csomagfigyelo_parcels_to_pick_up").state == "1"
    assert events == []


async def test_template(hass: HomeAssistant):
    text = "<html><head><style>" + "p{color:red}\n" * 2000 + "</style></head>" + "<!-- x -->" * 3000 + MAILS["gls_survey"][2]
    result = Template(IMAP_TEMPLATE, hass).async_render({"text": text}, parse_result=True)
    assert "parcel_id=1234567890" in result and "shippingRole=consignee" in result
    assert "color" not in result and "<" not in result and len(result) < 8001


async def test_sets_up_imap_once(hass: HomeAssistant, imap):
    await setup(hass, imap, setup_imap=True)
    assert imap.data["custom_event_data_template"] == IMAP_TEMPLATE
    own = MockConfigEntry(domain="imap", title="b", data={"custom_event_data_template": "sajat"})
    own.add_to_hass(hass)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"imap_entries": [own.entry_id], "setup_imap": True, "show_codes": True}
    )
    await hass.async_block_till_done()
    assert own.data["custom_event_data_template"] == "sajat"


async def test_actions(hass: HomeAssistant, imap):
    await setup(hass, imap)
    await hass.services.async_call(DOMAIN, "teszt", blocking=True)
    assert hass.states.get(TODAY).state == "1"
    await hass.services.async_call(DOMAIN, "atvettem", {"id": "1000000001"}, blocking=True)
    assert hass.states.get(ALL).state == "0"
    await hass.services.async_call(DOMAIN, "teszt", blocking=True)  # again, after it was ticked off
    assert hass.states.get(TODAY).state == "1"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "atvettem", {"id": "nincs"}, blocking=True)


async def test_mailbox_deleted_and_added_again(hass: HomeAssistant, imap):
    mock_integration(hass, MockModule("imap"))  # the real one needs a package that is not installed here
    await setup(hass, imap)
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, "missing_imap") is None
    await hass.config_entries.async_remove(imap.entry_id)
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, "missing_imap")

    again = MockConfigEntry(domain="imap", title="minta@example.com", data={"server": "imap.example.com"})
    again.add_to_hass(hass)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["data_schema"]({})["imap_entries"] == []  # the deleted one is not offered
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"imap_entries": [again.entry_id], "setup_imap": False, "show_codes": False}
    )
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, "missing_imap") is None
    await mail(hass, again, "gls_today")
    assert hass.states.get(TODAY).state == "1"


async def test_last_mailbox_deleted(hass: HomeAssistant, imap):
    """The warning can be cleared without another mailbox."""
    mock_integration(hass, MockModule("imap"))
    await setup(hass, imap)
    await hass.config_entries.async_remove(imap.entry_id)
    await hass.async_block_till_done()
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, "missing_imap")
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(flow["flow_id"], {"show_codes": False})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert issues.async_get_issue(DOMAIN, "missing_imap") is None


async def test_a_mailbox_has_to_be_selected(hass: HomeAssistant, imap):
    await setup(hass, imap)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"imap_entries": [], "setup_imap": False, "show_codes": False}
    )
    assert result["errors"] == {"imap_entries": "no_account"}


async def test_forwarded_mail(hass: HomeAssistant, imap):
    await setup(hass, imap)
    sender, subject, text = MAILS["gls_today"]
    forwarded = {"sender": "en@example.com", "subject": f"Fwd: {subject}", "text": f"Feladó: GLS <{sender}> {subject} {text}"}
    await mail(hass, imap, "gls_today", **forwarded)
    assert hass.states.get(ALL).state == "0"
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, "unknown_forwarder").translation_placeholders == {"address": "en@example.com"}

    entry = hass.config_entries.async_entries(DOMAIN)[0]
    form = {"imap_entries": [imap.entry_id], "setup_imap": False, "show_codes": False}
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(flow["flow_id"], {**form, "forwarders": ["en"]})
    assert result["errors"] == {"forwarders": "invalid_address"}
    await hass.config_entries.options.async_configure(flow["flow_id"], {**form, "forwarders": [" En@Example.com "]})
    await hass.async_block_till_done()
    assert entry.options["forwarders"] == ["en@example.com"]
    assert issues.async_get_issue(DOMAIN, "unknown_forwarder") is None
    await mail(hass, imap, "gls_today", **forwarded)
    assert hass.states.get(ALL).state == "1"


async def test_card_served(hass: HomeAssistant, hass_client, imap):
    await setup(hass, imap)
    resp = await (await hass_client()).get(CARD_URL)
    assert resp.status == 200


async def test_mail_before_the_entry_is_ready(hass: HomeAssistant, imap):
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, DOMAIN, {})
    await mail(hass, imap, "gls_today")
    await setup(hass, imap)
    assert hass.states.get(TODAY).state == "1"
    await mail(hass, imap, "dpd_today")
    assert hass.states.get(TODAY).state == "2"


async def test_sent_parcel_is_separate(hass: HomeAssistant, imap):
    incoming, sent = [], []
    hass.bus.async_listen(EVENT_PARCEL, callback(lambda e: incoming.append(e.data)))
    hass.bus.async_listen(EVENT_SENT, callback(lambda e: sent.append(e.data)))
    await setup(hass, imap)
    await mail(hass, imap, "vinted_code")
    await mail(hass, imap, "fox_dropped")
    assert hass.states.get(ALL).state == "0"
    state = hass.states.get("sensor.csomagfigyelo_sent_parcels")
    assert state.state == "1" and state.attributes["osszefoglalo"] == "Kék sapka: Feladva"
    assert incoming == [] and [e["allapot"] for e in sent] == ["feladando", "feladva"]
    await hass.services.async_call(DOMAIN, "atvettem", {"id": "CLFOX100000000000009"}, blocking=True)
    assert hass.states.get("sensor.csomagfigyelo_sent_parcels").state == "0"


async def test_template_keeps_the_original_sender(hass: HomeAssistant):
    text = "Feladó: GLS <noreply@gls-hungary.com> <b class='x'>Tárgy</b>"
    assert Template(IMAP_TEMPLATE, hass).async_render({"text": text}).split() == ["Feladó:", "GLS", "<noreply@gls-hungary.com>", "Tárgy"]


async def test_updates_the_old_template(hass: HomeAssistant, imap):
    await setup(hass, imap, setup_imap=True)
    hass.config_entries.async_update_entry(imap, data={**imap.data, "custom_event_data_template": OLD_IMAP_TEMPLATE})
    await hass.config_entries.async_reload(hass.config_entries.async_entries(DOMAIN)[0].entry_id)
    await hass.async_block_till_done()
    assert imap.data["custom_event_data_template"] == IMAP_TEMPLATE


async def test_old_mails(hass: HomeAssistant, imap, monkeypatch):
    """In both folders, each mail once, in the order they came, without notifications."""
    from collections import namedtuple
    from email.message import EmailMessage
    from email.utils import format_datetime

    from homeassistant.components.imap import coordinator

    Response = namedtuple("Response", "result lines")

    def raw(name, when):
        sender, subject, text = MAILS[name]
        mail = EmailMessage()
        mail["From"], mail["Subject"], mail["Message-ID"] = sender, subject, f"<{name}@x>"
        mail["Date"] = format_datetime(when)
        mail.set_content(text)
        return mail.as_bytes()

    now = datetime.now(TZ)
    today, before = now.replace(hour=7), now.replace(day=13)
    folders = {
        "Csomag": [("gls_today", today)],
        "INBOX": [("gls_today", today), ("dpd_done", today), ("dpd_new", before), ("fox_ready", before),
                  ("allegro_mpl_ready", before)],
    }
    asked, closed = [], []

    class Client:
        async def select(self, folder):
            self.mails = folders[folder]
            return Response("OK", [])

        async def search(self, criteria, charset=None):
            asked.append(criteria)
            # like Gmail: only a whole address or a whole domain is found
            term = criteria.split('"')[1]
            hits = [str(n) for n, (name, _) in enumerate(self.mails, 1) if term in (MAILS[name][0], MAILS[name][0].split("@")[1])]
            return Response("OK", [" ".join(hits).encode(), b"done"] if hits else [b"done"])

        async def fetch(self, number, what):
            assert what == "BODY.PEEK[]"  # must not mark it as read
            return Response("OK", [b"1 FETCH", raw(*self.mails[int(number) - 1]), b")"])

        async def logout(self):
            closed.append(True)

    async def connect(data):
        return Client()

    monkeypatch.setattr(coordinator, "connect_to_server", connect)
    hass.config_entries.async_update_entry(imap, data={**imap.data, "folder": "Csomag"})
    events = []
    hass.bus.async_listen(EVENT_PARCEL, callback(lambda e: events.append(e.data)))
    await setup(hass, imap)
    result = await hass.services.async_call(DOMAIN, "regi_levelek", {"napok": 5}, blocking=True, return_response=True)
    assert result == {"levelek": 5, "csomagok": 4, "feladott": 0, "kihagyott": 0}
    assert hass.states.get(TODAY).attributes["osszefoglalo"] == "GLS (11:00–14:00)"
    assert asked[0].startswith("SINCE 10-Jan-2027 ") and closed and events == []

    async def fail(data):
        raise TimeoutError

    monkeypatch.setattr(coordinator, "connect_to_server", fail)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "regi_levelek", blocking=True)


async def test_whose_parcel_it_is(hass: HomeAssistant, imap):
    """Every parcel and event has the mailbox that the mail came to."""
    other = MockConfigEntry(domain="imap", title="Masik", data={"server": "imap.example.com", "username": "masik@example.com"})
    other.add_to_hass(hass)
    events = []
    hass.bus.async_listen(EVENT_PARCEL, callback(lambda e: events.append((e.data["futar"], e.data["postafiokok"]))))
    await setup(hass, imap, imap_entries=[imap.entry_id, other.entry_id])
    await mail(hass, imap, "gls_today")
    await mail(hass, other, "dpd_today")
    assert events == [("GLS", ["minta@example.com"]), ("DPD", ["masik@example.com"])]
    state = hass.states.get(ALL)
    assert state.attributes["postafiokok"] == ["minta@example.com", "masik@example.com"]
    await mail(hass, other, "gls_today")  # both of them got the mail
    boxes = {i["futar"]: i["postafiokok"] for i in hass.states.get(ALL).attributes["csomagok"]}
    assert boxes == {"GLS": ["minta@example.com", "masik@example.com"], "DPD": ["masik@example.com"]}

    await hass.services.async_call(DOMAIN, "teszt", blocking=True)  # on everybody's card
    (item,) = [i for i in hass.states.get(ALL).attributes["csomagok"] if i["felado"] == "Teszt webshop"]
    assert sorted(item["postafiokok"]) == ["masik@example.com", "minta@example.com"]
    assert events[-1][0] == "GLS" and len(events[-1][1]) == 2
