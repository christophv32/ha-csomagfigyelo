"""Recognise courier mails (no Home Assistant imports, so it is easy to test).

``parse_mail`` turns one mail into an update: which parcel, whose, and what happened to it.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import html
import re
from typing import Any

BEJELENTVE = "bejelentve"
UTON = "uton"
MA_ERKEZIK = "ma_erkezik"
ATVEHETO = "atveheto"
KEZBESITVE = "kezbesitve"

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
}

_TIME = r"(\d{1,2}:\d{2})(?::\d{2})?"
_WINDOW = re.compile(
    r"(?:tervezett kézbesítés|várható érkezés|várhatóan|előreláthatóan|\bETA)[^0-9]{0,40}"
    + _TIME + r"\s*(?:-|–|—|és)\s*" + _TIME,
    re.I,
)
_DATE = r"(\d{4})[.\-/]\s?(\d{1,2})[.\-/]\s?(\d{1,2})"
_COD = re.compile(r"utánvét(?:\s+összege?)?\s*:\s*(\d[\d ]*)", re.I)
# Mails about parcels the user has sent, plus invoices and newsletters
_IGNORE = re.compile(
    r"kedves feladó|parcellocker dropoff|utánvét értesítő|sikeres megrendelés|igazolás foxpost"
    r"|a címzett átvette|előkészítettük átadásra|számla érkezett|dinamikus csomagkövetés",
    re.I,
)


def courier_of(sender: str) -> str | None:
    """Courier key from the sender's address."""
    domain = (sender or "").rsplit("@", 1)[-1].strip(" >").lower()
    for key, courier in COURIERS.items():
        if any(domain == d or domain.endswith("." + d) for d in courier["domains"]):
            return key
    return None


def clean_text(text: str) -> str:
    """Plain text on one line, from plain text, HTML or Markdown-like mail bodies."""
    text = re.sub(r"(?is)<(style|script|head)\b.*?</\1>", " ", text or "")
    text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", text))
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
        return out | {"allapot": BEJELENTVE, "nap": _day(text, "tervezett kézbesítés")}
    return None


def _expressone(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    pid = _first(r"(?<!\d)(\d{20,26})(?!\d)", text)
    out = {"id": pid, "felado": _first((r"a\(z\) (.{2,40}?) partnerünk", r"\d\), (.{2,40}?) partnerünk",
                                        r"!\s*(.{2,40}?) által \d{15}"), text)}
    if "Késik" in subject:
        update = out | {"allapot": MA_ERKEZIK, "kesik": True}
        late = re.search(
            r"kézbesítési időpont:\s*(\d{1,3}) perc múlva.{0,40}?" + _TIME + " időpont", text, re.I
        )
        if late:
            hour, minute = (int(x) for x in late[2].split(":"))
            eta = when.replace(hour=hour, minute=minute) + timedelta(minutes=int(late[1]))
            update["ig"] = eta.strftime("%H:%M")
        return update
    if "kézbesítés ma" in subject:
        return out | {"allapot": MA_ERKEZIK}
    if "kézbesítve" in subject:
        return out | {"allapot": KEZBESITVE}
    if "feldolgozása megkezdődött" in subject:
        return out | {"allapot": UTON, "nap": _day(text, "várhatóan")}
    return None


def _foxpost(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"(CLFOX\d{8,})", text),
           "felado": _first((r"értesítünk, hogy (.{2,60}?) által feladott", r"amelyet (.{2,60}?) adott fel"), text)}
    if "megérkezett" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": _first(r"megnevezése:\s*(.{3,80}?)\s*csomagautomata pontos címe", text),
            "cim": _first(r"pontos címe:\s*(.{3,80}?)\s*megközelítés", text),
            "kod": _first(r"nyitókód:\s*(\d{4,12})", text),
            "hatarido": _deadline(text, "átvétel határideje"),
        }
    if "raktárunkban van" in subject:
        return out | {"allapot": UTON,
                      "hely": _first(r"kiszállításra kerül ide:\s*(.{3,80}?)\s*amint átvehető", text)}
    if "Előértesítés" in subject:
        return out | {"allapot": BEJELENTVE}
    if "csomagküldés teljesült" in subject:
        return out | {"allapot": KEZBESITVE}  # without a number, see ParcelBook
    return None


def _mpl(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"(?:csomag|küldemény)azonosító:?\s*([A-Z]{2}[A-Z0-9]{8,28})", text),
           "felado": _first(r"feladó:\s*(.{2,60}?)\s*(?:csomag|küldemény)azonosító", text)}
    if "kézbesítőnél van" in subject:
        return out | {"allapot": MA_ERKEZIK}
    if "adtak fel" in subject:
        return out | {"allapot": BEJELENTVE}
    return _generic(subject, text, when, out)


def _dpd(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    out = {"id": _first(r"(?<!\d)(\d{14})(?!\d)", subject, text),
           "felado": _first(r"\d{14} (.{2,40}?) küldemény", subject)}
    if "sikeres kézbesítés" in subject:
        return out | {"allapot": KEZBESITVE}
    if "mai kézbesítés" in subject:
        return out | {"allapot": MA_ERKEZIK}
    if "feladás" in subject:
        return out | {"allapot": BEJELENTVE}
    return _generic(subject, text, when, out)


def _packeta(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    number = re.search(r"\bZ ?(\d{3}) ?(\d{4}) ?(\d{3})\b", text)
    out = {"id": "Z" + "".join(number.groups()) if number else "",
           "felado": _first(r"\bAz? (.{2,40}?) feladó", text, flags=0)}
    if "készen áll" in subject:
        return out | {
            "allapot": ATVEHETO,
            "hely": _first(r"kézbesítik:\s*(.{3,80}?)\s*mutasd", text),
            "kod": _first(r"rekesz kinyitásához\s*((?:\d ?){4,8})", text).replace(" ", ""),
            "hatarido": _deadline(text, "átvehető legkésőbb"),
        }
    if "elfogadták a szállításra" in subject:
        return out | {"allapot": UTON}
    return _generic(subject, text, when, out) if out["id"] else None


def _alza(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    """AlzaBox only: home deliveries are announced by the courier itself."""
    out = {"id": _first(r"(?<!\d)(\d{9,11})(?!\d)", subject), "felado": "Alza.hu"}
    if subject.startswith("Vedd át") and "AlzaBox" in text:
        update = out | {
            "allapot": ATVEHETO,
            "hely": "AlzaBox " + _first(r"megérkezett a\(z\)\s*(.{3,80}?)\s*AlzaBoxba", text),
            "cim": _first(r"melynek címe:\s*(.{3,80}?)\s*\.?\s*(?:\(|térkép)", text),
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
    if re.search(r"rendelésed kézbesítés[eé]?ről", subject, re.I) or "kézbesítették" in text[:300]:
        return out | {"allapot": KEZBESITVE}
    if re.search(r"kézbesítés alatt|kézbesítésre", subject, re.I):
        return out | {"allapot": UTON}
    return None


def _eurodis(subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    # The Hungarian partner delivers it under the same number
    return {"id": _first(r"(?<!\d)(\d{20,26})(?!\d)", text), "allapot": UTON,
            "felado": _first(r"melyet a (.{2,40}?) nev", text)}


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
    for part in (subject, text[:600]):
        for status, pattern in _GENERIC:
            if re.search(pattern, part, re.I):
                return out | {"allapot": status}
    return None


_RULES = {
    "gls": _gls, "expressone": _expressone, "foxpost": _foxpost, "mpl": _mpl, "dpd": _dpd,
    "packeta": _packeta, "alza": _alza, "gw": _gw, "ups": _ups, "temu": _temu, "eurodis": _eurodis,
}


def parse_mail(sender: str, subject: str, text: str, when: datetime) -> dict[str, Any] | None:
    """Update for one parcel, or None if the mail is not about an incoming parcel.

    ``when`` is the local time of the mail.
    """
    courier = courier_of(sender)
    if not courier:
        return None
    # the only useful part of some mails is in a link, which clean_text drops
    links = " ".join(re.findall(r"parcel_id=\d+|shippingRole=\w+", text or ""))
    subject, text = clean_text(subject), clean_text(f"{text} {links}")
    if _IGNORE.search(subject) or _IGNORE.search(text[:200]):
        return None
    update = _RULES.get(courier, _generic)(subject, text, when)
    if not update:
        return None
    if update["allapot"] == MA_ERKEZIK:
        update["nap"] = when.date().isoformat()
        if not update.get("kesik") and (window := _WINDOW.search(text)):
            update["tol"], update["ig"] = window[1].zfill(5), window[2].zfill(5)
    if cod := _COD.search(text):
        if amount := int(cod[1].replace(" ", "") or 0):
            update["utanvet"] = amount
    update["futar_kod"] = courier
    return {k: v for k, v in update.items() if v not in ("", None) or k == "id"}
