"""Listens to the mails of the IMAP integration and keeps the parcel list."""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .book import ParcelBook
from .const import CONF_IMAP_ENTRIES, CONF_SHOW_CODES, DOMAIN, EVENT_IMAP, EVENT_PARCEL, EVENT_SENT
from .old_mails import async_fetch_old_mails
from .parser import MA_ERKEZIK, SENT, parse_mail

_LOGGER = logging.getLogger(__name__)


class ParcelManager:
    """One instance per Home Assistant."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        options = {**entry.data, **entry.options}
        self.show_codes: bool = options.get(CONF_SHOW_CODES, False)
        self._accounts: list[str] = options.get(CONF_IMAP_ENTRIES) or []
        self._store: Store[dict[str, Any]] = Store(hass, 1, DOMAIN)
        self._listeners: list = []
        self.book = ParcelBook()
        self.items: list[dict[str, Any]] = []
        self.sent: list[dict[str, Any]] = []

    async def async_start(self) -> None:
        data = await self._store.async_load() or {}
        self.book = ParcelBook(data.get("parcels"))
        self._refresh()
        self.entry.async_on_unload(self.hass.bus.async_listen(EVENT_IMAP, self.async_handle_mail))
        # midnight: "today" becomes yesterday; also drops the expired ones during the day
        self.entry.async_on_unload(async_track_time_change(self.hass, self._tick, minute=0, second=5))

    @callback
    def async_add_listener(self, listener) -> Any:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _tick(self, _now: datetime) -> None:
        self._refresh()

    @callback
    def _refresh(self) -> None:
        now = dt_util.now()
        self.book.prune(now)
        self.items = self.book.items(now, self.show_codes)
        self.sent = self.book.sent(now, self.show_codes)
        for listener in list(self._listeners):
            listener()

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(lambda: {"parcels": self.book.parcels}, 2)

    @callback
    def async_handle_mail(self, event: Event) -> None:
        data = event.data
        if self._accounts and data.get("entry_id") not in self._accounts:
            return
        custom = data.get("custom")
        text = custom if isinstance(custom, str) and custom.strip() else data.get("text") or ""
        self.async_process(data.get("sender") or "", data.get("subject") or "", text, _when(data.get("date")))

    @callback
    def async_process(self, sender: str, subject: str, text: str, when: datetime, notify: bool = True) -> bool:
        """One mail; also used by the actions. Returns whether it is about a parcel."""
        update = parse_mail(sender, subject, text, when)
        if update is None:
            return False
        _LOGGER.debug("Parcel mail from %s: %s", update["futar_kod"], update["allapot"])
        parcel = self.book.apply(update, when)
        self._save()
        self._refresh()
        if parcel is None or not notify:
            return True
        # a mail read again after a restart, or an old one, is not news
        if dt_util.now() - when > timedelta(hours=12):
            return True
        # an event of its own, so that notifications about incoming parcels stay quiet
        sent = parcel.get("irany") == SENT
        for item in self.sent if sent else self.items:
            if item["id"] == parcel["id"]:
                self.hass.bus.async_fire(EVENT_SENT if sent else EVENT_PARCEL, item)
        return True

    async def async_read_old(self, days: int) -> dict[str, int]:
        """The mails that came before the integration. No events: the user is looking at the card."""
        accounts = [e for e in self.hass.config_entries.async_entries("imap") if not self._accounts or e.entry_id in self._accounts]
        mails = []
        for account in accounts:
            try:
                mails += await async_fetch_old_mails(self.hass, account.data, days)
            except Exception as err:
                _LOGGER.debug("Old mails could not be read", exc_info=True)
                raise HomeAssistantError(f"A(z) {account.title} postafiókot nem sikerült beolvasni ({type(err).__name__}). Próbáld újra egy perc múlva.") from err
        mails.sort(key=lambda m: m[3])
        count = sum(self.async_process(*mail, notify=False) for mail in mails)
        return {"levelek": count, "csomagok": len(self.items), "feladott": len(self.sent)}

    @callback
    def async_received(self, pid: str) -> bool:
        done = self.book.received(pid)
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
        self.async_process(
            "noreply@gls-hungary.com",
            "GLS 1000000001 mai kézbesítése",
            f"Tervezett kézbesítés: {window} Feladó: Teszt webshop Csomagszám: 1000000001",
            now,
        )

    def by_status(self, status: str) -> list[dict[str, Any]]:
        return [i for i in self.items if i["allapot"] == status]

    @property
    def today(self) -> list[dict[str, Any]]:
        return self.by_status(MA_ERKEZIK)


def _when(value: Any) -> datetime:
    """Local time of the mail (the event has a datetime, or a string if it was fired by hand)."""
    if isinstance(value, str):
        value = dt_util.parse_datetime(value)
    if not isinstance(value, datetime):
        return dt_util.now()
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt_util.UTC)
    return dt_util.as_local(value)
