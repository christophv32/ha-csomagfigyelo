"""Recognition and merging, without Home Assistant."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.csomagfigyelo.book import ParcelBook, summary, summary_sent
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


@pytest.mark.parametrize("name", ["vinted_bought", "alza_order", "stranger", "fake"])
def test_ignored(name):
    assert parse(name) is None


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("gls_order", {"id": "1000000005", "allapot": "feladando", "kod": "0123456", "hely": "GLS Automata Minta tér 1111 Budapest"}),
        ("gls_dropped", {"id": "1000000005", "allapot": "feladva", "hely": "GLS Automata Minta tér, Minta tér 1. 1111 Budapest"}),
        ("gls_sent", {"id": "1000000005", "allapot": "uton", "utanvet": 5000}),  # a home address is not kept
        ("gls_cod", {"id": "1000000005", "allapot": "atvette", "utanvet": 5000}),
        ("fox_dropped", {"id": "CLFOX100000000000009", "allapot": "feladva", "cimzett": "Példa Péter", "hely": "FOXPOST A-BOX Példa tér"}),
        ("fox_partner", {"id": "CLFOX100000000000009", "allapot": "uton"}),
        ("fox_sent", {"id": "CLFOX100000000000009", "allapot": "atvette", "cimzett": "Példa Péter"}),
        ("packeta_sent", {"id": "Z1002000400", "allapot": "atvette"}),
        ("vinted_code", {"id": "CLFOX100000000000009", "targy": "Kék sapka", "allapot": "feladando", "hatarido": "2027-01-20T16:34", "kod": "1234567"}),
        ("vinted_way", {"id": "", "targy": "Kék sapka", "allapot": "uton", "varhato": "18. jan. - 22. jan"}),
    ],
)
def test_sent(name, expected):
    update = parse(name)
    update.pop("futar_kod")
    assert update.pop("irany") == "feladott"
    assert update == expected


def test_vinted_courier():
    assert parse("vinted_code")["futar_kod"] == "foxpost"
    assert parse("vinted_code_z")["futar_kod"] == "packeta"


def forward(name, text, prefix="FW: "):
    sender, subject, body = MAILS[name]
    return "en@example.com", prefix + subject, text.format(sender=sender, subject=subject, body=body)


@pytest.mark.parametrize("prefix", ["FW: ", "Fwd: ", "Továbbítva: ", "Fwd: FW: "])
@pytest.mark.parametrize(
    "text",
    [
        "---------- Forwarded message --------- Feladó: Futár <{sender}> Date: 2027. jan. 15., P, 7:00 Subject: {subject} To: <en@example.com> {body}",
        "<p><b>Feladó:</b> Futár &lt;<a href='mailto:{sender}'>{sender}</a>&gt;<br><b>Küldve:</b> 7:00<br><b>Címzett:</b> en<br><b>Tárgy:</b> {subject}</p>{body}",
        "From: Futár <{sender}>\nSent: Friday\nTo: en@example.com\nSubject: {subject}\n\n{body}",
    ],
)
@pytest.mark.parametrize("name", ["gls_today", "fox_ready", "gls_dropped", "vinted_code"])
def test_forwarded(name, text, prefix):
    assert parse_mail(*forward(name, text, prefix), NOW) == parse(name)


def test_forwarded_stranger():
    assert parse_mail(*forward("stranger", "From: <{sender}> {subject} {body}"), NOW) is None
    assert parse_mail(*forward("fake", "From: <{sender}> {subject} {body}"), NOW) is None
    # a courier mentioned in an ordinary mail is not a forwarded mail
    assert parse_mail(*forward("gls_today", "From: <{sender}> {subject} {body}", ""), NOW) is None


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


def test_life_of_a_sent_parcel():
    book, states = ParcelBook(), []
    for n, name in enumerate(("vinted_code", "fox_dropped", "vinted_way", "fox_partner", "vinted_wait", "fox_sent", "vinted_done")):
        when = NOW + timedelta(minutes=n)
        if changed := book.apply(parse(name, when), when):
            states.append(changed["allapot"])
        if name == "vinted_code":
            assert book.sent(when)[0]["hatarido"] and "kod" not in book.sent(when)[0]
            assert book.sent(when, codes=True)[0]["kod"] == "1234567"
        if name == "vinted_way":
            (item,) = book.sent(when, codes=True)
            assert (item["futar"], item["targy"], item["cimzett"], item["hatarido"]) == ("Foxpost", "Kék sapka", "Példa Péter", "")
            assert "kod" not in item and item["kovetes"].endswith("CLFOX100000000000009")
    assert states == ["feladando", "feladva", "uton", "atvetelre_var", "atvette"]
    assert book.items(NOW) == []  # never among the incoming ones
    assert summary_sent(book.sent(NOW)) == "Kék sapka: Átvették"
    assert book.sent(NOW + timedelta(days=1)) == []


def test_same_parcel_in_both_directions():
    """Shared mailboxes: one sends it, the other receives it."""
    book = book_with("fox_dropped")
    update = parse("fox_ready") | {"id": "CLFOX100000000000009"}
    book.apply(update, NOW)
    assert len(book.items(NOW)) == len(book.sent(NOW)) == 1
    assert book.received("feladott-CLFOX100000000000009")
    assert (len(book.items(NOW)), len(book.sent(NOW))) == (1, 0)


def test_not_posted_in_time():
    book = book_with("vinted_code")
    book.prune(datetime(2027, 1, 21, 12, 0, tzinfo=NOW.tzinfo))
    assert book.parcels
    book.prune(datetime(2027, 1, 22, 12, 0, tzinfo=NOW.tzinfo))
    assert not book.parcels


def test_vinted_news_about_an_unknown_parcel():
    assert not book_with("vinted_way").parcels
