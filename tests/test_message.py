"""Viber messages: made-up data in the couriers' wording."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.csomagfigyelo.book import ParcelBook
from custom_components.csomagfigyelo.const import DOMAIN
from custom_components.csomagfigyelo.parser import message_courier, parse_mail, parse_message

from .mails import MAILS
from .test_integration import ALL, imap, setup  # noqa: F401

NOW = datetime(2027, 1, 15, 8, 0, tzinfo=ZoneInfo("Europe/Budapest"))
TODAY = "2027-01-15"
GLS = ("GLS Hungary", "Kedves Minta Mária,\n\nMinta Kft. csomagod megérkezett a kiválasztott GLS Automata Minta tér: 1111 BUDAPEST Minta tér 1, "
       "ahol 2027.01.22-ig vehető át.\n\nNyitókód: 123456.\n\nFelmerülő kérdés esetén ügyfélszolgálatunk készséggel áll rendelkezésre: "
       "+36 29 886 700.\n(csomagszám: 1234567890)\n\nTöltsd le a telefonodra a GLS Hungary applikációt!\n\nÜdvözlettel: GLS")
FOX = ("FoxPost Zrt.", "Csomagod érkezett FOXPOST A-BOX Minta utca automatába. Átvehető: 2027:01:20 12:13-ig. Nyitókód: 111222333 FOXPOST")
EXPRESS = ("Express One Hungary Kft", "Ma Minta Áruház csomag érkezik: 13:22 - 15:22h( +36000000000 ).\n\nMódosítás: http://f.eone.hu/abcd1234 E1")
DPD = ("DPD Hungary Kft.", "A(z) 16380000000001 számú csomagot ma 16:01 - 17:01 kézbesítjük.\n\nUtánvét: 0.0 Ft.\n\nNyomon követés a "
       "www.dpdgroup.com/hu/mydpd/ -n aB1cD2eF3 kóddal.\n\nPIN-kód: 1234.\n\nÜdvözlettel:\nDPD")
DPD_FOREIGN = ("DPD Hungary Kft.", "A(z) 16380000000001 számú nemzetközi csomagot kézbesítjük Önnek 1-5 munkanapon belül.\n\nÜdvözlettel:\nDPD")
FOX_NEWS = {"id": "", "futar_kod": "foxpost", "allapot": "atveheto", "hely": "FOXPOST A-BOX Minta utca", "kod": "111222333", "hatarido": "2027-01-20T12:13"}


@pytest.mark.parametrize(("message", "expected"), [
    (GLS, {"id": "1234567890", "futar_kod": "gls", "allapot": "atveheto", "kod": "123456", "hatarido": "2027-01-22T23:59", "felado": "Minta Kft",
           "hely": "GLS Automata Minta tér", "cim": "1111 BUDAPEST Minta tér 1"}),
    (FOX, FOX_NEWS),
    (EXPRESS, {"id": "", "futar_kod": "expressone", "allapot": "ma_erkezik", "nap": TODAY, "tol": "13:22", "ig": "15:22", "felado": "Minta Áruház"}),
    (DPD, {"id": "16380000000001", "futar_kod": "dpd", "allapot": "ma_erkezik", "nap": TODAY, "tol": "16:01", "ig": "17:01"}),
    (DPD_FOREIGN, {"id": "16380000000001", "futar_kod": "dpd", "allapot": "bejelentve"}),
])
def test_recognised(message, expected):
    sender, text = message
    assert parse_message(sender, text, NOW) == expected
    assert parse_message("", text, NOW) == expected  # from the signature
    assert parse_message(sender, " ".join(text.split()), NOW) == expected


def test_not_a_courier():
    assert message_courier("Anya", FOX[1]) == ""
    for sender, text in (("Anya", FOX[1]), ("", "Szia, hazajössz ma 16:00 - 17:00?"), ("GLS Hungary", "Töltsd le az applikációt!"), ("", "")):
        assert parse_message(sender, text, NOW) is None


def mail(name, when=NOW):
    return parse_mail(*MAILS[name], when)


def message(book, message, when=NOW):
    return book.apply_message(parse_message(*message, when), when)


def ids(book, when=NOW):
    return [i["id"] for i in book.items(when)]


def test_message_belongs_to_the_waiting_parcel():
    book = ParcelBook()
    book.apply(mail("eo_processing"), NOW - timedelta(days=1))
    book.parcels["158000000000000000000001"]["nap"] = TODAY
    assert message(book, EXPRESS)["tol"] == "13:22"
    book.apply(mail("fox_started"), NOW)
    assert message(book, FOX)["kod"] == "111222333"
    assert sorted(ids(book)) == ["158000000000000000000001", "CLFOX100000000000001"]


@pytest.mark.parametrize(("news", "name"), [(EXPRESS, "eo_today"), (FOX, "fox_ready")])
def test_mail_and_message_in_any_order(news, name):
    first = ParcelBook()
    assert message(first, news)
    assert first.apply(mail(name), NOW + timedelta(minutes=1)) is None  # no news, only its number
    second = ParcelBook()
    assert second.apply(mail(name), NOW)
    assert message(second, news, NOW + timedelta(minutes=1)) is None
    assert ids(first) == ids(second) == [mail(name)["id"]]
    assert first.items(NOW)[0]["kovetes"] == second.items(NOW)[0]["kovetes"]


def test_two_parcels_without_a_number():
    book = ParcelBook()
    message(book, FOX)
    message(book, (FOX[0], FOX[1].replace("111222333", "444555666")), NOW + timedelta(minutes=30))
    assert len(book.items(NOW)) == 2
    # it is not known which of the two is meant, so it is a third one until the mail comes
    book = ParcelBook()
    book.apply(mail("fox_started") | {"id": "CLFOX100000000000008"}, NOW)
    book.apply(mail("fox_started") | {"id": "CLFOX100000000000009"}, NOW)
    message(book, FOX)
    assert len(book.items(NOW)) == 3
    book.apply(mail("fox_ready") | {"id": "CLFOX100000000000009"}, NOW + timedelta(minutes=5))
    assert sorted(i["allapot"] for i in book.items(NOW)) == ["atveheto", "uton"]


def test_notification_cut_short():
    """The phone may pass on only the beginning, without the number."""
    book = ParcelBook()
    message(book, (GLS[0], GLS[1].split("Felmerülő")[0]))
    message(book, GLS, NOW + timedelta(minutes=1))
    assert ids(book) == ["1234567890"]


def test_other_locker_is_another_parcel():
    book = ParcelBook()
    book.apply(mail("fox_started") | {"hely": "FOXPOST A-BOX Másik tér"}, NOW)
    message(book, FOX)
    assert len(book.items(NOW)) == 2


def test_parcel_of_packeta():
    """Foxpost writes about the parcels in the Z-BOXes, too."""
    book = ParcelBook()
    book.apply({"id": "Z1000000001", "futar_kod": "packeta", "allapot": "atveheto", "kod": "111222333"}, NOW)
    message(book, FOX)
    (item,) = book.items(NOW)
    assert (item["id"], item["futar"], item["hatarido"]) == ("Z1000000001", "Packeta", "2027-01-20T12:13")


async def test_action(hass, imap):  # noqa: F811
    await setup(hass, imap)
    events = []
    hass.bus.async_listen("csomagfigyelo_esemeny", lambda e: events.append(e.data))

    async def send(sender, text):
        data = {"futar": sender, "szoveg": text}
        result = await hass.services.async_call(DOMAIN, "uzenet", data, blocking=True, return_response=True)
        await hass.async_block_till_done()
        return result["felismert"]

    assert await send(*FOX) is True
    assert await send("Anya", "Vegyél tejet!") is False
    (item,) = hass.states.get(ALL).attributes["csomagok"]
    assert (item["allapot"], item["postafiokok"], "kod" in item) == ("atveheto", ["minta@example.com"], False)
    assert len(events) == 1
    # ticked off: the same notification does not bring it back
    await hass.services.async_call(DOMAIN, "atvettem", {"id": item["id"]}, blocking=True)
    assert await send(*FOX) is True
    assert hass.states.get(ALL).attributes["csomagok"] == [] and len(events) == 1
    await hass.services.async_call(DOMAIN, "uzenet", {"szoveg": GLS[1], "futar": None}, blocking=True)
    assert hass.states.get(ALL).state == "1"
