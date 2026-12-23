"""Reads the couriers' mails from a Microsoft 365 mailbox through Microsoft Graph."""
from __future__ import annotations

from collections.abc import AsyncIterator, Callable, Collection
from datetime import datetime, timedelta
import logging
from typing import Any

from aiohttp import ClientError, ClientResponseError, ClientSession, ClientTimeout
from yarl import URL

from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import OAuth2Session
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .parser import html_to_text, may_be_parcel_mail

_LOGGER = logging.getLogger(__name__)

GRAPH_URL = URL("https://graph.microsoft.com/v1.0/")
SCOPES = ("openid", "profile", "offline_access", "https://graph.microsoft.com/Mail.Read")
UPDATE_INTERVAL = timedelta(minutes=2)
FIRST_IMPORT = timedelta(days=14)
OVERLAP = timedelta(minutes=10)  # mails do not always show up in the order of their time
# Forged courier mails are usually in the junk folder; the user's own mails are no news
BUSY = (408, 429)  # the answers of a busy token service: the sign-in itself is fine
SKIPPED_FOLDERS = ("junkemail", "sentitems", "drafts", "outbox")

type Mail = tuple[str, str, str, datetime]  # sender, subject, text, local time
type MailHandler = Callable[[str, str, str, datetime], object]


class GraphError(Exception):
    """Microsoft Graph refused the request."""

    def __init__(self, status: int, code: str) -> None:
        super().__init__(f"{code or 'error'} ({status})")
        self.status = status
        self.code = code


async def graph_get(session: ClientSession, token: str, url: URL, params: dict[str, str] | None = None) -> dict[str, Any]:
    """One request. The token goes nowhere else than to Microsoft Graph."""
    if url.origin() != GRAPH_URL.origin():
        raise GraphError(0, "unexpected address")
    headers = {"Authorization": f"Bearer {token}", "Prefer": 'IdType="ImmutableId"'}
    async with session.get(
        url, params=params, headers=headers, timeout=ClientTimeout(total=30), allow_redirects=False
    ) as resp:
        if resp.status == 200:
            return await resp.json()
        try:
            code = (await resp.json())["error"]["code"]
        except (ClientError, KeyError, TypeError, ValueError):
            code = ""
        raise GraphError(resp.status, str(code))


async def check_mailbox(session: ClientSession, token: str) -> None:
    """Raise GraphError if the account has no mailbox that can be read."""
    await graph_get(session, token, GRAPH_URL / "me/messages", {"$select": "id", "$top": "1"})


class M365Mailbox(DataUpdateCoordinator[None]):
    """Looks for new mails every few minutes, read or unread, in any folder.

    Only the sender, the subject and the time of a mail is asked for, and its text only
    if it is from a courier (or forwarded by the user, because then the courier is only named inside).
    """

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, session: OAuth2Session, state: dict[str, Any], handler: MailHandler,
        forwarders: Callable[[], Collection[str]],
    ) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} Microsoft 365", update_interval=UPDATE_INTERVAL
        )
        self._oauth = session
        self._http = async_get_clientsession(hass)
        self._handler = handler
        self._forwarders = forwarders
        # kept by the manager: the time of the last mail, to go on from there after a restart
        self.state = state
        self._seen: dict[str, datetime] = {}
        self._skipped: set[str] | None = None
        self._needless_request = False

    async def _get(self, url: URL, params: dict[str, str] | None = None) -> dict[str, Any]:
        await self._oauth.async_ensure_token_valid()
        return await graph_get(self._http, self._oauth.token["access_token"], url, params)

    async def _async_update_data(self) -> None:
        try:
            await self._read_new_mails()
        except ConfigEntryAuthFailed as err:
            # Newer Home Assistant versions take every 4xx answer of the token service for an expired
            # sign-in, and ask the user for a new one before this is reached.
            if getattr(err, "status", None) in BUSY:
                self._needless_request = True
                raise UpdateFailed("The token service is busy") from err
            raise
        except GraphError as err:
            if err.status == 401:
                raise ConfigEntryAuthFailed("Microsoft 365 did not accept the sign-in") from err
            raise UpdateFailed(f"Microsoft Graph: {err}") from err
        except ConfigEntryNotReady as err:  # the token could not be renewed now (newer Home Assistant)
            raise UpdateFailed(f"Token renewal: {err}") from err
        except ClientResponseError as err:  # the same in older versions, only the token request raises it
            if 400 <= err.status < 500 and err.status not in BUSY:
                raise ConfigEntryAuthFailed("The Microsoft 365 sign-in has expired") from err
            raise UpdateFailed(f"Token renewal: {err.status}") from err
        except (ClientError, TimeoutError) as err:
            raise UpdateFailed(f"Microsoft 365 is not available: {type(err).__name__}") from err
        if self._needless_request:
            self._needless_request = False
            self._withdraw_sign_in_request()

    @callback
    def _withdraw_sign_in_request(self) -> None:
        """The mailbox could be read again, so nobody has to sign in."""
        flows = self.hass.config_entries.flow
        context = {"source": SOURCE_REAUTH, "entry_id": self.config_entry.entry_id}
        for flow in flows.async_progress_by_handler(DOMAIN, match_context=context):
            flows.async_abort(flow["flow_id"])

    async def _folders_to_skip(self) -> set[str]:
        ids = set()
        for name in SKIPPED_FOLDERS:
            try:
                ids.add((await self._get(GRAPH_URL / "me/mailFolders" / name, {"$select": "id"}))["id"])
            except GraphError as err:
                if err.status != 404:
                    raise
        return ids

    async def _read_new_mails(self) -> None:
        last = dt_util.parse_datetime(self.state.get("since") or "") or dt_util.utcnow() - FIRST_IMPORT
        start = last - OVERLAP
        self._seen = {key: when for key, when in self._seen.items() if when >= start}
        async for mail, when in self._mails_since(start):
            if mail["id"] in self._seen:
                continue
            if found := await self._courier_mail(mail, when):
                try:
                    self._handler(*found)
                except Exception:  # one odd mail must not hold up the rest
                    _LOGGER.exception("Could not process a mail")
            self._seen[mail["id"]] = when
            if when > last:
                last = when
                self.state["since"] = when.isoformat()

    async def _mails_since(self, start: datetime) -> AsyncIterator[tuple[dict[str, Any], datetime]]:
        """Every mail received since then, the oldest first."""
        if self._skipped is None:
            self._skipped = await self._folders_to_skip()
        url, params = GRAPH_URL / "me/messages", {
            "$select": "id,from,subject,receivedDateTime,parentFolderId,isDraft",
            "$filter": f"receivedDateTime ge {dt_util.as_utc(start):%Y-%m-%dT%H:%M:%SZ}",
            "$orderby": "receivedDateTime",
            "$top": "100",
        }
        while True:
            page = await self._get(url, params)
            for mail in page.get("value", []):
                if (when := dt_util.parse_datetime(mail.get("receivedDateTime") or "")) is not None:
                    yield mail, when
            if not (link := page.get("@odata.nextLink")):
                return
            url, params = URL(link, encoded=True), None

    async def _courier_mail(self, mail: dict[str, Any], when: datetime) -> Mail | None:
        """The mail with its text, if it can be about a parcel."""
        if mail.get("isDraft") or mail.get("parentFolderId") in (self._skipped or ()):
            return None
        sender = ((mail.get("from") or {}).get("emailAddress") or {}).get("address") or ""
        subject = mail.get("subject") or ""
        if not may_be_parcel_mail(sender, subject, self._forwarders()):
            return None
        try:
            body = (await self._get(GRAPH_URL / "me/messages" / mail["id"], {"$select": "body"})).get("body") or {}
        except GraphError as err:
            if err.status == 404:
                return None  # deleted since the list was made
            raise
        return sender, subject, html_to_text(body.get("content") or ""), dt_util.as_local(when)

    async def async_old_mails(self, days: int) -> list[Mail]:
        """The courier mails of the last days once more, for the action. The regular check goes on as it was."""
        start = dt_util.utcnow() - timedelta(days=days)
        return [found async for mail, when in self._mails_since(start) if (found := await self._courier_mail(mail, when))]
