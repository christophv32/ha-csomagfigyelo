"""Microsoft 365: sign-in, reading the mailbox, errors. Everything here is made up."""
from datetime import datetime, timedelta
import json
import re
import time
from unittest.mock import patch
from urllib.parse import quote
from zoneinfo import ZoneInfo

import jwt
import pytest

from homeassistant import config_entries
from homeassistant.components.application_credentials import ClientCredential, async_import_client_credential
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_entry_oauth2_flow, issue_registry as ir
from homeassistant.setup import async_setup_component

try:  # Home Assistant's own test package, from 2026.11
    from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
except ImportError:
    from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.csomagfigyelo.const import DOMAIN, EVENT_PARCEL
from custom_components.csomagfigyelo.diagnostics import async_get_config_entry_diagnostics
from custom_components.csomagfigyelo.m365 import UPDATE_INTERVAL
from custom_components.csomagfigyelo.parser import html_to_text, parse_mail

from .mails import MAILS

TZ = ZoneInfo("Europe/Budapest")
NOW = datetime(2027, 1, 15, 8, 0, tzinfo=TZ)
TENANT = "minta.example"
TOKEN_URL = f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token"
MESSAGES = "https://graph.microsoft.com/v1.0/me/messages"
LIST = re.compile(re.escape(MESSAGES) + r"\?")
ALL = "sensor.csomagfigyelo_parcels"


def id_token(oid="felhasznalo"):
    return jwt.encode({"tid": "berlo", "oid": oid, "preferred_username": "maria@minta.example"}, "x" * 32, algorithm="HS256")


def token(**extra):
    return {"access_token": "hozzaferes", "refresh_token": "frissito", "expires_in": 3600, "expires_at": time.time() + 3600, **extra}


def message(key, name, when, folder="inbox", **extra):
    sender, subject, _ = MAILS[name]
    return {
        "id": key, "subject": subject, "from": {"emailAddress": {"address": sender}}, "parentFolderId": folder,
        "receivedDateTime": f"{when.astimezone(ZoneInfo('UTC')):%Y-%m-%dT%H:%M:%SZ}", "isDraft": False, **extra,
    }


def serve(mock, messages, bodies=None):
    """A mailbox with these mails; ``bodies`` maps the id of a mail to a name in MAILS."""
    mock.clear_requests()
    for name in ("junkemail", "sentitems", "drafts", "outbox"):
        mock.get(re.compile(rf"https://graph\.microsoft\.com/v1\.0/me/mailFolders/{name}\b"), json={"id": name})
    for key, name in (bodies or {}).items():
        mock.get(re.compile(re.escape(f"{MESSAGES}/{key}?")), json={"body": {"content": f"<html><p>{MAILS[name][2]}</p></html>"}})
    mock.get(LIST, json={"value": messages})


def requested(mock):
    """Ids of the mails whose text was read."""
    return [url.path.rsplit("/", 1)[-1] for _, url, *_ in mock.mock_calls if "/messages/" in url.path]


async def save_credentials(hass):
    await async_import_client_credential(hass, DOMAIN, ClientCredential("ugyfel", "titok"), "teszt")


@pytest.fixture
def expected_lingering_timers(request) -> bool:
    """Home Assistant writes the credentials that are saved during a test to the disk a little later."""
    return "no_credentials" in request.keywords


@pytest.fixture(autouse=True)
async def credentials(hass: HomeAssistant, freezer, request):
    await hass.config.async_set_time_zone("Europe/Budapest")
    freezer.move_to(NOW)
    assert await async_setup_component(hass, "application_credentials", {})
    if "no_credentials" not in request.keywords:
        await save_credentials(hass)


def linked(hass, **data):
    entry = MockConfigEntry(
        domain=DOMAIN, title="Csomagfigyelő",
        data={"auth_implementation": "teszt", "token": token(), "tenant": TENANT,
              "m365_account": "berlo.felhasznalo", "m365_name": "maria@minta.example", **data},
        options={"imap_entries": [], "setup_imap": True, "show_codes": False},
    )
    entry.add_to_hass(hass)
    return entry


async def start(hass, entry):
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def next_check(hass, freezer, after=UPDATE_INTERVAL):
    freezer.tick(after + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def sign_in(hass, client_factory, mock, flow_id, oid="felhasznalo"):
    """The part that happens on Microsoft's page."""
    state = config_entry_oauth2_flow._encode_jwt(
        hass, {"flow_id": flow_id, "redirect_uri": "https://example.com/auth/external/callback"}
    )
    # Home Assistant does this when its server starts, which may be later than this client
    hass.http.app._router.freeze = lambda: None
    client = await client_factory()
    assert (await client.get(f"/auth/external/callback?code=kod&state={state}")).status == 200
    mock.post(TOKEN_URL, json={"access_token": "hozzaferes", "refresh_token": "frissito", "expires_in": 3600, "id_token": id_token(oid)})
    return await hass.config_entries.flow.async_configure(flow_id)


async def to_microsoft(hass, result):
    """Fill in the tenant (and pick the only credentials, if asked)."""
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"tenant": f" {TENANT.upper()} "})
    if result["type"] is FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"implementation": "teszt"})
    return result


@pytest.fixture
def with_host():
    """The sign-in needs the address that the browser uses."""
    with patch(
        "homeassistant.helpers.config_entry_oauth2_flow.LocalOAuth2Implementation.redirect_uri",
        "https://example.com/auth/external/callback",
    ):
        yield


async def test_sign_in(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, with_host):
    serve(aioclient_mock, [])
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert flow["type"] is FlowResultType.MENU
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "m365"})
    wrong = await hass.config_entries.flow.async_configure(flow["flow_id"], {"tenant": "https://minta/../x"})
    assert wrong["errors"] == {"tenant": "invalid_tenant"}
    result = await to_microsoft(hass, flow)
    assert result["type"] is FlowResultType.EXTERNAL_STEP
    assert result["url"].startswith(f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/authorize?")
    assert "Mail.Read" in result["url"] and "Write" not in result["url"] and "Send" not in result["url"]

    result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result["flow_id"])
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["m365_name"] == "maria@minta.example" and result["data"]["tenant"] == TENANT
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(ALL).state == "0"


async def start_flow(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})


async def without_credentials(hass, choice="m365", answer=None):
    """Home Assistant asks for the credentials when it gets this abort, and the flow is gone."""
    flow = await start_flow(hass)
    assert flow["step_id"] == "user"
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": choice})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"tenant": TENANT} if answer is None else answer)
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "missing_credentials")


@pytest.mark.no_credentials
@pytest.mark.parametrize(("choice", "answer", "tenant"), [("m365", None, TENANT), ("outlook", {}, "consumers")])
async def test_goes_on_after_the_credentials(hass: HomeAssistant, with_host, choice, answer, tenant):
    await without_credentials(hass, choice, answer)
    assert (await start_flow(hass))["step_id"] == "user"  # nothing has been saved yet
    await save_credentials(hass)
    for _ in range(2):  # closing the window does not lose it
        flow = await start_flow(hass)
        assert flow["step_id"] == "credentials_saved"
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "sign_in"})
    if result["type"] is FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"implementation": "teszt"})
    assert result["url"].startswith(f"https://login.microsoftonline.com/{tenant}/")
    assert (await start_flow(hass))["step_id"] == "user"


@pytest.mark.no_credentials
async def test_start_over_and_timeout(hass: HomeAssistant, freezer):
    await without_credentials(hass)
    await save_credentials(hass)
    flow = await start_flow(hass)
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "start_over"})
    assert flow["step_id"] == "user"
    hass.data["csomagfigyelo_unfinished"] = TENANT, time.time() + 60
    assert (await start_flow(hass))["step_id"] == "credentials_saved"
    freezer.tick(61)
    assert (await start_flow(hass))["step_id"] == "user"


async def test_personal_account(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, with_host):
    """It has no tenant, so it is not asked for."""
    serve(aioclient_mock, [message("a", "gls_today", NOW)], {"a": "gls_today"})
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "outlook"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    if result["type"] is FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"implementation": "teszt"})
    assert result["url"].startswith("https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize?")
    aioclient_mock.post(TOKEN_URL.replace(TENANT, "consumers"), json={
        "access_token": "hozzaferes", "refresh_token": "frissito", "expires_in": 3600, "id_token": id_token(),
    })
    result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result["flow_id"])
    assert result["type"] is FlowResultType.CREATE_ENTRY and result["data"]["tenant"] == "consumers"
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(ALL).state == "1"


async def test_account_without_mailbox(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, with_host):
    aioclient_mock.get(LIST, status=404, json={"error": {"code": "MailboxNotEnabledForRESTAPI"}})
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "m365"})
    result = await to_microsoft(hass, flow)
    result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result["flow_id"])
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "no_mailbox")
    assert "MailboxNotEnabledForRESTAPI" in result["description_placeholders"]["error"]


async def test_reads_only_what_it_needs(hass: HomeAssistant, aioclient_mock):
    events = []
    hass.bus.async_listen(EVENT_PARCEL, lambda e: events.append(e.data["futar"]))
    serve(aioclient_mock, [
        message("a", "gls_info", NOW - timedelta(days=2)),
        message("b", "stranger", NOW - timedelta(hours=3)),
        message("c", "dpd_today", NOW - timedelta(hours=2), folder="junkemail"),
        message("d", "dpd_today", NOW - timedelta(hours=2), isDraft=True),
        message("e", "gls_today", NOW - timedelta(hours=1), folder="sajat mappa"),
    ], {"a": "gls_info", "e": "gls_today"})
    await start(hass, linked(hass))
    assert requested(aioclient_mock) == ["a", "e"]
    state = hass.states.get(ALL)
    assert (state.state, state.attributes["osszefoglalo"]) == ("1", "GLS (11:00–14:00)")
    assert events == ["GLS"]  # the mail of two days ago is not news
    assert all(headers["Authorization"] == "Bearer hozzaferes" for *_, headers in aioclient_mock.mock_calls)


async def test_new_mail_and_restart(hass: HomeAssistant, aioclient_mock, freezer):
    first = message("a", "gls_today", NOW - timedelta(minutes=1))
    serve(aioclient_mock, [first], {"a": "gls_today"})
    entry = linked(hass)
    await start(hass, entry)

    serve(aioclient_mock, [first, message("b", "dpd_today", NOW + timedelta(minutes=1))], {"a": "gls_today", "b": "dpd_today"})
    await next_check(hass, freezer)
    assert requested(aioclient_mock) == ["b"]
    assert hass.states.get(ALL).state == "2"

    # goes on from the last mail, and the list is not lost by the reload
    serve(aioclient_mock, [])
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(ALL).state == "2"
    (query,) = [url.query["$filter"] for _, url, *_ in aioclient_mock.mock_calls if url.path.endswith("/messages")]
    assert query == "receivedDateTime ge 2027-01-15T06:51:00Z"  # 7:01 UTC minus the overlap


async def test_pages(hass: HomeAssistant, aioclient_mock):
    serve(aioclient_mock, [], {"a": "gls_today", "b": "dpd_today"})
    link = f"{MESSAGES}?%24skip=100&x=1"
    aioclient_mock._mocks.pop()
    aioclient_mock.get(re.compile(re.escape(MESSAGES) + r"\?.*skip=100"), json={"value": [message("b", "dpd_today", NOW)]})
    aioclient_mock.get(LIST, json={"value": [message("a", "gls_today", NOW)], "@odata.nextLink": link})
    await start(hass, linked(hass))
    assert hass.states.get(ALL).state == "2"


async def test_token_is_not_sent_elsewhere(hass: HomeAssistant, aioclient_mock):
    serve(aioclient_mock, [])
    aioclient_mock._mocks.pop()
    aioclient_mock.get(LIST, json={"value": [], "@odata.nextLink": "https://example.com/v1.0/me/messages"})
    aioclient_mock.get("https://example.com/v1.0/me/messages", json={"value": []})
    await start(hass, linked(hass))
    assert all(url.host == "graph.microsoft.com" for _, url, *_ in aioclient_mock.mock_calls)


async def test_token_renewal_does_not_reload(hass: HomeAssistant, aioclient_mock, freezer):
    serve(aioclient_mock, [])
    entry = linked(hass)
    await start(hass, entry)
    serve(aioclient_mock, [message("a", "gls_today", NOW)], {"a": "gls_today"})
    aioclient_mock.post(TOKEN_URL, json=token(access_token="uj"))
    with patch.object(hass.config_entries, "async_reload") as reload:
        await next_check(hass, freezer, timedelta(hours=2))
    assert entry.data["token"]["access_token"] == "uj"
    assert hass.states.get(ALL).state == "1"
    reload.assert_not_called()


@pytest.mark.parametrize("where", ["renewal", "graph"])
async def test_expired_sign_in(hass: HomeAssistant, aioclient_mock, where):
    serve(aioclient_mock, [])
    if where == "renewal":
        aioclient_mock.post(TOKEN_URL, status=400, json={"error": "invalid_grant"})
        entry = linked(hass, token=token(expires_at=time.time() - 1))
    else:
        aioclient_mock.clear_requests()
        aioclient_mock.get(re.compile("https://graph.*"), status=401, json={"error": {"code": "InvalidAuthenticationToken"}})
        entry = linked(hass)
    await start(hass, entry)
    assert entry.state is ConfigEntryState.LOADED  # the list is still there
    (flow,) = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == config_entries.SOURCE_REAUTH


@pytest.mark.parametrize("status", [429, 503])
async def test_temporary_error(hass: HomeAssistant, aioclient_mock, freezer, status):
    aioclient_mock.get(re.compile("https://graph.*"), status=status)
    entry = linked(hass)
    await start(hass, entry)
    assert entry.state is ConfigEntryState.LOADED and not hass.config_entries.flow.async_progress()
    serve(aioclient_mock, [message("a", "gls_today", NOW)], {"a": "gls_today"})
    await next_check(hass, freezer)
    assert hass.states.get(ALL).state == "1"


async def test_only_the_users_own_forwarded_mails_are_read(hass: HomeAssistant, aioclient_mock):
    sender, subject, text = MAILS["gls_today"]
    MAILS["_forwarded"] = "", "", f"From: GLS &lt;{sender}&gt; Subject: {subject} {text}"
    mine, other = (
        message(key, "gls_today", NOW, subject=f"FW: {subject}", **{"from": {"emailAddress": {"address": address}}})
        for key, address in (("a", "Maria@Minta.example"), ("b", "csalo@gonosz.example"))
    )
    try:
        serve(aioclient_mock, [other], {"b": "_forwarded"})
        entry = linked(hass)
        await start(hass, entry)
        assert requested(aioclient_mock) == [] and hass.states.get(ALL).state == "0"
        await hass.config_entries.async_unload(entry.entry_id)
        serve(aioclient_mock, [mine], {"a": "_forwarded"})
        await start(hass, entry)
        assert requested(aioclient_mock) == ["a"] and hass.states.get(ALL).state == "1"
    finally:
        del MAILS["_forwarded"]


@pytest.mark.no_credentials
async def test_sign_in_again_without_credentials(hass: HomeAssistant, with_host):
    """The request stays there until the credentials are added, then it goes on."""
    entry = linked(hass)
    await start(hass, entry)
    (flow,) = hass.config_entries.flow.async_progress()
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert (result["step_id"], result["errors"]) == ("reauth_confirm", {"base": "credentials_first"})
    assert len(hass.config_entries.flow.async_progress()) == 1
    await save_credentials(hass)
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    if result["step_id"] == "pick_implementation":
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"implementation": "teszt"})
    assert result["type"] is FlowResultType.EXTERNAL_STEP


@pytest.mark.no_credentials
async def test_reconfigure_without_credentials(hass: HomeAssistant, with_host):
    entry = MockConfigEntry(domain=DOMAIN, title="Csomagfigyelő", data={}, options={"imap_entries": []})
    entry.add_to_hass(hass)
    await start(hass, entry)
    flow = await entry.start_reconfigure_flow(hass)
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "m365"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"tenant": TENANT})
    # not missing_credentials: after that Home Assistant would try to add the integration once more
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "credentials_first")
    await save_credentials(hass)
    assert (await entry.start_reconfigure_flow(hass))["step_id"] == "credentials_saved"


@pytest.mark.parametrize("status", [408, 429, 500])
async def test_token_service_is_busy(hass: HomeAssistant, aioclient_mock, freezer, status):
    serve(aioclient_mock, [])
    aioclient_mock.post(TOKEN_URL, status=status)
    await start(hass, linked(hass, token=token(expires_at=time.time() - 1)))
    # At 408 newer Home Assistant versions ask for a new sign-in themselves. The mailbox is
    # checked again all the same, and the needless request goes away with the first success.
    serve(aioclient_mock, [message("a", "gls_today", NOW)], {"a": "gls_today"})
    aioclient_mock.post(TOKEN_URL, json=token(access_token="uj"))
    await next_check(hass, freezer)
    assert hass.states.get(ALL).state == "1"
    assert not hass.config_entries.flow.async_progress()
    assert not [key for key in ir.async_get(hass).issues if "reauth" in key[1]]


async def test_nothing_is_saved_after_the_unload(hass: HomeAssistant, aioclient_mock):
    serve(aioclient_mock, [])
    entry = linked(hass)
    await start(hass, entry)
    manager = entry.runtime_data
    await hass.config_entries.async_unload(entry.entry_id)
    with patch.object(manager._store, "async_delay_save") as save:
        manager.async_test()
    save.assert_not_called()


@pytest.mark.no_credentials
async def test_two_windows(hass: HomeAssistant, with_host):
    """Each goes on with the tenant that it offered."""
    await without_credentials(hass)
    await save_credentials(hass)
    first, second = await start_flow(hass), await start_flow(hass)
    await hass.config_entries.flow.async_configure(second["flow_id"], {"next_step_id": "start_over"})
    hass.data["csomagfigyelo_unfinished"] = "masik.example", time.time() + 60
    result = await hass.config_entries.flow.async_configure(first["flow_id"], {"next_step_id": "sign_in"})
    if result["type"] is FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"implementation": "teszt"})
    assert result["url"].startswith(f"https://login.microsoftonline.com/{TENANT}/")


async def test_mailbox_changed_during_the_sign_in(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, with_host):
    serve(aioclient_mock, [])
    entry = linked(hass)
    await start(hass, entry)
    flow = await entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    if result["type"] is FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"implementation": "teszt"})

    async def changed(*_):
        hass.config_entries.async_update_entry(entry, data={**entry.data, "m365_account": "berlo.masik"})

    with patch("custom_components.csomagfigyelo.config_flow.check_mailbox", side_effect=changed):
        result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result["flow_id"])
    assert result["reason"] == "wrong_account"
    assert entry.data["m365_account"] == "berlo.masik"


async def test_old_mails(hass: HomeAssistant, aioclient_mock):
    """The action reads the earlier mails once more, without events, and leaves the regular check alone."""
    events = []
    hass.bus.async_listen(EVENT_PARCEL, lambda e: events.append(e.data["futar"]))
    serve(aioclient_mock, [])
    entry = linked(hass)
    await start(hass, entry)
    since = entry.runtime_data.m365_state.get("since")
    serve(aioclient_mock, [
        message("a", "gls_today", NOW - timedelta(hours=1)),
        message("b", "stranger", NOW - timedelta(hours=1)),
        message("c", "dpd_today", NOW - timedelta(minutes=30), folder="junkemail"),
    ], {"a": "gls_today"})
    result = await hass.services.async_call(DOMAIN, "regi_levelek", {"napok": 20}, blocking=True, return_response=True)
    assert result == {"levelek": 1, "csomagok": 1, "feladott": 0, "kihagyott": 0}
    assert requested(aioclient_mock) == ["a"] and events == []
    (query,) = [url.query["$filter"] for _, url, *_ in aioclient_mock.mock_calls if url.path.endswith("/messages")]
    assert query == "receivedDateTime ge 2026-12-26T07:00:00Z"
    assert entry.runtime_data.m365_state.get("since") == since


async def test_old_mails_when_microsoft_is_down(hass: HomeAssistant, aioclient_mock):
    serve(aioclient_mock, [])
    await start(hass, linked(hass))
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile("https://graph.*"), status=503)
    with pytest.raises(HomeAssistantError, match="Microsoft 365"):
        await hass.services.async_call(DOMAIN, "regi_levelek", {}, blocking=True)


async def test_deleted_credentials(hass: HomeAssistant, aioclient_mock):
    entry = linked(hass, auth_implementation="nincs")
    await start(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert len(hass.config_entries.flow.async_progress()) == 1


@pytest.mark.parametrize(("oid", "reason"), [("felhasznalo", "reauth_successful"), ("masik", "wrong_account")])
async def test_sign_in_again(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, with_host, oid, reason):
    serve(aioclient_mock, [])
    entry = linked(hass, token=token(access_token="regi"))
    await start(hass, entry)
    flow = await entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    if result["type"] is FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"implementation": "teszt"})
    assert result["url"].startswith(f"https://login.microsoftonline.com/{TENANT}/")
    result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result["flow_id"], oid)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["reason"] == reason
    assert entry.data["token"]["access_token"] == ("hozzaferes" if reason == "reauth_successful" else "regi")


async def test_added_to_an_imap_setup(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, with_host):
    serve(aioclient_mock, [message("a", "gls_today", NOW)], {"a": "gls_today"})
    imap = MockConfigEntry(domain="imap", title="minta@example.com", data={})
    imap.add_to_hass(hass)
    options = {"imap_entries": [imap.entry_id], "setup_imap": False, "show_codes": True}
    entry = MockConfigEntry(domain=DOMAIN, title="Csomagfigyelő", data={}, options=options)
    entry.add_to_hass(hass)
    await start(hass, entry)
    flow = await entry.start_reconfigure_flow(hass)
    assert flow["menu_options"] == ["m365", "outlook"]
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "m365"})
    result = await to_microsoft(hass, flow)
    result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result["flow_id"])
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["reason"] == "reconfigure_successful"
    assert entry.options == options
    assert hass.states.get(ALL).state == "1"
    sender, subject, text = MAILS["dpd_today"]
    hass.bus.async_fire("imap_content", {"entry_id": imap.entry_id, "sender": sender, "subject": subject, "text": text, "date": NOW})
    await hass.async_block_till_done()
    assert hass.states.get(ALL).state == "2"


async def test_settings_without_imap(hass: HomeAssistant, aioclient_mock):
    serve(aioclient_mock, [message("a", "fox_ready", NOW)], {"a": "fox_ready"})
    entry = linked(hass)
    await start(hass, entry)
    assert "kod" not in hass.states.get(ALL).attributes["csomagok"][0]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["description_placeholders"]["m365"] == "maria@minta.example"
    result = await hass.config_entries.options.async_configure(flow["flow_id"], {"show_codes": True})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert hass.states.get(ALL).attributes["csomagok"][0]["kod"] == "111222333"


def test_html_with_protected_links():
    """Microsoft 365 wraps the links, and the number of the parcel is only in the link."""
    sender, subject, _ = MAILS["gls_survey"]
    link = quote("https://q.example/?shippingRole=consignee&parcel_id=1234567890", safe="")
    raw = f'<style>a{{}}</style><p>Kedves Címzett!</p><a href="https://eur01.safelinks.protection.outlook.com/?url={link}&amp;data=x">Kitöltöm</a>'
    assert parse_mail(sender, subject, html_to_text(raw), NOW) == {
        "id": "1234567890", "allapot": "kezbesitve", "futar_kod": "gls",
    }


def test_forwarded_survey():
    """The number is only in the link, and that must survive the forwarding."""
    sender, subject, _ = MAILS["gls_survey"]
    raw = (f"<p>From: GLS &lt;{sender}&gt;<br>Subject: {subject}</p><p>Kedves Címzett!</p>"
           '<a href="https://q.example/?shippingRole=consignee&amp;parcel_id=1234567890">Kitöltöm</a>')
    update = parse_mail("maria@minta.example", f"FW: {subject}", html_to_text(raw), NOW, {"maria@minta.example"})
    assert (update["id"], update["allapot"]) == ("1234567890", "kezbesitve")
    shipper = parse_mail("maria@minta.example", f"FW: {subject}", html_to_text(raw.replace("consignee", "shipper")), NOW, {"maria@minta.example"})
    assert shipper is None


def test_forwarded_html():
    sender, subject, text = MAILS["fox_ready"]
    raw = f"<div><b>Feladó:</b> Foxpost &lt;{sender}&gt;<br><b>Tárgy:</b> {subject}<br></div><p>{text}</p>"
    update = parse_mail("maria@minta.example", f"FW: {subject}", html_to_text(raw), NOW, {"maria@minta.example"})
    assert (update["futar_kod"], update["kod"]) == ("foxpost", "111222333")


async def test_diagnostics(hass: HomeAssistant, aioclient_mock):
    """The entry holds the token and the address, and these must not get into a bug report."""
    serve(aioclient_mock, [message("a", "gls_today", NOW - timedelta(minutes=5))], {"a": "gls_today"})
    entry = linked(hass)
    await start(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["m365"] == {"last_update_success": True, "last_error": None, "read_until": "2027-01-15T06:55:00+00:00"}
    assert [p["allapot"] for p in result["parcels"]] == ["ma_erkezik"]
    text = json.dumps(result)
    assert not [v for v in ("hozzaferes", "frissito", TENANT, "berlo", "maria", "1234567890") if v in text]


async def test_unreadable_for_a_day(hass: HomeAssistant, aioclient_mock, freezer):
    def issues():
        return [i for (domain, i) in ir.async_get(hass).issues if domain == DOMAIN]

    serve(aioclient_mock, [], {})
    entry = linked(hass)
    await start(hass, entry)
    manager = entry.runtime_data
    manager.mailbox.last_update_success = False
    for _ in range(24):
        manager._check_m365()
        freezer.tick(3600)
    assert issues() == []
    manager._check_m365()
    assert issues() == ["unreadable_mailbox_m365"]
    manager.mailbox.last_update_success = True
    manager._check_m365()
    assert issues() == []
