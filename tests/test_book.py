"""Taking a parcel off the list before it has arrived."""
from datetime import datetime, timedelta
import json
from zoneinfo import ZoneInfo

import pytest

from custom_components.csomagfigyelo.book import ParcelBook

NOW = datetime(2027, 1, 15, 8, 0, tzinfo=ZoneInfo("Europe/Budapest"))
HOUR = timedelta(hours=1)
PID = "CLFOX100000000000001"


def news(status):
    return {"id": PID, "futar_kod": "foxpost", "allapot": status}


def book_without(status):
    """The parcel was in this state when the user took it off the list, an hour later."""
    book = ParcelBook()
    book.apply(news(status), NOW)
    assert book.received(PID, NOW + HOUR)
    assert book.items(NOW + HOUR) == []
    return ParcelBook(json.loads(json.dumps(book.parcels)))  # Home Assistant was restarted


def shown(book, when):
    return [(i["id"], i["allapot"]) for i in book.items(when)]


@pytest.mark.parametrize("before", ["bejelentve", "uton"])
@pytest.mark.parametrize("status", ["ma_erkezik", "atveheto"])
def test_more_important_news_bring_it_back(before, status):
    book = book_without(before)
    assert book.apply(news(status), NOW + 2 * HOUR)
    assert shown(book, NOW + 2 * HOUR) == [(PID, status)]


@pytest.mark.parametrize(("before", "status", "hours"), [
    ("uton", "atveheto", 0.5),  # an old mail read again
    ("uton", "uton", 2),
    ("uton", "bejelentve", 2),
    ("uton", "kezbesitve", 2),
    ("ma_erkezik", "atveheto", 2),  # received, and that is final
    ("atveheto", "atveheto", 2),
])
def test_it_stays_off(before, status, hours):
    book = book_without(before)
    assert book.apply(news(status), NOW + hours * HOUR) is None
    assert shown(book, NOW + hours * HOUR) == []


def test_second_click():
    book = book_without("uton")
    assert book.received(PID, NOW + 2 * HOUR)
    assert book.apply(news("atveheto"), NOW + 1.5 * HOUR) is None
    assert book.apply(news("atveheto"), NOW + 3 * HOUR)


def test_goes_on_under_another_number():
    """The courier that has taken it over has a number of its own: the parcel is on the list only once."""
    book = book_without("uton")
    assert book.apply({"id": "1234567890", "futar_kod": "gls", "allapot": "uton", "masik_id": PID}, NOW + 2 * HOUR)
    assert book.apply(news("atveheto"), NOW + 3 * HOUR) is None
    assert shown(book, NOW + 3 * HOUR) == [("1234567890", "uton")]


def test_taken_off_by_an_earlier_version():
    book = ParcelBook({PID: {"id": PID, "futar_kod": "foxpost", "allapot": "kezbesitve", "rejtve": True, "frissitve": NOW.isoformat()}})
    assert book.apply(news("atveheto"), NOW + HOUR) is None
