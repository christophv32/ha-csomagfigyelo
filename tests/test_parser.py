"""Recognition and merging, without Home Assistant."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.csomagfigyelo.book import ParcelBook, summary
from custom_components.csomagfigyelo.parser import clean_text, parse_mail

from .mails import MAILS

NOW = datetime(2027, 1, 15, 8, 0, tzinfo=ZoneInfo("Europe/Budapest"))
TODAY = "2027-01-15"


def parse(name, when=NOW):
    return parse_mail(*MAILS[name], when)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("gls_info", {"id": "1234567890", "felado": "Minta Bolt", "allapot": "bejelentve"}),
        ("gls_today", {"id": "1234567890", "felado": "Minta Bolt", "allapot": "ma_erkezik", "nap": TODAY, "tol": "11:00", "ig": "14:00", "utanvet": 12990}),
        ("gls_locker", {"id": "1234567890", "felado": "Minta Bolt", "allapot": "atveheto", "kod": "123456", "hatarido": "2027-01-20T23:59",
                        "hely": "GLS Automata Minta tér 1111 Budapest Minta tér 1"}),
        ("gls_survey", {"id": "1234567890", "allapot": "kezbesitve"}),
        ("eo_processing", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "uton", "nap": "2027-01-16"}),
        ("eo_today", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "ma_erkezik", "nap": TODAY, "tol": "13:22", "ig": "15:22"}),
        ("eo_late", {"id": "158000000000000000000001", "allapot": "ma_erkezik", "nap": TODAY, "kesik": True, "ig": "15:50"}),
        ("eo_done", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "kezbesitve"}),
        ("fox_way", {"id": "CLFOX100000000000001", "felado": "Minta Kft", "allapot": "uton", "hely": "FOXPOST A-BOX Minta utca"}),
        ("fox_ready", {"id": "CLFOX100000000000001", "felado": "Minta Kft", "allapot": "atveheto", "hely": "FOXPOST A-BOX Minta utca",
                       "cim": "1111 Budapest, Minta utca 1", "kod": "111222333", "hatarido": "2027-01-18T11:19"}),
        ("mpl_new", {"id": "PN11K00000001", "felado": "Minta Bolt", "allapot": "bejelentve"}),
        ("mpl_today", {"id": "PN11K00000001", "felado": "Minta Bolt", "allapot": "ma_erkezik", "nap": TODAY, "tol": "12:00", "ig": "15:00"}),
        ("dpd_new", {"id": "10000000000001", "felado": "Mintashop", "allapot": "bejelentve"}),
        ("dpd_today", {"id": "10000000000001", "felado": "Mintashop", "allapot": "ma_erkezik", "nap": TODAY, "tol": "14:32", "ig": "15:32"}),
        ("dpd_done", {"id": "10000000000001", "allapot": "kezbesitve"}),
        ("packeta_ready", {"id": "Z1002000300", "felado": "MINTA", "allapot": "atveheto", "hely": "Z-BOX Minta út 5", "kod": "012345", "hatarido": "2027-01-17T23:59"}),
        ("alza_ready", {"id": "1000000001", "felado": "Alza.hu", "allapot": "atveheto", "hely": "AlzaBox Budapest - Minta u. (Bolt)",
                        "cim": "Minta u. 20, Budapest", "kod": "001234", "hatarido": "2027-01-17T23:59"}),
        ("gw_today", {"id": "700000001", "felado": "minta.hu", "allapot": "ma_erkezik", "nap": TODAY}),
        ("ups_tomorrow", {"id": "1Z0000000000000001", "felado": "MINTA GMBH", "allapot": "uton", "nap": "2027-01-16"}),
        ("temu_early", {"id": "PO-090-00000000000000001", "felado": "Temu", "allapot": "uton"}),
        ("dhl_generic", {"id": "AB100000001DE", "allapot": "ma_erkezik", "nap": TODAY}),
    ],
)
def test_recognised(name, expected):
    update = parse(name)
    update.pop("futar_kod")
    assert update == expected


@pytest.mark.parametrize("name", ["gls_sent", "fox_sent", "alza_order", "stranger", "fake"])
def test_ignored(name):
    assert parse(name) is None


def test_clean_text():
    assert clean_text("<style>x{}</style><td>a</td><td>&eacute;b</td>") == "a éb"


def book_with(*names):
    book = ParcelBook()
    for n, name in enumerate(names):
        when = NOW + timedelta(minutes=n)
        book.apply(parse(name, when), when)
    return book


def test_life_of_a_parcel():
    book = ParcelBook()
    assert book.apply(parse("eo_processing"), NOW)["allapot"] == "uton"
    assert book.apply(parse("eo_today"), NOW)
    assert book.apply(parse("eo_today"), NOW + timedelta(minutes=1)) is None  # the same news again
    (item,) = book.items(NOW)
    assert item["idoablak"] == "13:22–15:22" and item["felado"] == "Minta Áruház"
    later = NOW + timedelta(hours=7)
    assert book.apply(parse("eo_late", later), later)["kesik"] is True
    assert summary(book.items(later)) == "Express One (kb. 15:50)"
    done = later + timedelta(minutes=30)
    assert book.apply(parse("eo_done", done), done)["allapot"] == "kezbesitve"
    # an old mail read again does not bring it back
    assert book.apply(parse("eo_today"), NOW) is None
    assert book.items(done)[0]["allapot"] == "kezbesitve"
    assert book.items(done + timedelta(days=1)) == []


def test_yesterdays_delivery_is_gone_without_a_mail():
    book = book_with("gls_today")
    assert len(book.items(NOW)) == 1
    assert book.items(NOW + timedelta(days=1)) == []
    # ... but a new attempt shows up again
    tomorrow = NOW + timedelta(days=1)
    assert book.apply(parse("gls_today", tomorrow), tomorrow)
    assert len(book.items(tomorrow)) == 1


def test_mail_without_number():
    book = book_with("fox_way", "fox_ready", "fox_done")
    assert [i["allapot"] for i in book.items(NOW)] == ["kezbesitve"]


def test_order_codes_and_deadline():
    book = book_with("mpl_new", "fox_ready", "alza_ready", "dpd_today", "gls_today")
    items = book.items(NOW)
    assert [i["futar"] for i in items] == ["GLS", "DPD", "AlzaBox", "Foxpost", "MPL"]
    assert not any("kod" in i for i in items)
    assert [i.get("kod") for i in book.items(NOW, codes=True)][2:4] == ["001234", "111222333"]
    book.prune(NOW + timedelta(days=4))
    assert "CLFOX100000000000001" not in book.parcels


def test_received():
    book = book_with("fox_ready")
    assert book.received("CLFOX100000000000001")
    assert book.items(NOW) == []
    assert not book.received("nincs")
