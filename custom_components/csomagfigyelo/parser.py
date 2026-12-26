"""Recognise courier mails (no Home Assistant imports, so it is easy to test).

``parse_mail`` turns one mail into an update: which parcel, whose, and what happened to it.
"""
from __future__ import annotations

from collections.abc import Collection
from datetime import datetime, timedelta
import html
import re
from typing import Any
from urllib.parse import unquote

BEJELENTVE = "bejelentve"
UTON = "uton"
MA_ERKEZIK = "ma_erkezik"
ATVEHETO = "atveheto"
KEZBESITVE = "kezbesitve"

# parcels the user sends to somebody else
SENT = "feladott"
FELADANDO = "feladando"
FELADVA = "feladva"
VAR_RA = "atvetelre_var"
ATVETTE = "atvette"

COURIERS: dict[str, dict[str, Any]] = {
    "gls": {"name": "GLS", "domains": ("gls-hungary.com", "gls-group.eu", "gls-group.com"),
            "track": "https://gls-group.eu/HU/hu/csomagkovetes?match={id}"},
    "expressone": {"name": "Express One", "domains": ("expressone.hu",),
                   "track": "https://tracking.expressone.hu/"},
    "foxpost": {"name": "Foxpost", "domains": ("foxpost.hu",),
                "track": "https://foxpost.hu/csomagkovetes?code={id}"},
    "mpl": {"name": "MPL", "domains": ("posta.hu",),
            "track": "https://posta.hu/nyomkovetes/nyitooldal?ids={id}"},
    "dpd": {"name": "DPD", "domains": ("dpd.hu", "dpd.com", "dpdgroup.com"), "track": ""},
    "packeta": {"name": "Packeta", "domains": ("packeta.hu", "packeta.com"),
                "track": "https://tracking.packeta.com/hu/?id={id}"},
    "alza": {"name": "AlzaBox", "domains": ("alza.hu",), "track": ""},
    "gw": {"name": "Gebrüder Weiss", "domains": ("gw-world.com",), "track": ""},
    "ups": {"name": "UPS", "domains": ("ups.com",),
            "track": "https://www.ups.com/track?loc=hu_HU&tracknum={id}"},
    "temu": {"name": "Temu", "domains": ("temu.com",), "track": ""},
    "eurodis": {"name": "Eurodis", "domains": ("eurodis.com",), "track": ""},
    "sameday": {"name": "Sameday", "domains": ("sameday.hu",), "track": ""},
    "dhl": {"name": "DHL", "domains": ("dhl.com", "dhl.hu"), "track": ""},
    "fedex": {"name": "FedEx", "domains": ("fedex.com",), "track": ""},
    "bhs": {"name": "BHS Express", "domains": ("bhstrans.hu",), "track": ""},
    "hdt": {"name": "Home Delivery Team", "domains": ("homedt.hu",),
            "track": "https://www.homedt.hu/track?track_number={id}"},
    "kumi": {"name": "Kumi Futár", "domains": ("kumifutar.hu",), "track": ""},
    "cssprint": {"name": "CS-SPRINT", "domains": ("cs-sprint.hu",), "track": ""},
    # groceries with their own drivers
    "kifli": {"name": "Kifli.hu", "domains": ("kifli.hu",), "track": ""},
    # not a courier, but it writes to the seller about every step
    "vinted": {"name": "Vinted", "domains": ("vinted.hu", "vinted.com"), "track": ""},
    # a marketplace: it writes about the parcel, and passes on the mails of the courier
    "allegro": {"name": "Allegro", "domains": ("allegro.com", "allegro.hu", "allegromail.com"), "track": "",
                # the rest is a lot of news; whole addresses, because Gmail does not search for a part of a word
                "from": ("ertesitesek@allegro.com", "ertesitesek@allegro.hu", "ertesitesek@allegromail.com")},
}
_SHOPS = ("alza", "temu", "kifli", "vinted", "allegro")
_COURIER_DOMAIN = re.compile("|".join(
    rf"(?P<{key}>{'|'.join(rf'(?<![\w-]){re.escape(d)}' for d in courier['domains'])})"
    for key, courier in COURIERS.items() if key not in _SHOPS
), re.I)

_TIME = r"(\d{1,2}:\d{2})(?::\d{2})?"
_WINDOW = re.compile(
    r"(?:tervezett kézbesítés|várható érkezés|várhatóan|előreláthatóan|\bETA)[^0-9]{0,40}"
    + _TIME + r"\s*(?:-|–|—|és)\s*" + _TIME,
    re.I,
)
_DATE = r"(\d{4})[.\-/]\s?(\d{1,2})[.\-/]\s?(\d{1,2})"
# 12990, 12 990 or 12.990 (a longer digit group is already the next number, such as the parcel's)
_COD = re.compile(r"(?:utánvét|árufizetési)(?:\s+összege?)?\s*:\s*([1-9]\d{0,2}(?:[ .,]\d{3})+(?!\d)|\d+)", re.I)
# "nem lett kézbesítve" also contains "kézbesítve"
_FAILED = re.compile(
    r"sikertelen\w* (?:kézbes|kiszáll|átad)|(?:kézbesítés|kiszállítás|átadás)\w* sikertelen"
    r"|\bnem (?:\w+ ){0,2}?kézbesít(?:ve|ett|eni|ésre)"
    r"|(?:not|n't) (?:be |been )?delivered|delivery (?:attempt )?(?:has )?failed|(?:failed|unsuccessful) delivery",
    re.I,
)
_IGNORE = re.compile(r"számla érkezett|dinamikus csomagkövetés", re.I)  # invoices and newsletters
# Mails about parcels the user has sent. "Minta Kft. által feladott" is an incoming one.
_SENT = re.compile(
    r"(?:kedves|tisztelt) feladó\b|parcellocker dropoff|utánvét értesítő|sikeres megrendelés"
    r"|igazolás.{0,20} csomagfeladás|\ba címzett\b.{0,20} átvette|előkészítettük átadásra"
    r"|részére küldendő csomagod|csomagautomata szolgáltatás igénybevétele|a kiválasztott címzettnek kézbesítjük"
    r"|(?:általad|\bön által) feladott|feladott csomagod(?:at)?\b.{0,60} átvette",
    re.I,
)
# the words that can stay in a bug report (see outline); no names, so "futár" and "posta" only as they are
_USUAL_WORD = re.compile(
    r"(?:csomag|küldemény|kézbes|kiszáll|szállít|érkez|megérkez|átve|átad|feladás|felad(?:ott|va)|automat|csomagpont|csomagautomat"
    r"|rendelés|sikertelen|sikeres|értesít|visszaigazol|késés|késik|késni|visszaküld|raktár|depó|nyitókód|átirányít|elindul|elindít)\w*"
    r"|a|az|és|is|nem|ma|holnap|mai|holnapi|úton|van|volt|lesz|vár|várja|önre|rád|ön|már|még|új|most|hamarosan|futár|futárnál|futárunk"
    r"|your|parcel|package|shipment|delivery|delivered|deliver|is|the|on|its|way|out|for|today|tomorrow|ready|pickup|order|has|been|not|failed",
    re.I,
)
_ADDRESS = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
_LINK_DATA = re.compile(r"parcel_id=\d+|shippingRole=\w+")
_FORWARDED = re.compile(r"^\s*(?:(?:fwd?|fw|továbbítva|továbbítás|továbbítom|tov|vs|tr|wg)\s*:\s*)+", re.I)
_ORIGINAL_SENDER = re.compile(r"\b(?:feladó|from|küldő|von)\s*:[^@]{0,120}?(" + _ADDRESS + ")", re.I)


def courier_of(sender: str) -> str | None:
    """Courier key from the sender's address."""
    domain = (sender or "").rsplit("@", 1)[-1].strip(" >").lower()
    for key, courier in COURIERS.items():
        if any(domain == d or domain.endswith("." + d) for d in courier["domains"]):
            return key
    return None


def unwrap(sender: str, subject: str, text: str) -> tuple[str, str, str]:
    """Original sender, subject and text of a mail that the user forwarded from another mailbox."""
    if courier_of(sender) or not (prefix := _FORWARDED.match(subject or "")):
        return sender, subject, text
    plain = html.unescape(text or "")
    for match in _ORIGINAL_SENDER.finditer(plain[:4000]):
        if courier_of(match[1]):
            subject, rest = subject[prefix.end():], plain[match.end():]
            # the rest of the header (date, subject, recipient) is not part of the mail
            at = rest[:600].find(subject.strip()) if subject.strip() else -1
            rest = rest[at + len(subject.strip()):] if at >= 0 else rest
            # html_to_text and the IMAP template put these before the header
            return match[1], subject, " ".join((rest, *_LINK_DATA.findall(plain[:match.start()])))
    return sender, subject, text


def address_of(sender: str) -> str:
    """The bare address, in lower case."""
    match = re.search(_ADDRESS, sender or "")
    return match[0].lower() if match else ""


def names_a_courier(sender: str, subject: str, text: str) -> bool:
    """A forwarded mail that says it was a courier's. Anybody can write that into a mail."""
    return unwrap(sender, subject, text)[0] != sender


def may_be_parcel_mail(sender: str, subject: str, forwarders: Collection[str] = ()) -> bool:
    """Whether the text of the mail is worth reading."""
    return bool(courier_of(sender) or (address_of(sender) in forwarders and _FORWARDED.match(subject or "")))


def unrecognised_courier(sender: str, subject: str, text: str, forwarders: Collection[str] = ()) -> tuple[str, str]:
    """For a mail that parse_mail made nothing of: whose it was, and its outlined subject. Empty if it is no loss."""
    if address_of(sender) in forwarders:
        sender, subject, text = unwrap(sender, subject, text)
    courier = courier_of(sender) or ""
    subject, text = clean_text(subject), clean_text(text or "")
    if not courier or _IGNORE.search(subject) or _IGNORE.search(text[:200]):
        return "", ""
    if courier == "allegro" and address_of(sender).partition("@")[0] != "ertesitesek":
        return "", ""
    if courier in _SHOPS and not re.search(r"csomag|kézbes|kiszáll|futár|átve[hv]", subject, re.I):
        return "", ""  # shops send a lot of news
    return courier, outline(subject)


def outline(subject: str) -> str:
    """The subject without anything personal: only the usual words of the couriers stay in it."""
    words = (word if _USUAL_WORD.fullmatch(word) else "#" if any(c.isdigit() for c in word) else "…"
             for word in re.findall(r"\w+", subject))
    return re.sub(r"…(?: …)+", "…", " ".join(words))[:120]


def html_to_text(raw: str) -> str:
    """What the IMAP template does: the useful links and the text of a HTML mail.

    Microsoft's link protection puts the original link URL-encoded into its own.
    """
    links = " ".join(_LINK_DATA.findall(unquote(raw)))
    text = re.sub(r"(?is)<(style|script|head)\b.*?</\1>", " ", raw)
    text = re.sub(rf"(?s)<(?!{_ADDRESS}>)[^>]+>", " ", text)
    return f"{links} {re.sub(r'\s+', ' ', text)}".strip()


def clean_text(text: str) -> str:
    """Plain text on one line, from plain text, HTML or Markdown-like mail bodies."""
    text = re.sub(r"(?is)<(style|script|head)\b.*?</\1>", " ", text or "")
    text = html.unescape(re.sub(rf"(?s)<(?!{_ADDRESS}>)[^>]+>", " ", text))
    text = re.sub(r"\]\(\S*?\)", " ", text)  # Markdown link targets
    text = re.sub(r"[\u200b-\u200f\u034f\u00ad\ufeff]", "", text)
    return re.sub(r"[\s|*\[\]]+", " ", text).strip()


def _first(patterns: tuple[str, ...] | str, *texts: str, flags: int = re.I) -> str:
    for pattern in (patterns,) if isinstance(patterns, str) else patterns:
        for text in texts:
            if match := re.search(pattern, text, flags):
                return match[1].strip(" .,:-")
    return ""


def _day(text: str, before: str) -> str:
    match = re.search(before + r"[^0-9]{0,30}" + _DATE, text, re.I)
    if not match:
        return ""
    try:
        return datetime(int(match[1]), int(match[2]), int(match[3])).date().isoformat()
    except ValueError:
        return ""


def _deadline(text: str, before: str) -> str:
    """ISO date and time until the parcel can be picked up (end of day if no time is given)."""
    day = _day(text, before)
    if not day:
        return ""
    time = re.search(before + r"[^0-9]{0,30}" + _DATE + r"\.?\s*" + _TIME, text, re.I)
    return f"{day}T{time[4].zfill(5) if time else '23:59'}"


def _gls(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    pid = _first((r"csomagszám:?\s*(\d{8,14})", r"(\d{8,14}) számú csomag"), text) or _first(
        (r"GLS (\d{8,14}) mai", r"(\d{8,14}) számú csomag"), subject
    )
    shop = _first(r"feladó:\s*(.{2,60}?)\s*(?:csomagszám|felhívjuk|átvételi|utánvét|$)", text)
    out = {"id": pid, "felado": shop}
    if "mai kézbesítése" in subject:
        return out | {"allapot": MA_ERKEZIK}
    if "Automatába helyezés" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": _first(r"GLS Automata:\s*(.{3,80}?)\s*(?:automata megnyitása|nyitókód)", text),
            "kod": _first(r"nyitókód:\s*(\d{4,10})", text),
            "hatarido": _deadline(text, "átvételi határidő"),
        }
    if "elégedettségi" in subject:
        # The survey goes out after the delivery; the parcel number is only in its link
        pid = _first(r"parcel_id=(\d{8,14})", text)
        if pid and "shippingRole=shipper" not in text:
            return {"id": pid, "allapot": KEZBESITVE}
        return None
    if re.search(r"csomag\s?információ", subject, re.I):
        return out | {"allapot": BEJELENTVE, "nap": _day(text, "tervezett kézbesítés"),
                      "hely": _place(_first(r"GLS Átadópont:\s*(.{3,80}?)\s*utánvét", text))}
    if "Csomagja érkezik" in subject:
        # somebody has posted it in a parcel locker, and the courier has picked it up
        return {
            "id": _first(r"(\d{8,14}) csomagszámon", text),
            "allapot": UTON,
            "felado": _first(r"feladó neve és címe:\s*([^,\d]{2,40}),", text),
            "hely": _place(_first(r"címzett neve és címe:\s*(.{3,120}?)[\s.]*(?:utánvét|a belföldi)", text)),
        }
    return _generic(subject, text, when, out) if pid else None


def _expressone(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    pid = _first((r"(?<!\d)(\d{20,26})(?!\d)", r"Ref\. nr\.: ((?=\w*\d)[A-Z0-9]{6,30})\b"), text)
    out = {"id": pid, "felado": _first((r"a\(z\) (.{2,40}?) partnerünk", r"\d\), (.{2,40}?) partnerünk",
                                        r"!\s*(.{2,40}?) által \d{15}", r"\) számú (.{2,40}?) csomagja átvételre",
                                        r"nyilvántartott, (.{2,40}?) partnerünk"), text)}
    place = _place(_first((r"(?:átvételi pont|kézbesítési|átvételi hely) (?:cím)?adat\w*: Név: (.{3,80}?) Cím:",
                           r"átvevőhelyen: (.{3,80}?) Az átvételhez"), text))
    if "Késik" in subject:
        update = out | {"allapot": MA_ERKEZIK, "kesik": True}
        late = re.search(
            r"kézbesítési időpont:\s*(\d{1,3}) perc múlva.{0,40}?" + _TIME + " időpont", text, re.I
        )
        if late:
            hour, minute = (int(x) for x in late[2].split(":"))
            # counted from midnight, because "24:00" is not a time for datetime
            midnight = when.replace(hour=0, minute=0, second=0, microsecond=0)
            eta = midnight + timedelta(hours=hour, minutes=minute + int(late[1]))
            if eta.date() == when.date():
                update["ig"] = eta.strftime("%H:%M")
        return update
    if soon := re.search(r"futárunk (\d{1,2}) percen belül", text):
        update = out | {"allapot": MA_ERKEZIK, "tol": when.strftime("%H:%M")}
        eta = when + timedelta(minutes=int(soon[1]))
        return update | {"ig": eta.strftime("%H:%M") if eta.date() == when.date() else "23:59"}
    if pid and "átvehető" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": place,
            "cim": _first(rf"Nyitvatartás: {re.escape(place)} (.{{3,80}}?) Hétfő:", text) if place else "",
            "kod": _first(r"nyitókód: ((?=\w*\d)[A-Z0-9]{4,12})\b", text),
            "hatarido": _deadline(text, "legkésőbb az alábbi időpontig veheti át"),
        }
    if _FAILED.search(subject):
        return out | {"allapot": UTON, "nap": _day(text, "kézbesítését a"), "hely": place}
    if "kézbesítés ma" in subject or "ma érkezik" in subject:
        return out | {"allapot": MA_ERKEZIK, "hely": place}
    if "kézbesítve" in subject:
        return out | {"allapot": KEZBESITVE}
    if re.search(r"feldolgozás\w* megkezd", f"{subject} {text[:300]}"):
        return out | {"allapot": UTON, "nap": _day(text, "várhatóan"), "hely": place}
    if pid and "érkezik átvételi pontra" in subject:
        return out | {"allapot": UTON, "nap": _day(text, "várhatóan"), "hely": place}
    if pid and "Előzetes értesítés" in subject:  # without a number it stays among the unrecognised ones
        return out | {"allapot": BEJELENTVE, "nap": _day(text, "várhatóan"), "hely": place}
    return _generic(subject, text, when, out) if pid else None


def _foxpost(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"(CLFOX\d{8,})", text),
           "felado": _first((r"értesítünk, hogy (.{2,60}?) által feladott", r"amelyet (.{2,60}?) adott fel",
                             r"feladó:\s*(.{2,60}?)\s*csomagszám", r"csomagodat (?!futár)(.{2,60}?) partnerünk átadta",
                             r"hogy (.{2,60}?) csomagot adott fel", r"hogy (.{2,60}?) által küldött"), text)}
    if "megérkezett" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": _first(r"megnevezése:\s*(.{3,80}?)\s*csomagautomata pontos címe", text),
            "cim": _first(r"pontos címe:\s*(.{3,80}?)\s*megközelítés", text),
            "kod": _first(r"nyitókód:\s*(\d{4,12})", text),
            "hatarido": _deadline(text, "átvétel határideje"),
            # Packeta has handed it over, and has written about it under its own number
            "masik_id": _first(r"Packeta azonosítószáma:\s*(Z\d{10})\b", text),
        }
    if "raktárunkban van" in subject:
        return out | {"allapot": UTON,
                      "hely": _first(r"kiszállításra kerül ide:\s*(.{3,80}?)\s*amint átvehető", text)}
    if "Előértesítés" in subject:
        return out | {"allapot": BEJELENTVE}
    if "átirányít" in subject:  # the locker is full; sent before the parcel is posted, or on its way
        return out | {"allapot": BEJELENTVE if "még nem adták át" in text else UTON,
                      "hely": _first(r"következő (?:átvételi pontra|automatába):\s*(.{3,80}?)\.? (?:kézbesítés típusa|automatánk)", text)}
    if "elindult feléd" in subject:
        return out | {"allapot": UTON, "hely": _first(r"küldeményed a\(z\) (.{3,80}?) (?:átvételi pontra|FOXPOST automatába)", text)}
    if "begyűjtöttük" in subject or "felszabaduló helyre várakozik" in subject:
        return out | {"allapot": UTON}
    if "személyesen átveheted" in subject:  # the locker is full, a colleague hands it over next to it
        until = re.search(_DATE + r" \([^)]{3,12}\) \d{1,2}:\d{2} ?[-–] ?" + _TIME, text)
        return out | {"allapot": ATVEHETO, "kod": _first(r"csomagod kódja:\s*(\d{2,12})", text),
                      "hely": _first(r"között a\(z\) (.{3,120}?) található", text),
                      "hatarido": f"{until[1]}-{until[2].zfill(2)}-{until[3].zfill(2)}T{until[4].zfill(5)}" if until else ""}
    if "csomagküldés teljesült" in subject:
        return out | {"allapot": KEZBESITVE}  # without a number, see ParcelBook
    return None


def _mpl(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"(?:csomag|küldemény) ?azonosító(?:ja)?:?\s*([A-Z]{2}[A-Z0-9]{8,28})", text),
           "felado": _first(r"feladó:\s*(.{2,60}?)\s*(?:csomag|küldemény)azonosító", text)}
    if "kézbesítőnél van" in subject:
        return out | {"allapot": MA_ERKEZIK}
    if "adtak fel" in subject or subject == "Csomagküldemény":
        return out | {"allapot": BEJELENTVE}
    if subject == "Online fizetés":  # the customs duty can be paid, the parcel is in the country
        return out | {"allapot": UTON}
    if done := re.search(r"\b([A-Z]{2}[A-Z0-9]{8,28}) küldemény kézbesítése sikeresen megtörtént", text):
        return {"id": done[1], "allapot": KEZBESITVE}
    if "sikeres kézbesítéséről" in subject:
        return out | {"allapot": KEZBESITVE}
    if "megérkezett az országba" in subject:
        return out | {"allapot": UTON}
    if "Csomagautomat" in text and "érkezett" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": _first(r"átvétel helye:\s*(.{3,80}?)\s*átvétel címe", text),
            "cim": _first(r"átvétel címe:\s*(.{3,80}?)\s*(?:a térkép|feladó)", text),
            "kod": _first(r"nyitókódot:\s*(\d{4,10})", text),
            "hatarido": _deadline(text, "-tól"),
        }
    if until := re.search(_DATE + r"\.?-ig átvehető az alábbi|átvehető az alábbi helyszínen " + _DATE + r"\.?-ig", text):
        year, month, day = (int(n) for n in until.groups() if n)
        return out | {  # a post office or a PostaPont
            "allapot": ATVEHETO,
            "hely": _first(r"átvétel helye:\s*(.{3,80}?)\s*átvétel címe", text),
            "cim": _first(r"átvétel címe:\s*(.{3,80}?)\s*(?:nyitvatartás|a térkép)", text),
            "hatarido": f"{year}-{month:02}-{day:02}T23:59",
        }
    return _generic(subject, text, when, out)


def _dpd(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"(?<!\d)(\d{14})(?!\d)", subject, text),
           "felado": _first((r"\d{14} (?!nemzetközi )(.{2,40}?) küldemény", r"sender: (.{2,60}?) recipient:"),
                            subject, text)}
    if "sikeres kézbesítés" in subject:
        return out | {"allapot": KEZBESITVE}
    if "átvételi lehetőség" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": _first(r"csomagautomata címe.*\b(DPD (?:(?!DPD ).){3,60}?)[\s']*\d{14}", text),
            "cim": _first(r"csomagautomata címe.*?\d{14}\s*(\d{4} .{5,80}?)\s*információk", text),
            "kod": _first(r"pinkód:\s*(\d{4,10})", text),
            # until midnight on the day after the mail, then it goes back to the depot
            "hatarido": f"{(when + timedelta(days=1)).date()}T23:59" if "másnap éjfélig" in text else "",
        }
    if "redirected successfully" in subject:
        return out | {"allapot": UTON, "nap": _day(text, "will be delivered on"),
                      "felado": _first(r"your parcel from (.{2,60}?) (?:c/o|will be)", text)}
    if "mai kézbesítés" in subject:
        return out | {"allapot": MA_ERKEZIK}
    if "feladás" in subject:
        return out | {"allapot": BEJELENTVE}
    if "shipment has been sent" in subject:
        return out | {"allapot": UTON}
    if "előkészítés" in subject:
        return out | {"allapot": BEJELENTVE, "felado": _first(r"a\(z\) (.{2,40}?) partnerünk", text)}
    return _generic(subject, text, when, out)


_MONTHS = ("jan", "feb", "már", "ápr", "máj", "jún", "júl", "aug", "sze", "okt", "nov", "dec")
_KIFLI_TIME = re.compile(
    rf"(\d{{4}})\.\s*({'|'.join(_MONTHS)})\w*\.?\s*(\d{{1,2}})\.\s*{_TIME}\s*[-–]\s*(?:{_TIME}|ig\b)", re.I
)


def _kifli(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    """The order has the day and the time; the next mail comes only after the delivery."""
    out = {"id": _first(r"#(\d{8,12})\b", subject, text), "felado": "Kifli.hu"}
    if not out["id"]:
        return None
    if subject.startswith("Milyen volt a vásárlásod"):
        return out | {"allapot": KEZBESITVE}
    if not subject.startswith("Megrendelés") or not (time := _KIFLI_TIME.search(text)):
        return None
    try:
        day = datetime(int(time[1]), _MONTHS.index(time[2].lower()) + 1, int(time[3])).date()
    except ValueError:
        return None
    out |= {"nap": day.isoformat(), "tol": time[4].zfill(5), "ig": (time[5] or "").zfill(5)}
    if not time[5]:  # express: "19:45-ig", that is from now on
        out |= {"tol": when.strftime("%H:%M") if day == when.date() else "", "ig": time[4].zfill(5)}
    if day == when.date():
        return out | {"allapot": MA_ERKEZIK}
    return out | {"allapot": BEJELENTVE, "idopontra": True}  # see ParcelBook.advance


def _packeta(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    number = re.search(r"\bZ ?(\d{3}) ?(\d{4}) ?(\d{3})\b", text)
    out = {"id": "Z" + "".join(number.groups()) if number else "",
           "felado": _first((r"csomagja feladótól (.{2,40}?) átvételre", r"\bAz? (.{2,40}?) feladó", r"Webáruház (.{2,40}?) átadta"), text, flags=0)}
    if "készen áll" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": _first((r"kézbesítik:\s*(.{3,80}?)\s*mutasd", r"átvevőhelyen:\s*(.{3,80}?)\s*az átvételhez"), text),
            "kod": _first((r"rekesz kinyitásához\s*((?:\d ?){4,8})", r"szükséges jelszó:?\s*([A-Z0-9]{4,10})\b"), text).replace(" ", ""),
            "hatarido": _deadline(text, "átvehető legkésőbb") or _deadline(text, "legkésőbb az alábbi napon"),
        }
    if "elfogadták a szállításra" in subject:
        return out | {"allapot": UTON}
    return _generic(subject, text, when, out) if out["id"] else None


def _month_day(text: str, before: str, when: datetime) -> str:
    """ISO date from "12 nov.", which has no year."""
    match = re.search(before + rf"\D{{0,40}}?\b(\d{{1,2}}) ({'|'.join(_MONTHS)})", text, re.I)
    if not match:
        return ""
    month = _MONTHS.index(match[2].lower()) + 1
    try:
        # in December a day in January is next year's
        return datetime(when.year + (month < when.month - 6), month, int(match[1])).date().isoformat()
    except ValueError:
        return ""


def _allegro(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    """Allegro's own mails. The courier's mails use the same number, see ParcelBook."""
    number = re.search(r"küldemény ?azonosító(?:ja)? (\D{2,100}?) ((?=[A-Z0-9]*\d{8})[A-Z0-9]{8,30})\b", text, re.I)
    if not number:
        return None
    courier = next((k for k, c in COURIERS.items()
                    if k not in _SHOPS and re.search(rf"\b{re.escape(c['name'])}\b", number[1], re.I)), "allegro")
    out = {"id": number[2], "futar_kod": courier, "felado": "Allegro", "bolt": True}
    if "futár ma érkezik" in subject:
        return out | {"allapot": MA_ERKEZIK}
    if re.search(r"csomagod már úton van|késedelmes küldemény", subject, re.I):
        return out | {"allapot": UTON, "nap": _month_day(text, r"várható (?:kiszállítás|kézbesítés)", when)}
    return None


def _passed_on(text: str) -> str | None:
    """Whose mail Allegro has passed on: the couriers sign with their web or mail address."""
    if match := _COURIER_DOMAIN.search(text):
        return match.lastgroup
    return "mpl" if "Magyar Posta" in text else None


def _alza(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    """AlzaBox and Alza's own shops: home deliveries are announced by the courier itself."""
    out = {"id": _first(r"(?<!\d)(\d{9,11})(?!\d)", subject), "felado": "Alza.hu"}
    if "késve érkezik" in subject and "az átvételre" in text:
        return out | {"allapot": UTON, "nap": _day(text, "várható időpontja legkésőbb")}
    if subject.startswith("Vedd át") or re.search(r"utolsó nap, amikor|átvételének meghosszabbítása", subject):
        box = _first((r"megérkezett a\(z\)\s*(.{3,80}?)\s*AlzaBoxba", r"\bvár(?: rád)? itt: AlzaBox - (.{3,80}?)\s*,",
                      r"\bitt vár rád: AlzaBox - (.{3,80}?)\s*,"), text)
        shop = _first(r"készen áll az átvételre (.{3,80}?) üzletünkben", text)
        if not box and not shop:
            return None
        update = out | {
            "allapot": ATVEHETO,
            "hely": f"AlzaBox {box}" if box else shop,
            "cim": _first(r"\b(?:címe|cím):\s*(.{3,80}?)\s*\.?\s*(?:\(|térkép)", text),
            "kod": _first(r"határideje\s*(\d{3} ?\d{3})\b", text).replace(" ", ""),
        }
        if until := re.search(r"\b(\d{1,2})\.(\d{1,2})\.\s*" + _TIME, text):
            year = when.year + (int(until[1]) < when.month)
            update["hatarido"] = f"{year}-{int(until[1]):02}-{int(until[2]):02}T{until[3].zfill(5)}"
        return update
    if "átvetted" in text and "Köszönjük a megrendelést" in subject:
        return out | {"allapot": KEZBESITVE}
    return None


def _gw(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first((r"(?<!\d)(\d{8,12}) sz\. küldem", r"(?<!\d)(\d{8,12}) azonosító"), text),
           "felado": _first(r"A\(z\) (?:www\.)?(\S{3,40}) partnerünk", text)}
    if not out["id"]:
        return None
    today = re.search(r"mai napon kerül kiszállításra", text, re.I)
    return out | {"allapot": MA_ERKEZIK if today else UTON}


def _ups(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"\b(1Z[0-9A-Z]{16})\b", text),
           "felado": _first(r"a következőtől:\s*(.{2,60}?)\s*értesítések", text)}
    if "holnap" in (subject + text[:200]).lower():
        return out | {"allapot": UTON, "nap": (when + timedelta(days=1)).date().isoformat()}
    return _generic(subject, text, when, out)


def _temu(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    """Temu's "out for delivery" can be days early, so it only counts as on the way."""
    out = {"id": _first(r"(PO-[\d-]{10,})", subject), "felado": "Temu"}
    if "megérkezett az átvevőpontra" in subject:  # Packeta's mail, passed on
        update = _packeta("készen áll", text, when)
        return update | {"futar_kod": "packeta"} if update and update["id"] else None
    if re.search(r"rendelésed kézbesítés[eé]?ről", subject, re.I) or (
        "kézbesítették" in text[:300] and not _FAILED.search(text[:300])
    ):
        return out | {"allapot": KEZBESITVE}
    if re.search(r"kézbesítés alatt|kézbesítésre|^rendelés úton|szállítási állapota frissült", subject, re.I):
        return out | {"allapot": UTON}
    return None


def _eurodis(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    # The Hungarian partner delivers it under the same number
    return {"id": _first(r"(?<!\d)(\d{20,26})(?!\d)", text), "allapot": UTON,
            "felado": _first(r"melyet a (.{2,40}?) nev", text)}


def _bhs(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"csomagszám:?\s*(BHS[\d-]{8,30})", text), "felado": _first(r"feladó:\s*(.{2,60}?)\s*csomagszám", text)}
    if out["id"] and "mai napon kézbesítjük" in text:
        return out | {"allapot": MA_ERKEZIK}
    if out["id"] and "készített össze" in text:
        return out | {"allapot": BEJELENTVE, "nap": _day(text, "tervezett kézbesítés")}
    return _generic(subject, text, when, out) if out["id"] else None


def _cssprint(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"\b(CSK\d{6,12})\b", text, subject),
           "felado": _first(r"megbízó cégnév:\s*(.{2,60}?)\s*(?:\d{3,8}\s*)?árufelvétel várható", text)}
    if out["id"] and "árufelvétel megrendelve" in text:
        return out | {"allapot": BEJELENTVE}
    return _generic(subject, text, when, out) if out["id"] else None


def _hdt(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"küldemény azonosító:\s*(\d{5,12})", text), "felado": _first(r"feladó:\s*(.{2,40}?)\s*(?:kövesse|megrendelés adatai)", text)}
    if out["id"] and (day := re.search(r"önnek (ma|holnap) küldeménye érkezik", text, re.I)):
        if day[1].lower() == "ma":
            return out | {"allapot": MA_ERKEZIK}
        return out | {"allapot": UTON, "nap": (when + timedelta(days=1)).date().isoformat()}
    if out["id"] and "küldeményküldés" in subject:
        return out | {"allapot": BEJELENTVE}
    return _generic(subject, text, when, out) if out["id"] else None


def _kumi(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"küldemény azonosítója:\s*((?:\d ?){8,14})", text).replace(" ", ""),
           "felado": _first(r"partnerünk \((.{2,60}?)\)", text)}
    if out["id"] and "Előzetes szállítási információ" in subject:
        return out | {"allapot": BEJELENTVE}
    return _generic(subject, text, when, out) if out["id"] else None


def _place(text: str) -> str:
    """Parcel lockers and shops only: a home address is nobody's business."""
    return text if re.search(r"automat|box|parcel|csomagpont|pont\b|shop", text, re.I) else ""


def _gls_sent(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first((r"(\d{8,14}) számú csomag", r"csomagszám\w* tudja nyomon követni:?\s*(\d{8,14})",
                         r"csomagszám:\s*(\d{8,14})"), text).lstrip("0")}
    if re.search(r"utánvét értesítő", subject, re.I):
        return out | {"allapot": ATVETTE}  # the money is transferred after the delivery
    if re.search(r"sikeres megrendelés", subject, re.I):
        return out | {"allapot": FELADANDO, "kod": _first(r"PIN-kód:\s*(\d{4,10})", text),
                      "hely": _place(_first(r"kézbesítési cím:\s*(.{3,80}?)\s*(?:címzett|díjak)", text))}
    out["hely"] = _place(_first(r"címzett neve és címe:\s*(.{3,120}?)[\s.]*(?:utánvét|a csomagot)", text))
    if re.search(r"futárunk felvette", text, re.I):
        return out | {"allapot": UTON}
    if re.search(r"behelyezte", text, re.I):
        return out | {"allapot": FELADVA}
    return None


def _foxpost_sent(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"(CLFOX\d{8,})", text, subject)}
    if "átvette" in subject:
        return out | {"allapot": ATVETTE, "cimzett": _first(r"feladott csomagodat (.{2,60}?) sikeresen átvette", text)}
    if "átadásra" in subject:
        return out | {"allapot": UTON}
    if "feladási kódja" in subject:
        return out | {"allapot": FELADANDO, "cimzett": _first(r"(.{2,60}?) részére küldendő", subject),
                      "kod": _first(r"csomagfeladási kódod a következő:\s*(\d{4,12})", text)}
    if re.search(r"csomagfeladás", subject, re.I):
        return out | {"allapot": FELADVA, "cimzett": _first(r"címzett neve:\s*(.{2,60}?)\s*címzett tel", text),
                      "hely": _first(r"célautomata:\s*(.{3,80}?)\s*feladás időpontja", text)}
    return None


def _vinted(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    """Sales only: about a purchase the courier writes too, and it would be listed twice."""
    if item := re.match(r"(.{1,120}?) szállítási kódja\b", subject):
        pid = _first(r"nyomkövetési kód:\s*([A-Z]{0,6} ?[\d ]{8,26}\d)", text).replace(" ", "")
        return {
            "id": pid, "targy": item[1], "allapot": FELADANDO,
            "futar_kod": "foxpost" if pid.startswith("CLFOX") else "packeta" if re.fullmatch(r"Z\d{10}", pid) else next(
                (k for k in ("gls", "foxpost", "packeta", "mpl", "dpd", "sameday")
                 if re.search(rf"legközelebbi {COURIERS[k]['name']}\b|itt adhatod le: {COURIERS[k]['name']}\b", text, re.I)),
                "vinted"),
            "hatarido": _deadline(text, "szállítási határidő"),
            "kod": _first(r"szállítási kód (\d{4,12})\b", text),
        }
    if not (item := re.match(r"Friss hírek a\(z\) (.{1,120}?) termékhez kapcsolódó", subject)):
        return None
    out = {"id": "", "targy": item[1]}
    if "úton van a vevőhöz" in text:
        return out | {"allapot": UTON, "varhato": _first(r"várható kiszállítása:\s*(.{5,40}?)\.?\s*\(", text)}
    if re.search(r"arra várunk, hogy \S+ átvegye", text, re.I):
        return out | {"allapot": VAR_RA}
    if re.search(r"megkapta a megrendelését", text, re.I):
        return out | {"allapot": ATVETTE}
    return None


_GENERIC_SENT: tuple[tuple[str, str], ...] = (
    (ATVETTE, r"\bátvette|átvették|kézbesítettük|kézbesítve|sikeres(?:en)? kézbes|utánvét értesítő"),
    (VAR_RA, r"átvételre vár|készen áll az? átvétel|\bátvehet"),
    (UTON, r"úton van|futárunk felvette|felvettük|átvettük|átadtuk|átadásra|elfogadt|elindult"),
    (FELADVA, r"feladtad|feladta\b|feladás|behelyez|leadt"),
    (FELADANDO, r"sikeres megrendelés|regisztrál|létrehoz"),
)


def _generic_sent(courier: str, subject: str, text: str) -> dict[str, Any] | None:
    """Keyword based, for the couriers whose mails to the sender are not known word for word."""
    number = re.search(r"\bZ ?(\d{3}) ?(\d{4}) ?(\d{3})\b", f"{subject} {text}") if courier == "packeta" else None
    pid = "Z" + "".join(number.groups()) if number else _first(
        (r"küldeményazonosító:?\s*(P(?=\w*\d{6})[A-Z0-9]{10,20})\b",
         r"(?:csomag\w*|küldemény\w*|azonosító\w*|nyomkövet\w+)\D{0,20}?\b([A-Z]{0,5}\d{8,26}[A-Z]{0,2})\b"), subject, text)
    if not pid:
        return None
    failed = False
    for part in (subject, text[:600]):
        failed = failed or bool(_FAILED.search(part))
        for status, pattern in _GENERIC_SENT:
            if failed and status == ATVETTE:
                continue
            if re.search(pattern, part, re.I):
                return {"id": pid, "allapot": status}
    return {"id": pid, "allapot": UTON} if failed else None  # the courier still has it


_GENERIC: tuple[tuple[str, str], ...] = (
    (KEZBESITVE, r"sikeresen (?:kézbes|átve)|kézbesítettük|kézbesítve|(?:has been|was|successfully) delivered"),
    (ATVEHETO, r"készen áll az? átvétel|\bátvehető|átveheted|átvételre vár|ready for (?:pick ?up|collection)"),
    (MA_ERKEZIK, r"\bma(?:i nap\w*)? (?:érkezik|kézbes|kiszáll|megkísérel)|mai kézbesítés|kézbesítőnél|futárnál van"
                 r"|kiszállítás alatt|out for delivery|delivery today"),
    (UTON, r"úton van|átvettük|feladt|elfogadt|raktár|en route|in transit|processed|shipped"),
)


def _generic(subject: str, text: str, when: datetime, known: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Keyword based fallback for couriers and mails without a rule of their own."""
    if re.search(r"kérdőív|hírlevél|verification|visszaigazol", subject, re.I):
        return None
    out = dict(known or {})
    out["id"] = out.get("id") or _first(
        (r"\b(1Z[0-9A-Z]{16})\b",
         r"(?:csomagszám|azonosító|nyomkövet\w+|tracking number|waybill)\D{0,20}?([A-Z]{0,4}\d{8,26}[A-Z]{0,2})\b"),
        text, subject,
    )
    failed = False
    for part in (subject, text[:600]):
        failed = failed or bool(_FAILED.search(part))
        for status, pattern in _GENERIC:
            if failed and status in (KEZBESITVE, MA_ERKEZIK):
                continue
            if re.search(pattern, part, re.I):
                return out | {"allapot": status}
    return out | {"allapot": UTON} if failed else None  # the courier still has it


_RULES = {
    "gls": _gls, "expressone": _expressone, "foxpost": _foxpost, "mpl": _mpl, "dpd": _dpd,
    "packeta": _packeta, "alza": _alza, "gw": _gw, "ups": _ups, "temu": _temu, "eurodis": _eurodis, "kifli": _kifli,
    "allegro": _allegro, "bhs": _bhs, "cssprint": _cssprint, "hdt": _hdt, "kumi": _kumi,
}


def parse_mail(
    sender: str, subject: str, text: str, when: datetime, forwarders: Collection[str] = ()
) -> dict[str, Any] | None:
    """Update for one parcel, or None if the mail is not about one.

    A parcel that the user has sent has ``irany: feladott``, and states of its own.

    ``when`` is the local time of the mail.
    """
    if address_of(sender) in forwarders:  # whoever else forwards a mail could have made it up
        sender, subject, text = unwrap(sender, subject, text)
    courier = courier_of(sender)
    if not courier:
        return None
    # the only useful part of some mails is in a link, which clean_text drops
    links = " ".join(_LINK_DATA.findall(text or ""))
    subject, text = clean_text(subject), clean_text(f"{text} {links}")
    if _IGNORE.search(subject) or _IGNORE.search(text[:200]):
        return None
    if courier == "allegro":
        name, _, domain = address_of(sender).partition("@")
        if name != "ertesitesek":
            return None  # news, and the letters of the sellers
        if domain == "allegromail.com" and not (courier := _passed_on(text)):
            return None
    if courier == "vinted" or _SENT.search(subject) or _SENT.search(text[:300]):
        rule = {"gls": _gls_sent, "foxpost": _foxpost_sent, "vinted": _vinted}.get(courier)
        update = rule(subject, text, when) if rule else _generic_sent(courier, subject, text)
        if not update or not (update["id"] or update.get("targy")):
            return None
        update["irany"] = SENT
    else:
        update = _RULES.get(courier, _generic)(subject, text, when)
        if not update:
            return None
    if update["allapot"] == MA_ERKEZIK:
        update["nap"] = when.date().isoformat()
        if not update.get("kesik") and (window := _WINDOW.search(text)):
            update["tol"], update["ig"] = window[1].zfill(5), window[2].zfill(5)
    if cod := (None if courier == "vinted" else _COD.search(text)):
        if amount := int(re.sub(r"\D", "", cod[1])):
            update["utanvet"] = amount
    update.setdefault("futar_kod", courier)
    return {k: v for k, v in update.items() if v not in ("", None) or k == "id"}


# Viber (and SMS): short messages with the name of the courier instead of an address
_MESSAGE_FROM = (
    ("gls", r"\bGLS\b"), ("foxpost", r"\bfox ?post\b"), ("expressone", r"\bexpress ?one\b|\beone\.hu\b"), ("dpd", r"\bDPD\b"),
    ("packeta", r"\bpacketa\b"), ("mpl", r"\bMPL\b|magyar posta"),
    ("sameday", r"\bsameday\b|\bs-day\.hu\b"),
)
_MESSAGE_ID = {
    "gls": r"csomagszám:?\s*(\d{8,14})\b|\b(\d{8,14}) számú csomag", "foxpost": r"\b(CLFOX\d{8,})\b",
    "expressone": r"(?<!\d)(\d{20,26})(?!\d)", "dpd": r"(?<!\d)(\d{14})(?!\d)",
    "packeta": r"\b(Z ?\d{3} ?\d{4} ?\d{3})\b", "mpl": r"\b(P[A-Z0-9]{2}[A-Z0-9]\d{8,9})\b",
    "sameday": r"\brendel[eé]sed (\d[A-Z]{2,4}\d{8,12})\b",
}
_UNTIL = re.compile(r"(\d{4})[:.\-](\d{1,2})[:.\-](\d{1,2})\.?(?:\s+" + _TIME + r")?\s*-ig", re.I)


def message_courier(sender: str, text: str) -> str:
    """Courier key from the name of the sender; without that, from the signature."""
    for part in (sender or "", text or ""):
        found = [(match.start(), key) for key, pattern in _MESSAGE_FROM if (match := re.search(pattern, part, re.I))]
        if found:
            return min(found)[1]
        if part is sender and part.strip():
            return ""  # somebody else, who may write about a courier
    return ""


def parse_message(sender: str, text: str, when: datetime) -> dict[str, Any] | None:
    """Update from a Viber message, or None. Many of them have no parcel number, see ParcelBook.apply_message."""
    courier = message_courier(sender, text)
    text = clean_text(text)
    if not courier or _SENT.search(text[:300]):
        return None
    number = re.search(_MESSAGE_ID[courier], text)
    pid = next(g for g in number.groups() if g).replace(" ", "") if number else ""
    out: dict[str, Any] = {"id": pid, "futar_kod": courier}
    code = _first(r"nyitókód:?\s*(\d{4,12})\b", text)
    until = _UNTIL.search(text)
    today = re.search(r"\bma (?:(.{2,40}?) csomag érkezik:?|csomagot|k[eé]zbes[ií]tj[uü]k|érkezik:?)?\s*" + _TIME + r"\s*[-–]\s*" + _TIME, text, re.I)
    if code and until:
        out |= {
            "allapot": ATVEHETO, "kod": code,
            "hatarido": f"{until[1]}-{until[2].zfill(2)}-{until[3].zfill(2)}T{(until[4] or '23:59').zfill(5)}",
            "hely": _first((r"megérkezett a kiválasztott (.{3,80}?): ", r"csomagod érkezett (.{3,80}?) automatába"), text),
            "cim": _first(r"megérkezett a kiválasztott .{3,80}?: (.{5,80}?), ahol", text),
            "felado": _first(r"(?:^|, )([^,]{2,60}?) csomagod megérkezett", text),
        }
    elif today:
        out |= {"allapot": MA_ERKEZIK, "nap": when.date().isoformat(), "tol": today[2].zfill(5), "ig": today[3].zfill(5), "felado": today[1] or "",
                "kod": _first(r"[aá]tv[eé]teli k[oó]d:?\s*(\d{4,12})\b", text)}
    elif pid and "nemzetközi csomagot kézbesítjük" in text:
        out["allapot"] = BEJELENTVE
    elif not pid or not (update := _generic("", text, when, out)):
        return None
    else:
        out = update
        if out["allapot"] == MA_ERKEZIK:
            out["nap"] = when.date().isoformat()
    if (cod := _COD.search(text)) and (amount := int(re.sub(r"\D", "", cod[1]))):
        out["utanvet"] = amount
    return {k: v for k, v in out.items() if v not in ("", None) or k == "id"}
