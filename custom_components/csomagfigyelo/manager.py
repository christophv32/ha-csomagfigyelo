"""Listens to the mails of the IMAP integration and keeps the parcel list."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from functools import partial
import hashlib
import logging
from typing import Any

from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntry, ConfigEntryChange
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .book import ParcelBook
from .catch_up import TELL_AFTER, CatchUp, Mail, fingerprint
from .const import (
    CONF_ACCOUNT,
    CONF_ACCOUNT_NAME,
    CONF_FORWARDERS,
    CONF_IMAP_ENTRIES,
    CONF_SHOW_CODES,
    DOMAIN,
    EVENT_IMAP,
    EVENT_PARCEL,
    EVENT_SENT,
    IMAP_TEMPLATE,
    IMAP_TEMPLATE_KEY,
    ISSUE_MISSING_IMAP,
    ISSUE_UNKNOWN_FORWARDER,
    ISSUE_UNREADABLE,
)
from .old_mails import async_fetch_old_mails
from .parser import MA_ERKEZIK, SENT, address_of, message_courier, names_a_courier, parse_mail, parse_message, unrecognised_courier

_LOGGER = logging.getLogger(__name__)

KEEP_UNRECOGNISED = timedelta(days=30)  # as far as the old mails can be read
MAX_UNRECOGNISED = 50  # for each courier
KEEP_MESSAGES = timedelta(days=14)


class ParcelManager:
    """One instance per Home Assistant."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        options = {**entry.data, **entry.options}
        self.show_codes: bool = options.get(CONF_SHOW_CODES, False)
        self._accounts: list[str] = options.get(CONF_IMAP_ENTRIES) or []
        self._forwarders: list[str] = options.get(CONF_FORWARDERS) or []
        self._store: Store[dict[str, Any]] = Store(hass, 1, DOMAIN)
        self._listeners: list = []
        self.m365_state: dict[str, Any] = {}
        self._saved_since: str | None = None
        self._closed = False
        self.mailbox: Any = None  # the Microsoft 365 mailbox, if there is one
        self.catch_up: CatchUp | None = None
        # by courier and fingerprint: the time and the outlined subject of the mails that could not be understood
        self.unrecognised: dict[str, dict[str, dict[str, str]]] = {}
        self.messages: dict[str, str] = {}  # fingerprint and time of the Viber messages
        self._m365_error_since: datetime | None = None
        self.book = ParcelBook()
        self.items: list[dict[str, Any]] = []
        self.sent: list[dict[str, Any]] = []

    async def async_start(self) -> None:
        data = await self._store.async_load() or {}
        self.book = ParcelBook(data.get("parcels"))
        account = self.entry.data.get(CONF_ACCOUNT)
        state = data.get("m365") or {}
        # another mailbox starts from the beginning
        self.m365_state = state if state.get("account") == account else {"account": account}
        self._saved_since = self.m365_state.get("since")
        self.catch_up = CatchUp(
            self.hass, self.entry, self._accounts, data.get("imap") or {}, self._process_missed, self._save, self._tell_unreadable
        )
        self.unrecognised = data.get("ismeretlen") or {}
        self.messages = data.get("uzenetek") or {}
        self._save()
        self._refresh()
        self.entry.async_on_unload(self.hass.bus.async_listen(EVENT_IMAP, self.async_handle_mail))
        # midnight: "today" becomes yesterday; also drops the expired ones during the day
        self.entry.async_on_unload(async_track_time_change(self.hass, self._tick, minute=0, second=5))
        self.entry.async_on_unload(
            async_dispatcher_connect(self.hass, SIGNAL_CONFIG_ENTRY_CHANGED, self._imap_changed)
        )
        self.entry.async_on_unload(lambda: ir.async_delete_issue(self.hass, DOMAIN, ISSUE_MISSING_IMAP))
        self.entry.async_on_unload(lambda: ir.async_delete_issue(self.hass, DOMAIN, ISSUE_UNKNOWN_FORWARDER))
        for account in [*self._accounts, "m365"]:
            self.entry.async_on_unload(partial(self._tell_unreadable, account, False))
        self._check_accounts()
        self.catch_up.async_start()

    @callback
    def forwarders(self) -> set[str]:
        """Whose forwarded mails count: the user's own watched addresses, and those in the settings."""
        entries = [self.hass.config_entries.async_get_entry(account) for account in self._accounts]
        own = [self.entry.data.get(CONF_ACCOUNT_NAME), *(e.data.get("username") for e in entries if e)]
        return {address_of(address) for address in [*own, *self._forwarders] if address} - {""}

    @staticmethod
    def _name(account: ConfigEntry) -> str:
        return account.data.get("username") or account.title

    @property
    def mailboxes(self) -> list[str]:
        """Names of the watched mailboxes, for the choice on the card."""
        entries = [self.hass.config_entries.async_get_entry(account) for account in self._accounts]
        names = [*(self._name(e) for e in entries if e), self.entry.data.get(CONF_ACCOUNT_NAME)]
        return list(dict.fromkeys(name for name in names if name))

    @callback
    def _imap_changed(self, _change: ConfigEntryChange, entry: ConfigEntry) -> None:
        if entry.domain == "imap":
            self._check_accounts()

    @callback
    def _check_accounts(self) -> None:
        """A mailbox that was deleted and added again has a new id, so its mails would be dropped silently."""
        if all(self.hass.config_entries.async_get_entry(account) for account in self._accounts):
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_MISSING_IMAP)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_MISSING_IMAP,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_MISSING_IMAP,
        )

    @callback
    def async_add_listener(self, listener) -> Any:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _tick(self, _now: datetime) -> None:
        self._refresh()
        self._check_m365()
        # IMAP does not tell about every mail: it drops the too large ones, for example
        for account in self._accounts:
            self.catch_up.async_schedule(account)

    @callback
    def _check_m365(self) -> None:
        """Every hour: whether Microsoft 365 can be read. An expired sign-in has a message of its own."""
        if self.mailbox is None:
            return
        if self.mailbox.last_update_success or isinstance(self.mailbox.last_exception, ConfigEntryAuthFailed):
            self._m365_error_since = None
            self._tell_unreadable("m365", False)
            return
        now = dt_util.utcnow()
        self._m365_error_since = self._m365_error_since or now
        if now - self._m365_error_since >= TELL_AFTER:
            self._tell_unreadable("m365", True)

    @callback
    def _tell_unreadable(self, account: str, wrong: bool) -> None:
        """Nobody would notice otherwise that the mails of a mailbox do not come."""
        issue = f"{ISSUE_UNREADABLE}_{account}"
        if not wrong:
            ir.async_delete_issue(self.hass, DOMAIN, issue)
            return
        entry = self.hass.config_entries.async_get_entry(account)
        name = self._name(entry) if entry else self.entry.data.get(CONF_ACCOUNT_NAME) or "Microsoft 365"
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_UNREADABLE,
            translation_placeholders={"mailbox": name},
        )

    @callback
    def _refresh(self) -> None:
        now = dt_util.now()
        self.book.advance(now)
        self.book.prune(now)
        self.items = self.book.items(now, self.show_codes)
        self.sent = self.book.sent(now, self.show_codes)
        for listener in list(self._listeners):
            listener()

    @callback
    def _save(self, delay: float = 2) -> None:
        if self._closed:
            return  # the next manager has the file now
        self._store.async_delay_save(self._data, delay)

    def _data(self) -> dict[str, Any]:
        return {
            "parcels": self.book.parcels,
            "m365": self.m365_state,
            "imap": self.catch_up.state if self.catch_up else {},
            "ismeretlen": self.unrecognised,
            "uzenetek": self.messages,
        }

    @callback
    def async_save_m365_state(self) -> None:
        """Called after every check, so it writes only if there was a new mail, and not at once."""
        if (since := self.m365_state.get("since")) != self._saved_since:
            self._saved_since = since
            self._save(60)

    async def async_save_now(self) -> None:
        """Before a reload, which would otherwise read the list without the last changes."""
        self._closed = True
        await self._store.async_save(self._data())

    @callback
    def async_handle_mail(self, event: Event) -> None:
        data = event.data
        if data.get("entry_id") not in self._accounts:
            return
        account = self.hass.config_entries.async_get_entry(data["entry_id"])
        mailbox = self._name(account) if account else ""
        text, whole = _text_of(data, account)
        try:
            sender, subject, when = data.get("sender") or "", data.get("subject") or "", _when(data.get("date"))
            # Without a number, and with no parcel that it could be about: that one may be among the missed
            # mails, so this is read again together with them, in the right order.
            update = parse_mail(sender, subject, text, when, self.forwarders())
            placed = update is None or self.book.can_place(update, mailbox)
            if update is not None and not whole and not update.get("id"):
                # The number may be in the part that was cut off, so a guess would put a second parcel on the
                # list, and leave the real one as it was. The whole mail is read soon.
                _LOGGER.debug("Only a part of a mail from %s came, reading the whole", update["futar_kod"])
            elif self.async_process(sender, subject, text, when, mailbox=mailbox) and placed and whole:
                self.catch_up.async_seen(data["entry_id"], sender, subject, when)
        except Exception:  # one odd mail must not stop the start of the integration
            _LOGGER.exception("Could not process a mail")
        # it was the latest one, there may be others before it
        self.catch_up.async_schedule(data["entry_id"])

    @callback
    def async_process(self, sender: str, subject: str, text: str, when: datetime, notify: bool = True, mailbox: str = "") -> bool:
        """One mail; also used by the actions. Returns whether it is about a parcel."""
        known, parcel = self._apply(sender, subject, text, when, mailbox)
        if parcel is not None and notify:
            self._announce(parcel, when)
        return known

    @callback
    def async_message(self, sender: str, text: str, mailbox: str = "") -> bool:
        """A Viber message or SMS, passed on by the phone. Returns whether it is about a parcel."""
        now = dt_util.now()
        update = parse_message(sender, text, now)
        if update is None:
            if courier := message_courier(sender, text):
                _LOGGER.info("A message from %s could not be recognised", courier)
            return False
        # phones report the same notification more than once, also when the parcel is already off the list
        key = hashlib.sha256(f"{update['futar_kod']} {' '.join(text.split())}".encode()).hexdigest()[:16]
        oldest = (now - KEEP_MESSAGES).isoformat()
        self.messages = {k: seen for k, seen in self.messages.items() if seen >= oldest}
        if key in self.messages:
            return True
        self.messages[key] = now.isoformat()
        if not mailbox and len(self.mailboxes) == 1:
            mailbox = self.mailboxes[0]
        parcel = self.book.apply_message(update | {"postafiok": mailbox}, now)
        self._save()
        self._refresh()
        if parcel is not None:
            self._announce(parcel, now)
        return True

    @callback
    def _process_missed(self, mails: list[Mail], account: ConfigEntry) -> None:
        """Mails that the IMAP integration did not pass on. One event for a parcel, about its latest state."""
        changed: dict[tuple[str, bool], tuple[dict[str, Any], datetime]] = {}
        for sender, subject, text, when in mails:
            try:
                _, parcel = self._apply(sender, subject, text, when, self._name(account))
            except Exception:  # one odd mail must not hold up the rest
                _LOGGER.exception("Could not process a mail")
                continue
            if parcel is not None:
                changed[parcel["id"], parcel.get("irany") == SENT] = parcel, when
        for parcel, when in changed.values():
            self._announce(parcel, when)

    @callback
    def _apply(self, sender: str, subject: str, text: str, when: datetime, mailbox: str) -> tuple[bool, dict[str, Any] | None]:
        """Whether the mail is about a parcel, and the parcel if its state or time changed."""
        trusted = self.forwarders()
        update = parse_mail(sender, subject, text, when, trusted)
        if update is None:
            if address_of(sender) not in trusted and names_a_courier(sender, subject, text):
                self._ask_about_forwarder(address_of(sender))
            else:
                self._note_unrecognised(sender, subject, text, when)
            return False, None
        _LOGGER.debug("Parcel mail from %s: %s", update["futar_kod"], update["allapot"])
        parcel = self.book.apply(update | {"postafiok": mailbox}, when)
        self._save()
        self._refresh()
        return True, parcel

    @callback
    def _note_unrecognised(self, sender: str, subject: str, text: str, when: datetime) -> None:
        """A courier may have a new kind of mail. The diagnostics show these, so that it can be reported."""
        courier, subject_outline = unrecognised_courier(sender, subject, text, self.forwarders())
        now = dt_util.now()
        if not courier or now - when > KEEP_UNRECOGNISED:
            return
        mails = self.unrecognised.setdefault(courier, {})
        if (key := fingerprint(sender, subject, when)) in mails:
            return  # read again
        _LOGGER.info("A mail from %s could not be recognised: %s", courier, subject_outline)
        mails[key] = {"ido": dt_util.as_utc(when).isoformat(), "targy": subject_outline}
        oldest = dt_util.as_utc(now - KEEP_UNRECOGNISED).isoformat()
        latest = sorted((m["ido"], k) for k, m in mails.items() if m["ido"] >= oldest)[-MAX_UNRECOGNISED:]
        self.unrecognised[courier] = {k: mails[k] for _, k in latest}
        self._save()

    @callback
    def _announce(self, parcel: dict[str, Any], when: datetime) -> None:
        # a mail read again after a restart, or an old one, is not news
        if dt_util.now() - when > timedelta(hours=12):
            return
        # an event of its own, so that notifications about incoming parcels stay quiet
        sent = parcel.get("irany") == SENT
        for item in self.sent if sent else self.items:
            if item["id"] == parcel["id"]:
                self.hass.bus.async_fire(EVENT_SENT if sent else EVENT_PARCEL, item)

    async def async_read_old(self, days: int) -> dict[str, int]:
        """The mails that came before the integration. No events: the user is looking at the card."""
        accounts = [e for e in self.hass.config_entries.async_entries("imap") if e.entry_id in self._accounts]
        mails: list[tuple[Mail, str]] = []
        read: list[tuple[str, Mail]] = []
        skipped = 0
        for account in accounts:
            try:
                found, unreadable = await async_fetch_old_mails(self.hass, account.data, days)
                skipped += unreadable
                mails += [(mail, self._name(account)) for mail in found]
                read += [(account.entry_id, mail) for mail in found]
            except Exception as err:
                _LOGGER.debug("Old mails could not be read", exc_info=True)
                raise HomeAssistantError(
                    f"A(z) {account.title} postafiókot nem sikerült beolvasni ({type(err).__name__}). Próbáld újra egy perc múlva."
                ) from err
        if self.mailbox is not None:
            try:
                name = self.entry.data.get(CONF_ACCOUNT_NAME) or ""
                mails += [(mail, name) for mail in await self.mailbox.async_old_mails(days)]
            except Exception as err:
                _LOGGER.debug("Old mails could not be read", exc_info=True)
                raise HomeAssistantError(f"A Microsoft 365-postafiókot nem sikerült beolvasni ({type(err).__name__}). Próbáld újra egy perc múlva.") from err
        mails.sort(key=lambda m: m[0][3])
        count = 0
        for mail, mailbox in mails:
            try:
                count += self.async_process(*mail, notify=False, mailbox=mailbox)
            except Exception:  # one odd mail must not hold up the rest
                _LOGGER.exception("Could not process a mail")
                skipped += 1
        for account_id, (sender, subject, _text, when) in read:
            self.catch_up.async_seen(account_id, sender, subject, when)
        return {"levelek": count, "csomagok": len(self.items), "feladott": len(self.sent), "kihagyott": skipped}

    @callback
    def _ask_about_forwarder(self, address: str) -> None:
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_UNKNOWN_FORWARDER,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_UNKNOWN_FORWARDER,
            translation_placeholders={"address": address},
        )

    @callback
    def async_received(self, pid: str) -> bool:
        done = self.book.received(pid, dt_util.now())
        if done:
            self._save()
            self._refresh()
        return done

    @callback
    def async_test(self) -> None:
        """A made-up courier mail for this afternoon, to try the card and the notifications."""
        self.book.parcels.pop("1000000001", None)  # ticked off earlier: it has to appear again
        now = dt_util.now()
        window = f"{now:%H}:00 - {now + timedelta(hours=3):%H}:00"
        for mailbox in self.mailboxes[1:]:  # on everybody's card
            self.book.parcels.setdefault("1000000001", {"id": "1000000001", "allapot": "bejelentve", "elso": now.isoformat(),
                                                        "frissitve": now.isoformat(), "postafiokok": []})["postafiokok"].append(mailbox)
        self.async_process(
            "noreply@gls-hungary.com",
            "GLS 1000000001 mai kézbesítése",
            f"Tervezett kézbesítés: {window} Feladó: Teszt webshop Csomagszám: 1000000001",
            now,
            mailbox=next(iter(self.mailboxes), ""),
        )

    def by_status(self, status: str) -> list[dict[str, Any]]:
        return [i for i in self.items if i["allapot"] == status]

    @property
    def today(self) -> list[dict[str, Any]]:
        return self.by_status(MA_ERKEZIK)


def _text_of(data: Mapping[str, Any], account: ConfigEntry | None) -> tuple[str, bool]:
    """The text of the mail in the event, and whether it is surely all that is needed of it."""
    settings = account.data if account else {}
    custom = data.get("custom")
    if isinstance(custom, str) and custom.strip():
        return custom, settings.get(IMAP_TEMPLATE_KEY) == IMAP_TEMPLATE  # the user's own can be anything
    text = data.get("text") or ""
    return text, len(text) < settings.get("max_message_size", 2048)


def _when(value: Any) -> datetime:
    """Local time of the mail (the event has a datetime, or a string if it was fired by hand)."""
    if isinstance(value, str):
        value = dt_util.parse_datetime(value)
    if not isinstance(value, datetime):
        return dt_util.now()
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt_util.UTC)
    return dt_util.as_local(value)
