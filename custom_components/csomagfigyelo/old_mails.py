"""Reads the courier mails that arrived earlier (the IMAP integration only passes on the latest one)."""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .const import IMAP_TEMPLATE
from .parser import COURIERS

_LOGGER = logging.getLogger(__name__)

MAX_MAILS = 200
_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()  # strftime would follow the locale


async def async_fetch_old_mails(
    hass: HomeAssistant, account: Mapping[str, Any], days: int, watched_only: bool = False
) -> tuple[list[tuple[str, str, str, datetime]], int]:
    """Sender, subject, text and time of the courier mails, the oldest first. The mails stay unread.

    ``watched_only``: only the watched folder, and it is an error if that cannot be read.
    The number at the end: how many mails had to be skipped, because they could not be read.
    """
    # Loaded when needed, and not an "after_dependency" on purpose: this integration has to start
    # before IMAP does, or it would miss the mail that IMAP passes on at startup.
    imap = await (await async_get_integration(hass, "imap")).async_get_platform("coordinator")

    since = dt_util.now() - timedelta(days=days)
    criteria = f"SINCE {since.day:02}-{_MONTHS[since.month - 1]}-{since.year} UNDELETED"
    wanted = [f'FROM "{domain}"' for courier in COURIERS.values() for domain in courier.get("from", courier["domains"])]
    wanted += ['SUBJECT "fw:"', 'SUBJECT "fwd:"']
    template = Template(IMAP_TEMPLATE, hass)
    found: dict[str, tuple[str, str, str, datetime]] = {}
    unreadable: set[str] = set()

    client = await imap.connect_to_server(account)
    try:
        # the older mails may not have the label of the watched folder
        watched = account.get("folder") or "INBOX"
        for folder in (watched,) if watched_only else dict.fromkeys((watched, "INBOX")):
            if (await client.select(folder)).result != "OK":
                if watched_only:
                    raise ConnectionError(f"{folder} cannot be opened")
                continue
            numbers: set[int] = set()
            answered = False
            for one in wanted:
                result, lines = await client.search(f"{criteria} {one}", charset=None)
                answered = answered or result == "OK"
                if result == "OK" and len(lines) > 1:
                    numbers.update(int(n) for n in lines[0].split() if n.isdigit())
            if watched_only and not answered:
                raise ConnectionError(f"{folder} cannot be searched")
            for number in sorted(numbers)[-MAX_MAILS:]:
                response = await client.fetch(str(number), "BODY.PEEK[]")
                if response.result != "OK" or len(response.lines) < 2:
                    continue
                message = imap.ImapMessage(response.lines[1])
                key = message.message_id or f"{folder}-{number}"
                try:
                    when = message.date
                    if when is None:
                        continue
                    when = dt_util.as_local(when if when.tzinfo else when.replace(tzinfo=dt_util.UTC))
                    text = str(template.async_render({"text": message.text}, parse_result=False))
                    found[key] = message.sender, message.subject, text, when
                except Exception:  # an unknown character set, for example; it must not hold up the rest
                    _LOGGER.exception("Could not read a mail")
                    unreadable.add(key)
                await asyncio.sleep(0)
    finally:
        try:
            await client.logout()
        except Exception:  # noqa: BLE001 - the connection is not needed any more
            pass
    return sorted(found.values(), key=lambda m: m[3]), len(unreadable)
