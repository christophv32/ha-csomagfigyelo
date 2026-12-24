"""The mails can come in any order, more than once, and some of them not at all."""
from datetime import datetime, timedelta
from itertools import combinations, permutations
from zoneinfo import ZoneInfo

import pytest

from custom_components.csomagfigyelo.book import ParcelBook

NOW = datetime(2027, 1, 15, 8, 0, tzinfo=ZoneInfo("Europe/Budapest"))
TODAY, TOMORROW = "2027-01-15", "2027-01-16"

NEW = {"allapot": "bejelentve", "felado": "Minta Bolt"}
WAY = {"allapot": "uton", "nap": TODAY}
ARRIVES = {"allapot": "ma_erkezik", "nap": TODAY, "tol": "10:00", "ig": "12:00"}
FAILED = {"allapot": "uton", "nap": TOMORROW}
AGAIN = {"allapot": "ma_erkezik", "nap": TOMORROW, "tol": "14:00", "ig": "16:00"}
READY = {"allapot": "atveheto", "hely": "Minta automata", "kod": "123456", "hatarido": "2027-01-19T18:00"}
DONE = {"allapot": "kezbesitve"}

LIVES = {
    "to the door": [NEW, WAY, ARRIVES, DONE],
    "to a locker": [NEW, WAY, ARRIVES, READY, DONE],
    "second attempt": [WAY, ARRIVES, FAILED, AGAIN, DONE],
}
# every state in which the user can look at the list
CASES = [pytest.param(life[:n], id=f"{name} {n}") for name, life in LIVES.items() for n in range(1, len(life) + 1)]


def at(step):
    return NOW + timedelta(hours=5 * step)


def after(mails):
    """What the card shows after these mails, given by their place in time."""
    book = ParcelBook()
    for step, mail in mails:
        book.apply({"id": "1234567890", "futar_kod": "gls"} | mail, at(step))
    items = book.items(at(max(step for step, _ in mails)), codes=True)
    assert len(items) <= 1
    return [
        {k: i.get(k) for k in ("allapot", "felado", "hely", "kod", "hatarido")}
        | ({k: i[k] for k in ("nap", "tol", "ig")} if i["allapot"] in ("uton", "ma_erkezik") else {})
        for i in items
    ]


@pytest.mark.parametrize("life", CASES)
def test_any_order(life):
    mails = list(enumerate(life))
    good = after(mails)
    for order in permutations(mails):
        shown = after(order)
        if life[-1] is DONE:  # it does not matter whether it is shown for the rest of the day, only as what
            assert [i["allapot"] for i in shown] in ([], ["kezbesitve"]), order
        else:
            assert shown == good, order


@pytest.mark.parametrize("life", CASES)
def test_mails_read_twice(life):
    mails = list(enumerate(life))
    good = after(mails)
    assert after(mails + mails) == good
    assert after([mail for mail in mails for _ in range(2)]) == good
    assert after([*mails, *reversed(mails)]) == good


@pytest.mark.parametrize("life", CASES)
def test_missing_mails(life):
    """The latest one is enough to know where the parcel is."""
    *earlier, last = enumerate(life)
    good = [i["allapot"] for i in after([*earlier, last])]
    for count in range(len(earlier)):
        for some in combinations(earlier, count):
            shown = [i["allapot"] for i in after([*some, last])]
            assert shown == good or (life[-1] is DONE and shown == []), some


def test_sent_parcel_in_any_order():
    steps = ["feladando", "feladva", "uton", "atvetelre_var", "atvette"]
    for order in permutations(enumerate(steps)):
        book = ParcelBook()
        for step, status in order:
            book.apply({"id": "1", "futar_kod": "gls", "irany": "feladott", "allapot": status}, at(step))
        assert [i["allapot"] for i in book.sent(at(4))] in ([], ["atvette"]), order
