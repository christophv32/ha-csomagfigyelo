"""Reads the courier mails that the IMAP integration has skipped.

It passes on only the latest mail of every check. The rest of them, and those that came while
Home Assistant was not running, are read here: soon after a start, after every mail, and every hour.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from hashlib import sha256
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .old_mails import async_fetch_old_mails

_LOGGER = logging.getLogger(__name__)

DELAY = timedelta(seconds=30)  # mails often come in groups; and at a start IMAP needs time to connect
PAUSE = timedelta(minutes=5)  # between two connections to the same mailbox
MAX_PAUSE = timedelta(hours=1)  # after repeated errors
MARGIN = timedelta(hours=12)  # a mail can arrive long after the time that is written in it
MAX_DAYS = 30
TELL_AFTER = timedelta(days=1)  # until then it could be a passing error

Mail = tuple[str, str, str, datetime]


def fingerprint(sender: str, subject: str, when: datetime) -> str:
    """The event of the IMAP integration has no message id."""
    return sha256(f"{int(when.timestamp())}|{sender}|{subject}".encode()).hexdigest()[:16]


class CatchUp:
    """``state`` is plain JSON data by IMAP entry, stored together with the parcels.

    ``kezdet``: the first start, nothing older is read; ``eddig``: the last successful reading;
    ``latott``: the time of the mails already processed, by fingerprint; ``hiba``: since when it cannot be read.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        accounts: list[str],
        state: dict[str, dict[str, Any]],
        process: Callable[[list[Mail], ConfigEntry], None],
        save: Callable[[], None],
        tell: Callable[[str, bool], None],
    ) -> None:
        self.hass = hass
        self._entry = entry
        self._process = process
        self._save = save
        self._tell = tell
        now = dt_util.utcnow().isoformat()
        self.state = {a: state.get(a) or {"kezdet": now, "eddig": now, "latott": {}} for a in accounts}
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._last: dict[str, datetime] = {}
        self._errors: dict[str, int] = {}
        self._running: set[str] = set()
        self._again: set[str] = set()

    @callback
    def async_start(self) -> None:
        self._entry.async_on_unload(self._cancel)
        for account in self.state:
            self.async_schedule(account)

    @callback
    def _cancel(self) -> None:
        while self._timers:
            self._timers.popitem()[1]()

    @callback
    def async_seen(self, account: str, sender: str, subject: str, when: datetime) -> None:
        """This mail has been processed."""
        if account in self.state:
            self.state[account]["latott"][fingerprint(sender, subject, when)] = dt_util.as_utc(when).isoformat()

    @callback
    def async_schedule(self, account: str) -> None:
        """Read the mailbox soon, but not too often."""
        if account not in self.state or account in self._timers:
            return
        if account in self._running:
            self._again.add(account)
            return
        delay = DELAY
        if last := self._last.get(account):
            pause = min(PAUSE * 2 ** min(self._errors.get(account, 0), 10), MAX_PAUSE)
            delay = max(DELAY, last + pause - dt_util.utcnow())

        @callback
        def start(_now: datetime) -> None:
            del self._timers[account]
            self._running.add(account)
            self._entry.async_create_background_task(self.hass, self._async_run(account), f"{DOMAIN} catch-up")

        self._timers[account] = async_call_later(self.hass, delay, HassJob(start, cancel_on_shutdown=True))

    async def _async_run(self, account: str) -> None:
        again = False
        try:
            await self._async_read(account)
            self._errors.pop(account, None)
            if self.state[account].pop("hiba", None):
                self._save()
            self._tell(account, False)
        except Exception:  # no connection, for example; the time stays, so nothing is lost
            _LOGGER.debug("The missed mails could not be read, trying again later", exc_info=True)
            self._errors[account] = self._errors.get(account, 0) + 1
            again = True
            if "hiba" not in self.state[account]:
                self.state[account]["hiba"] = dt_util.utcnow().isoformat()
                self._save()
            # not at once after a start, when IMAP may only need some more time
            elif self._errors[account] > 2 and dt_util.utcnow() - datetime.fromisoformat(self.state[account]["hiba"]) >= TELL_AFTER:
                self._tell(account, True)
        finally:
            self._last[account] = dt_util.utcnow()
            self._running.discard(account)
        if again or account in self._again:
            self._again.discard(account)
            self.async_schedule(account)

    async def _async_read(self, account: str) -> None:
        imap = self.hass.config_entries.async_get_entry(account)
        if imap is None or imap.disabled_by:
            return  # there is a repair issue about a deleted one, and the other is the user's choice
        if imap.state is not ConfigEntryState.LOADED:
            raise ConnectionError("the IMAP integration is not connected")
        state = self.state[account]
        now = dt_util.utcnow()
        first = max(datetime.fromisoformat(state["kezdet"]), datetime.fromisoformat(state["eddig"]) - MARGIN)
        # whole days, and the day of the server can be another one
        days = min((now - first).days + 2, MAX_DAYS)
        mails, _ = await async_fetch_old_mails(self.hass, imap.data, days, watched_only=True)
        missed = [
            mail for mail in mails
            if mail[3] >= first and fingerprint(mail[0], mail[1], mail[3]) not in state["latott"]
        ]
        self._process(missed, imap)
        for sender, subject, _text, when in missed:
            self.async_seen(account, sender, subject, when)
        state["eddig"] = now.isoformat()
        oldest = now - MARGIN
        state["latott"] = {k: v for k, v in state["latott"].items() if datetime.fromisoformat(v) >= oldest}
        self._save()
