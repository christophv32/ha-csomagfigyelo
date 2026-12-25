"""Recognition and merging, without Home Assistant."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.csomagfigyelo.book import ParcelBook, summary, summary_sent
from custom_components.csomagfigyelo.parser import clean_text, names_a_courier, parse_mail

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
        ("gls_posted", {"id": "1234567890", "felado": "Minta Mária", "allapot": "uton",
                        "hely": "GLS Automata Minta Market, Minta tér 1. 1111 Budapest"}),
        ("gls_survey", {"id": "1234567890", "allapot": "kezbesitve"}),
        ("eo_processing", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "uton", "nap": "2027-01-16"}),
        ("eo_announced", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "bejelentve"}),
        ("eo_today", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "ma_erkezik", "nap": TODAY, "tol": "13:22", "ig": "15:22"}),
        ("eo_late", {"id": "158000000000000000000001", "allapot": "ma_erkezik", "nap": TODAY, "kesik": True, "ig": "15:50"}),
        ("eo_done", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "kezbesitve"}),
        ("eo_box_depot", {"id": "158000000000000000000002", "felado": "Allegro International Marketplace", "allapot": "uton", "nap": "2027-01-15", "hely": "ExoBox - Budapest, Minta tér 1. - Mintabolt"}),
        ("eo_box_failed", {"id": "158000000000000000000002", "felado": "Allegro International Marketplace", "allapot": "uton", "nap": "2027-01-16", "hely": "ExoBox - Budapest, Minta tér 1. - Mintabolt"}),
        ("eo_box_today", {"id": "158000000000000000000002", "felado": "Allegro International Marketplace", "allapot": "ma_erkezik", "nap": TODAY, "tol": "15:23", "ig": "17:23", "hely": "ExoBox - Budapest, Minta tér 1. - Mintabolt"}),
        ("eo_box_ready", {"id": "158000000000000000000002", "felado": "Allegro International Marketplace", "allapot": "atveheto", "kod": "123456", "hatarido": "2027-01-18T14:31",
                          "hely": "ExoBox - Budapest, Minta tér 1. - Mintabolt", "cim": "Budapest Minta tér 1. 1111"}),
        ("eo_box_done", {"id": "158000000000000000000002", "felado": "Allegro International Marketplace", "allapot": "kezbesitve"}),
        ("eo_home_depot", {"id": "158000000000000000000001", "felado": "Minta Áruház", "allapot": "uton", "nap": "2027-01-15"}),
        ("fox_way", {"id": "CLFOX100000000000001", "felado": "Minta Kft", "allapot": "uton", "hely": "FOXPOST A-BOX Minta utca"}),
        ("fox_ready", {"id": "CLFOX100000000000001", "felado": "Minta Kft", "allapot": "atveheto", "hely": "FOXPOST A-BOX Minta utca",
                       "cim": "1111 Budapest, Minta utca 1", "kod": "111222333", "hatarido": "2027-01-18T11:19"}),
        ("mpl_new", {"id": "PN11K00000001", "felado": "Minta Bolt", "allapot": "bejelentve"}),
        ("mpl_today", {"id": "PN11K00000001", "felado": "Minta Bolt", "allapot": "ma_erkezik", "nap": TODAY, "tol": "12:00", "ig": "15:00"}),
        ("dpd_prepared", {"id": "10000000000001", "felado": "Mintashop", "allapot": "bejelentve"}),
        ("kifli_order", {"id": "1000000007", "felado": "Kifli.hu", "allapot": "bejelentve", "nap": "2027-01-16", "tol": "08:00", "ig": "09:00",
                         "idopontra": True}),
        ("kifli_express", {"id": "1000000008", "felado": "Kifli.hu", "allapot": "ma_erkezik", "nap": TODAY, "tol": "08:00", "ig": "09:45"}),
        ("kifli_done", {"id": "1000000007", "felado": "Kifli.hu", "allapot": "kezbesitve"}),
        ("dpd_new", {"id": "10000000000001", "felado": "Mintashop", "allapot": "bejelentve"}),
        ("dpd_today", {"id": "10000000000001", "felado": "Mintashop", "allapot": "ma_erkezik", "nap": TODAY, "tol": "14:32", "ig": "15:32"}),
        ("dpd_done", {"id": "10000000000001", "allapot": "kezbesitve"}),
        ("packeta_ready", {"id": "Z1002000300", "felado": "MINTA", "allapot": "atveheto", "hely": "Z-BOX Minta út 5", "kod": "012345", "hatarido": "2027-01-17T23:59"}),
        ("alza_ready", {"id": "1000000001", "felado": "Alza.hu", "allapot": "atveheto", "hely": "AlzaBox Budapest - Minta u. (Bolt)",
                        "cim": "Minta u. 20, Budapest", "kod": "001234", "hatarido": "2027-01-17T23:59"}),
        ("gw_today", {"id": "700000001", "felado": "minta.hu", "allapot": "ma_erkezik", "nap": TODAY}),
        ("ups_tomorrow", {"id": "1Z0000000000000001", "felado": "MINTA GMBH", "allapot": "uton", "nap": "2027-01-16"}),
        ("temu_early", {"id": "PO-090-00000000000000001", "felado": "Temu", "allapot": "uton"}),
        ("allegro_way", {"id": "10000000000001", "felado": "Allegro", "allapot": "uton", "nap": "2027-01-18", "bolt": True}),
        ("allegro_today", {"id": "10000000000001", "felado": "Allegro", "allapot": "ma_erkezik", "nap": TODAY, "bolt": True}),
        ("allegro_late", {"id": "Z1002000300", "felado": "Allegro", "allapot": "uton", "nap": "2027-01-20", "bolt": True}),
        ("allegro_mpl", {"id": "PN11K00000001", "felado": "Allegro", "allapot": "ma_erkezik", "nap": TODAY, "bolt": True}),
        ("allegro_dpd_new", {"id": "10000000000001", "allapot": "bejelentve"}),
        ("allegro_dpd_sent", {"id": "10000000000001", "felado": "Minta Sklep", "allapot": "uton"}),
        ("allegro_dpd_today", {"id": "10000000000001", "felado": "Minta Sklep", "allapot": "ma_erkezik", "nap": TODAY, "tol": "09:58", "ig": "10:58"}),
        ("allegro_mpl_arrived", {"id": "JJD000000000000000000000001", "felado": "Minta Sklep", "allapot": "uton"}),
        ("allegro_mpl_ready", {"id": "JJD000000000000000000000001", "felado": "Minta Sklep", "allapot": "atveheto", "kod": "123456",
                               "hely": "100 sz. automata - Minta tér", "cim": "1111 Budapest, Minta tér 2", "hatarido": "2027-01-17T11:35"}),
        ("allegro_mpl_done", {"id": "JJD000000000000000000000001", "allapot": "kezbesitve"}),
        ("allegro_fox_new", {"id": "CLFOX100000000000001", "felado": "Allegro.pl", "allapot": "bejelentve"}),
        ("allegro_packeta", {"id": "Z1002000300", "felado": "Allegro.pl", "allapot": "uton"}),
        ("dhl_generic", {"id": "AB100000001DE", "allapot": "ma_erkezik", "nap": TODAY}),
    ],
)
def test_recognised(name, expected):
    update = parse(name)
    update.pop("futar_kod")
    assert update == expected


@pytest.mark.parametrize("name", ["vinted_bought", "alza_order", "alza_sent", "stranger", "fake", "kifli_credit", "kifli_news",
                                  "allegro_bought", "allegro_seller", "allegro_news", "eo_no_number",
                                  "eo_announced_no_number"])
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
    mail = forward(name, text, prefix)
    assert parse_mail(*mail, NOW, {"en@example.com"}) == parse(name)
    # anybody can write a mail like this, for example with a false cash on delivery amount
    assert parse_mail(*mail, NOW) is None
    assert parse_mail(*mail, NOW, {"masik@example.com"}) is None
    assert names_a_courier(*mail)


def test_forwarded_stranger():
    assert parse_mail(*forward("stranger", "From: <{sender}> {subject} {body}"), NOW, {"en@example.com"}) is None
    assert parse_mail(*forward("fake", "From: <{sender}> {subject} {body}"), NOW, {"en@example.com"}) is None
    # a courier mentioned in an ordinary mail is not a forwarded mail
    assert parse_mail(*forward("gls_today", "From: <{sender}> {subject} {body}", ""), NOW, {"en@example.com"}) is None


def test_clean_text():
    assert clean_text("<style>x{}</style><td>a</td><td>&eacute;b</td>") == "a éb"


def book_with(*names):
    book = ParcelBook()
    for n, name in enumerate(names):
        when = NOW + timedelta(minutes=n)
        book.apply(parse(name, when), when)
    return book


def test_order_for_another_day():
    book = book_with("kifli_order")
    (item,) = book.items(NOW)
    assert (item["allapot"], item["nap"], item["idoablak"]) == ("bejelentve", "2027-01-16", "08:00–09:00")
    book.advance(NOW)
    assert book.items(NOW)[0]["allapot"] == "bejelentve"
    tomorrow = datetime(2027, 1, 16, 0, 0, 5, tzinfo=NOW.tzinfo)
    book.advance(tomorrow)
    book.prune(tomorrow)
    (item,) = book.items(tomorrow)
    assert (item["allapot"], item["idoablak"]) == ("ma_erkezik", "08:00–09:00")
    done = tomorrow + timedelta(hours=9)
    assert book.apply(parse("kifli_done", done), done)["allapot"] == "kezbesitve"
    assert book.items(done)[0]["allapot"] == "kezbesitve"


def test_order_made_long_before():
    book = ParcelBook()
    early = NOW - timedelta(days=6)
    book.apply(parse("kifli_order", early), early)
    day = datetime(2027, 1, 16, 6, 0, tzinfo=NOW.tzinfo)
    book.advance(day)
    book.prune(day)
    assert book.items(day)[0]["allapot"] == "ma_erkezik"


def test_order_for_today_and_an_old_one():
    day = datetime(2027, 1, 16, 7, 0, tzinfo=NOW.tzinfo)
    assert parse("kifli_order", day)["allapot"] == "ma_erkezik"
    book = book_with("kifli_order")  # read again days later
    later = NOW + timedelta(days=5)
    book.advance(later)
    book.prune(later)
    assert book.parcels == {}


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


@pytest.mark.parametrize(("name", "courier"), [
    ("allegro_way", "dpd"), ("allegro_late", "packeta"), ("allegro_dhl", "dhl"), ("allegro_mpl", "mpl"), ("allegro_dpd_today", "dpd"), ("allegro_mpl_ready", "mpl"),
    ("allegro_mpl_done", "mpl"), ("allegro_fox_ready", "foxpost"), ("allegro_packeta", "packeta"),
    ("eo_box_depot", "expressone"), ("eo_box_failed", "expressone"), ("eo_box_today", "expressone"), ("eo_box_ready", "expressone"),
    ("eo_box_done", "expressone"),
])
def test_courier_behind_allegro(name, courier):
    assert parse(name)["futar_kod"] == courier


def test_day_in_january_from_a_december_mail():
    december = NOW.replace(year=2026, month=12, day=30)
    assert parse("allegro_way", december)["nap"] == "2027-01-18"


def test_allegro_and_the_courier_write_about_the_same_parcel():
    book = ParcelBook()
    for minutes, name in enumerate(("allegro_dpd_new", "allegro_way", "allegro_dpd_today", "allegro_today")):
        book.apply(parse(name), NOW + timedelta(minutes=minutes))
    (item,) = book.items(NOW)
    # Allegro's second mail knows less than the courier's
    assert (item["futar"], item["felado"], item["idoablak"]) == ("DPD", "Minta Sklep", "09:58–10:58")


def test_allegro_does_not_give_the_parcel_back_to_the_first_courier():
    book = ParcelBook()
    for minutes, name in enumerate(("allegro_dhl", "allegro_mpl_arrived", "allegro_dhl")):
        book.apply(parse(name), NOW + timedelta(minutes=minutes))
    (item,) = book.items(NOW)
    assert (item["futar"], item["felado"], item["nap"]) == ("MPL", "Minta Sklep", "2027-01-20")


@pytest.mark.parametrize("names", [
    ("allegro_fox_new", "allegro_packeta", "allegro_fox_ready"),
    ("allegro_fox_new", "allegro_fox_ready", "allegro_packeta"),
])
def test_parcel_handed_over_by_packeta_is_listed_once(names):
    book = ParcelBook()
    for minutes, name in enumerate(names):
        book.apply(parse(name), NOW + timedelta(minutes=minutes))
    (item,) = book.items(NOW)
    assert (item["id"], item["allapot"]) == ("CLFOX100000000000001", "atveheto")


def test_express_one_parcel_locker():
    book = ParcelBook()
    seen = []
    for hours, name in enumerate(("eo_box_depot", "eo_box_failed", "eo_box_today", "eo_box_ready", "eo_box_done")):
        book.apply(parse(name), NOW + timedelta(hours=hours))
        (item,) = book.items(NOW + timedelta(hours=hours))
        seen.append((item["allapot"], item["nap"]))
    assert seen == [("uton", TODAY), ("uton", "2027-01-16"), ("ma_erkezik", TODAY), ("atveheto", TODAY),
                    ("kezbesitve", TODAY)]
    assert book.items(NOW + timedelta(days=1)) == []


def test_failed_delivery_moves_the_parcel_to_the_new_day():
    book = ParcelBook()
    for hours, name in ((0, "eo_box_depot"), (1, "eo_box_today"), (8, "eo_box_failed")):
        book.apply(parse(name), NOW + timedelta(hours=hours))
    (item,) = book.items(NOW + timedelta(hours=8))
    assert (item["allapot"], item["nap"], item["idoablak"]) == ("uton", "2027-01-16", "")
    # a mail from before the failure that is read late does not bring the old day back
    book.apply(parse("eo_box_today"), NOW + timedelta(hours=1))
    (item,) = book.items(NOW + timedelta(hours=24))
    assert (item["allapot"], item["nap"], item["idoablak"]) == ("uton", "2027-01-16", "")
    book.apply(parse("eo_box_today", NOW + timedelta(days=1)), NOW + timedelta(days=1))
    (item,) = book.items(NOW + timedelta(days=1))
    assert (item["allapot"], item["nap"], item["idoablak"]) == ("ma_erkezik", "2027-01-16", "15:23–17:23")


def test_express_one_reference_number_is_enough():
    sender, subject, text = MAILS["eo_box_today"]
    assert parse_mail(sender, subject, text.replace("158000000000000000000002", ""), NOW)["id"] == "A000B1CDE2"


def test_late_flag_is_not_brought_back():
    late, newer = NOW + timedelta(hours=7), NOW + timedelta(hours=7, minutes=10)
    book = ParcelBook()
    book.apply(parse("eo_late", late), late)
    book.apply(parse("eo_today", newer), newer)
    book.apply(parse("eo_late", late), late)  # read again, for example after a restart
    (item,) = book.items(newer)
    assert (item["kesik"], item["idoablak"]) == (False, "13:22–15:22")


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
    assert book.received("CLFOX100000000000001", NOW)
    assert book.items(NOW) == []
    assert not book.received("nincs", NOW)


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
    assert book.received("feladott-CLFOX100000000000009", NOW)
    assert (len(book.items(NOW)), len(book.sent(NOW))) == (1, 0)


def test_not_posted_in_time():
    book = book_with("vinted_code")
    book.prune(datetime(2027, 1, 21, 12, 0, tzinfo=NOW.tzinfo))
    assert book.parcels
    book.prune(datetime(2027, 1, 22, 12, 0, tzinfo=NOW.tzinfo))
    assert not book.parcels


def test_vinted_news_about_an_unknown_parcel():
    assert not book_with("vinted_way").parcels


def test_received_does_not_come_back():
    book = book_with("gls_locker")
    later = NOW + timedelta(days=4)
    book.received("1234567890", later)
    for when in (later, later + timedelta(days=10)):
        book.prune(when)
        assert book.apply(parse("gls_locker"), NOW) is None  # the same mail read again
        assert book.items(when, codes=True) == []
    assert "kod" not in book.parcels["1234567890"]
    book.prune(later + timedelta(days=22))
    assert book.parcels == {}


def test_next_parcel_without_number_after_received():
    update = {"id": "", "futar_kod": "foxpost", "allapot": "atveheto"}
    book = ParcelBook()
    book.apply(update, NOW)
    book.received("foxpost-atveheto", NOW + timedelta(hours=1))
    assert book.apply(update, NOW) is None
    assert book.apply(update, NOW + timedelta(days=1))
    assert len(book.items(NOW + timedelta(days=1))) == 1


def test_new_attempt_drops_the_old_window():
    tomorrow = NOW + timedelta(days=1)
    no_window = ("noreply@gls-hungary.com", "GLS 1234567890 mai kézbesítése", "Csomagszám: 1234567890")
    book = book_with("gls_today")
    book.apply(parse_mail(*no_window, NOW), NOW + timedelta(minutes=5))
    assert book.items(NOW)[0]["idoablak"] == "11:00–14:00"  # same day: still valid
    assert book.apply(parse_mail(*no_window, tomorrow), tomorrow)
    assert book.items(tomorrow)[0]["idoablak"] == ""
    # yesterday's mail read again, for example from another mailbox
    book.apply(parse("gls_today"), NOW)
    assert book.items(tomorrow)[0]["idoablak"] == ""


@pytest.mark.parametrize(
    ("text", "amount"),
    [("12990 Ft", 12990), ("12 990 Ft", 12990), ("12.990 Ft", 12990), ("1.212.990 Ft", 1212990), ("2790,00 Ft", 2790),
     ("12.990,00 Ft", 12990), ("0.0 Ft", None), ("0 1234567890", None), ("990 1234567890", 990)],
)
def test_cash_on_delivery(text, amount):
    mail = ("noreply@gls-hungary.com", "GLS 1234567890 mai kézbesítése", f"Utánvét összege: {text} Csomagszám: 1234567890")
    assert parse_mail(*mail, NOW).get("utanvet") == amount


@pytest.mark.parametrize(
    ("subject", "text", "status"),
    [
        ("Sikertelen kézbesítés", "", "uton"),
        ("Értesítés", "Csomagodat ma nem kézbesítettük.", "uton"),
        ("Értesítés", "A csomag nem lett kézbesítve.", "uton"),
        ("Értesítés", "A csomagot nem sikerült kézbesíteni.", "uton"),
        ("Your parcel could not be delivered", "", "uton"),
        ("Sikertelen kézbesítés", "A csomag átvehető a csomagponton.", "atveheto"),
        ("Csomagod kézbesítve", "", "kezbesitve"),
        ("Csomagodat sikeresen kézbesítettük", "Ha nem kézbesítettük, írj nekünk.", "kezbesitve"),
        ("Your parcel has been delivered", "", "kezbesitve"),
    ],
)
def test_failed_delivery(subject, text, status):
    update = parse_mail("noreply@sameday.hu", subject, f"{text} Csomagszám: 12345678901", NOW)
    assert update["allapot"] == status


def test_sent_parcel_taken_off_does_not_come_back():
    book = book_with("fox_dropped")
    later = NOW + timedelta(days=4)
    assert book.received("feladott-CLFOX100000000000009", later)
    book.prune(later)
    assert book.apply(parse("fox_dropped"), NOW) is None
    assert book.sent(later) == book.items(later) == []
    assert "cimzett" not in book.parcels["feladott-CLFOX100000000000009"]


def test_second_click_does_not_take_off_the_other_direction():
    book = book_with("fox_dropped")
    book.apply(parse("fox_ready") | {"id": "CLFOX100000000000009"}, NOW)
    for _ in range(2):
        assert book.received("CLFOX100000000000009", NOW)
        assert (len(book.items(NOW)), len(book.sent(NOW))) == (0, 1)
    assert book.received("feladott-CLFOX100000000000009", NOW)
    assert book.sent(NOW) == []


def test_details_taken_off_before_the_update_are_dropped():
    old = {"id": "1", "futar_kod": "foxpost", "allapot": "atvette", "rejtve": True, "irany": "feladott",
           "frissitve": NOW.isoformat(), "elso": NOW.isoformat(), "kod": "123456", "cimzett": "Példa Péter"}
    assert ParcelBook({"feladott-1": old}).parcels["feladott-1"] == {
        "id": "1", "futar_kod": "foxpost", "allapot": "atvette", "rejtve": True, "irany": "feladott", "frissitve": NOW.isoformat(),
    }


def test_failed_delivery_of_a_sent_parcel():
    mail = ("noreply@dpd.hu", "Csomagod állapota", "Kedves Feladó! Csomagszám: 10000000000009 A csomag nem lett kézbesítve.")
    assert parse_mail(*mail, NOW)["allapot"] == "uton"


def test_mailbox_of_a_parcel_known_from_before():
    """Lists made by the earlier versions get it from the same mail read again."""
    book = book_with("gls_today")
    assert book.items(NOW)[0]["postafiokok"] == []
    assert book.apply(parse("gls_today") | {"postafiok": "a@example.com"}, NOW - timedelta(minutes=1)) is None
    assert book.items(NOW)[0]["postafiokok"] == ["a@example.com"]


def test_mail_without_number_finds_the_parcel_of_its_own_mailbox():
    book = ParcelBook()
    for pid, box in (("CLFOX1", "a@example.com"), ("CLFOX2", "b@example.com")):
        book.apply({"id": pid, "futar_kod": "foxpost", "allapot": "atveheto", "postafiok": box}, NOW)
    done = NOW + timedelta(hours=1)
    book.apply({"id": "", "futar_kod": "foxpost", "allapot": "kezbesitve", "postafiok": "b@example.com"}, done)
    assert {i["id"]: i["allapot"] for i in book.items(done)} == {"CLFOX1": "atveheto", "CLFOX2": "kezbesitve"}


FOX, EO, BOX = "CLFOX100000000000001", "158000000000000000000001", "ExoBox - Budapest, Minta tér 1. - Mintabolt"
ALZA = {"id": "1000000001", "felado": "Alza.hu", "allapot": "atveheto", "hely": "AlzaBox Budapest - Minta u. (Bolt)",
        "cim": "Minta u. 20, Budapest", "kod": "001234"}


@pytest.mark.parametrize(("name", "expected"), [
    ("eo_point", {"id": EO, "felado": "Minta Áruház", "allapot": "uton", "nap": "2027-01-16", "hely": BOX}),
    ("eo_soon", {"id": EO, "felado": "Minta Áruház", "allapot": "ma_erkezik", "nap": TODAY, "tol": "08:00", "ig": "08:10"}),
    ("fox_redirect", {"id": FOX, "felado": "Minta Kft", "allapot": "bejelentve", "hely": "FOXPOST A-BOX Minta tér"}),
    ("fox_redirected", {"id": FOX, "felado": "Minta Kft", "allapot": "uton", "hely": "FOXPOST A-BOX Minta tér"}),
    ("fox_collected", {"id": FOX, "felado": "Minta Kft", "allapot": "uton"}),
    ("fox_collected_locker", {"id": FOX, "allapot": "uton"}),
    ("fox_started", {"id": FOX, "felado": "Minta Anna", "allapot": "uton", "hely": "FOXPOST A-BOX Minta utca"}),
    ("fox_full", {"id": FOX, "allapot": "uton"}),
    ("fox_person", {"id": FOX, "allapot": "atveheto", "kod": "331", "hatarido": "2027-01-16T19:00",
                    "hely": "Minta Park az automatánk feletti területen"}),
    ("fox_code", {"id": "CLFOX100000000000002", "irany": "feladott", "allapot": "feladando", "cimzett": "Minta Anna", "kod": "123456789"}),
    ("mpl_old", {"id": "PBE8T10000001", "felado": "Minta Bolt", "allapot": "bejelentve", "utanvet": 35190}),
    ("mpl_office", {"id": "PN10000000001", "felado": "Minta Bolt", "allapot": "atveheto", "hely": "Budapest 1 posta",
                    "cim": "1111 Budapest, Minta tér 1", "hatarido": "2027-01-25T23:59"}),
    ("mpl_foreign", {"id": "LT100000001GB", "allapot": "atveheto", "hely": "Budapest 1 posta", "cim": "1111 Budapest, Minta tér 1",
                     "hatarido": "2027-01-31T23:59"}),
    ("mpl_customs", {"id": "LT100000001GB", "allapot": "uton"}),
    ("mpl_opinion", {"id": "PKVF100000001", "allapot": "kezbesitve"}),
    ("mpl_posted", {"id": "PIE8T10000002", "irany": "feladott", "allapot": "feladva"}),
    ("dpd_locker", {"id": "16380000000001", "felado": "DPD POLSKA SP. Z.O.O./Minta", "allapot": "atveheto", "hely": "DPD AlzaBox (Minta)",
                    "cim": "1111 BUDAPEST, MINTA U. 1", "kod": "123456", "hatarido": "2027-01-16T23:59"}),
    ("dpd_redirected", {"id": "16380000000001", "felado": "Minta SE", "allapot": "uton", "nap": "2027-01-18"}),
    ("packeta_posted", {"id": "Z1000000002", "irany": "feladott", "allapot": "uton"}),
    ("temu_packeta", {"id": "Z1000000001", "felado": "Minta Fulfilment", "futar_kod": "packeta", "allapot": "atveheto",
                      "hely": "Budapest, Minta tér 1", "kod": "ABCDE", "hatarido": "2027-01-22T23:59"}),
    ("temu_shipped", {"id": "PO-090-10000000000000001", "felado": "Temu", "allapot": "uton"}),
    ("temu_moving", {"id": "PO-090-10000000000000001", "felado": "Temu", "allapot": "uton"}),
    ("bhs_today", {"id": "BHS202701150000000001-1", "felado": "MINTA KFT", "allapot": "ma_erkezik", "nap": TODAY, "tol": "08:00", "ig": "17:00"}),
    ("hdt_tomorrow", {"id": "1000001", "felado": "Minta Telekom", "allapot": "uton", "nap": "2027-01-16"}),
    ("alza_late", {"id": "1000000001", "felado": "Alza.hu", "allapot": "uton", "nap": "2027-01-16"}),
    ("alza_last_day", ALZA | {"hatarido": "2027-01-17T23:59"}),
    ("alza_extended", ALZA | {"hatarido": "2027-01-19T23:59"}),
    ("alza_shop", {"id": "1000000002", "felado": "Alza.hu", "allapot": "atveheto", "hely": "Alza.hu Budapest - bemutatóterem",
                   "cim": "Minta krt. 5, Budapest", "kod": "123456", "hatarido": "2027-01-16T20:15"}),
    ("bhs_announced", {"id": "BHS202701150000000001-1", "felado": "MINTA KFT", "allapot": "bejelentve", "nap": "2027-01-16"}),
    ("hdt_announced", {"id": "1000001", "felado": "Minta Telekom", "allapot": "bejelentve"}),
    ("sprint_pickup", {"id": "CSK00000001", "felado": "Minta E.V", "allapot": "bejelentve", "utanvet": 12990}),
    ("kumi_announced", {"id": "00001000001", "felado": "Minta Kft", "allapot": "bejelentve", "utanvet": 80770}),
])
def test_recognised_more(name, expected):
    update = parse(name)
    courier = update.pop("futar_kod")
    if "futar_kod" in expected:
        assert courier == expected["futar_kod"]
    assert update == {k: v for k, v in expected.items() if k != "futar_kod"}


def test_courier_is_minutes_away():
    """The new, short window takes the place of the two hour one."""
    book = ParcelBook()
    book.apply(parse("eo_today"), NOW)
    later = NOW + timedelta(hours=6)
    assert book.apply(parse("eo_soon", later), later)
    assert summary(book.items(later)) == "Express One (14:00–14:10)"


def test_redirected_parcel_has_the_new_place():
    book = ParcelBook()
    for hours, name in enumerate(("fox_redirect", "fox_collected", "fox_full")):
        book.apply(parse(name), NOW + timedelta(hours=hours))
    (item,) = book.items(NOW + timedelta(hours=3))
    assert (item["allapot"], item["hely"]) == ("uton", "FOXPOST A-BOX Minta tér")


def test_redirected_to_another_day():
    book = ParcelBook()
    today = parse("dpd_redirected") | {"allapot": "ma_erkezik", "nap": TODAY, "tol": "10:00", "ig": "11:00"}
    book.apply(today, NOW)
    book.apply(parse("dpd_redirected"), NOW + timedelta(hours=1))
    (item,) = book.items(NOW + timedelta(hours=1))
    assert (item["allapot"], item["nap"], item["idoablak"]) == ("uton", "2027-01-18", "")


def test_extended_pickup_stays_on_the_list():
    book = ParcelBook()
    for days, name in enumerate(("alza_late", "alza_ready", "alza_last_day", "alza_extended")):
        book.apply(parse(name), NOW + timedelta(days=days / 2))
    later = NOW + timedelta(days=3)  # after the first deadline
    book.prune(later)
    (item,) = book.items(later)
    assert (item["allapot"], item["hatarido"]) == ("atveheto", "2027-01-19T23:59")
