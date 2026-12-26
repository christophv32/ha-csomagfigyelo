"""The list of known parcels: merges the updates and forgets the finished ones."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .parser import ATVEHETO, ATVETTE, BEJELENTVE, COURIERS, FELADANDO, FELADVA, KEZBESITVE, MA_ERKEZIK, SENT, UTON, VAR_RA

RANK = {BEJELENTVE: 0, UTON: 1, MA_ERKEZIK: 2, ATVEHETO: 3, KEZBESITVE: 4}
RANK_SENT = {FELADANDO: 0, FELADVA: 1, UTON: 2, VAR_RA: 3, ATVETTE: 4}
DONE = (KEZBESITVE, ATVETTE)
STATUS_TEXT = {
    BEJELENTVE: "Bejelentve",
    UTON: "Úton",
    MA_ERKEZIK: "Ma érkezik",
    ATVEHETO: "Átvehető",
    KEZBESITVE: "Kézbesítve",
    FELADANDO: "Feladásra vár",
    FELADVA: "Feladva",
    VAR_RA: "Átvételre vár",
    ATVETTE: "Átvették",
}
FORGET_AFTER = timedelta(days=21)  # announced or on the way, but nothing happened since


class ParcelBook:
    """Parcels by number. ``parcels`` is plain JSON data, ready to be stored.

    The sent ones have a ``feladott-`` prefix in their key: with shared mailboxes the same
    parcel can be somebody's outgoing and somebody else's incoming one.
    """

    def __init__(self, parcels: dict[str, dict[str, Any]] | None = None) -> None:
        self.parcels = parcels or {}
        for key, parcel in self.parcels.items():
            if parcel.get("rejtve"):  # 0.2.0 kept every detail of these
                self.parcels[key] = _taken_off(parcel, parcel["frissitve"], parcel.get("levetelkor", ""))

    def apply(self, update: dict[str, Any], when: datetime) -> dict[str, Any] | None:
        """Merge an update. Returns the parcel if its state or time changed."""
        update = dict(update)
        pid = update.pop("id", "")
        shop = update.pop("bolt", False)
        other = update.pop("masik_id", "")
        mailbox = update.pop("postafiok", "")
        courier = update["futar_kod"]
        sent = update.get("irany") == SENT
        if pid and not sent:
            self._name_message_parcel(pid, update)
        rank = RANK_SENT if sent else RANK
        guessed = not pid
        if guessed and not (pid := self._guess_sent(update, mailbox) if sent else self._guess(update, mailbox)):
            return None
        key = f"{SENT}-{pid}" if sent else pid
        stamp = when.isoformat()
        if other:  # the same parcel under the number of the courier that has handed it over
            known = self.parcels.get(other) or {"id": other, "futar_kod": "packeta"}
            self.parcels[other] = _taken_off(known, max(stamp, known.get("frissitve", "")))
        parcel = self.parcels.get(key)
        if parcel and parcel.get("rejtve"):
            # taken off before it arrived: more important news bring it back
            early = parcel.get("levetelkor")
            back = early and update["allapot"] not in DONE and rank[update["allapot"]] > rank[early]
            if stamp <= parcel["frissitve"] or not (guessed or back):
                return None  # the user has taken it off the list
            parcel = None  # a made-up id can come up again: this is the next parcel
        known_before = parcel is not None
        if parcel is None:
            if update["allapot"] in DONE:
                # Never seen on its way, nothing to tell. But its earlier mails may still come, if these were
                # missed, and they must not put it on the list.
                if not guessed and key not in self.parcels:
                    self.parcels[key] = _taken_off({"id": pid, "futar_kod": courier} | ({"irany": SENT} if sent else {}), stamp)
                return None
            parcel = self.parcels[key] = {"id": pid, "allapot": "", "elso": stamp}
        if mailbox and mailbox not in (mailboxes := parcel.setdefault("postafiokok", [])):
            mailboxes.append(mailbox)  # whose parcel it is; also learned from a mail that has no news
        # a failed delivery: the courier tries again on a later day
        postponed = (
            not sent and not shop and parcel["allapot"] == MA_ERKEZIK and update["allapot"] == UTON
            and update.get("nap", "") > parcel.get("nap", "")
        )
        if known_before and (
            stamp < parcel["frissitve"] or (rank[update["allapot"]] < rank[parcel["allapot"]] and not postponed)
        ):
            # an older mail arrived late: it can only fill in what is missing
            missed = update["allapot"] == MA_ERKEZIK and update.get("nap", "") < parcel.get("nap", "")
            if rank[update["allapot"]] > rank[parcel["allapot"]] and not missed:
                parcel["allapot"] = update["allapot"]
            other_day = parcel.get("nap") != update.get("nap")
            for key, value in update.items():
                # being late is news, not a detail; and a time window belongs to its own day
                if key != "kesik" and not (other_day and key in ("tol", "ig")):
                    parcel.setdefault(key, value)
            return None
        before = {k: parcel.get(k) for k in ("allapot", "nap", "tol", "ig", "kesik")}
        if postponed or (update["allapot"] == MA_ERKEZIK and parcel.get("nap") != update.get("nap")):
            for key in ("tol", "ig", "kesik"):  # the time window of an earlier attempt
                parcel.pop(key, None)
        if update["allapot"] == MA_ERKEZIK and "kesik" not in update and not shop:
            parcel.pop("kesik", None)  # a new delivery day, or a new time window
        if courier in ("eurodis", "vinted") and "futar_kod" in parcel:
            update.pop("futar_kod")
        if shop:  # the courier knows better who sends it and who brings it
            update = {k: v for k, v in update.items() if k not in ("futar_kod", "felado") or not parcel.get(k)}
        parcel.update(update)
        parcel["frissitve"] = stamp
        changed = {k: parcel.get(k) for k in before} != before
        return parcel if changed else None

    def apply_message(self, update: dict[str, Any], when: datetime) -> dict[str, Any] | None:
        """Merge the update of a Viber message. Without a number it belongs to the parcel that it fits."""
        if update["id"] or update["allapot"] not in (ATVEHETO, MA_ERKEZIK):
            return self.apply(update, when)
        if pid := self._parcel_of_message(update):
            known = self.parcels[pid]
            before = None if _same_news(known, update) else {k: known[k] for k in _GUESSED if k in known}
            parcel = self.apply(update | {"id": pid, "futar_kod": known["futar_kod"]}, when)
            if before and known["allapot"] == ATVEHETO:
                known["tipp_elott"] = before  # only likely: a mail may tell that it was about another parcel
            return parcel
        pid = f"{update['futar_kod']}-uzenet-{when:%Y%m%d%H%M%S%f}"
        parcel = self.apply(update | {"id": pid}, when)
        self.parcels[pid]["uzenetbol"] = True  # until a mail tells its number
        return parcel

    def _parcel_of_message(self, update: dict[str, Any]) -> str:
        """The parcel with the same code or time window, or else the only one that it can be about."""
        possible = [
            p for p in self.parcels.values()
            if p.get("irany") != SENT and not p.get("rejtve") and p["allapot"] not in DONE
            and p.get("futar_kod") in _same_network(update["futar_kod"]) and _may_be_of(p, update.get("postafiok", ""))
        ]
        if same := [p for p in possible if _same_news(p, update)]:
            return same[0]["id"]
        possible = [
            p for p in possible
            if RANK[p["allapot"]] < RANK[update["allapot"]] and _alike(p, update, "hely") and _alike(p, update, "felado")
            and not (update.get("nap") and p.get("nap", "") > update["nap"])
        ]
        # a parcel already known to go to this very locker comes before those with an unknown one
        if len(exact := [p for p in possible if update.get("hely") and _plain(p, "hely") == _plain(update, "hely")]) == 1:
            return exact[0]["id"]
        return possible[0]["id"] if len(possible) == 1 else ""

    def _name_message_parcel(self, pid: str, update: dict[str, Any]) -> None:
        """A mail came about a parcel that was known only from a message: now it has a number."""
        if update["allapot"] in (ATVEHETO, *DONE) and pid in self.parcels:
            self.parcels[pid].pop("tipp_elott", None)  # its own mail
        for key, p in list(self.parcels.items()):
            if key != pid and "tipp_elott" in p and _same_news(p, update):
                before = p.pop("tipp_elott")
                for field in _GUESSED:
                    p.pop(field, None)
                p.update(before)
                continue
            if p.get("uzenetbol") and key != pid and p["futar_kod"] in _same_network(update["futar_kod"]) and _same_news(p, update):
                del self.parcels[key]
                if pid not in self.parcels:
                    p.pop("uzenetbol")
                    self.parcels[pid] = p | {"id": pid, "futar_kod": update["futar_kod"]}

    def can_place(self, update: dict[str, Any], mailbox: str = "") -> bool:
        """Whether it is known which parcel the mail is about."""
        if update.get("id"):
            return True
        return bool(self._guess_sent(update, mailbox) if update.get("irany") == SENT else self._guess(update, mailbox))

    def _guess(self, update: dict[str, Any], mailbox: str = "") -> str:
        """Some mails have no number: use the only waiting parcel of the courier."""
        courier, status = update["futar_kod"], update["allapot"]
        waiting = [
            p["id"] for p in self.parcels.values()
            if p.get("futar_kod") == courier and p.get("irany") != SENT and p["allapot"] in (ATVEHETO, MA_ERKEZIK)
            and _may_be_of(p, mailbox)
        ]
        if status == KEZBESITVE:
            return waiting[0] if len(waiting) == 1 else ""
        if status not in (ATVEHETO, MA_ERKEZIK):
            return ""
        return f"{courier}-{update.get('nap') or status}"

    def _guess_sent(self, update: dict[str, Any], mailbox: str = "") -> str:
        """Vinted names only the item after the first mail: use the latest open parcel with it."""
        same = [p for p in self.parcels.values()
                if p.get("irany") == SENT and p.get("targy") == update["targy"] and p["allapot"] != ATVETTE
                and _may_be_of(p, mailbox)]
        return max(same, key=lambda p: p["elso"])["id"] if same else ""

    def received(self, pid: str, now: datetime) -> bool:
        """Off the list. The number is kept for a while, so that a mail read again does not bring it back."""
        # A bare number is the incoming one as long as that is known, also when it is already off the
        # list: a second click must not take off the user's own parcel with the same number.
        key = pid if pid in self.parcels else f"{SENT}-{pid}"
        if key not in self.parcels:
            return False
        parcel = self.parcels[key]
        early = parcel["allapot"] if parcel["allapot"] in (BEJELENTVE, UTON) and parcel.get("irany") != SENT else ""
        self.parcels[key] = _taken_off(parcel, now.isoformat(), early or parcel.get("levetelkor", ""))
        return True

    def advance(self, now: datetime) -> None:
        """An order for a given day arrives on that day, without another mail."""
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        for p in self.parcels.values():
            if p.get("idopontra") and p["allapot"] == BEJELENTVE and p["nap"] == now.date().isoformat():
                p["allapot"] = MA_ERKEZIK
                p["frissitve"] = max(p["frissitve"], midnight)

    def prune(self, now: datetime) -> None:
        """Drop the finished and forgotten parcels."""
        for pid, p in list(self.parcels.items()):
            age = now - datetime.fromisoformat(p["frissitve"])
            if (
                age > FORGET_AFTER
                or (p.get("idopontra") and p["allapot"] == BEJELENTVE and p["nap"] < now.date().isoformat())
                or (p["allapot"] == FELADANDO and p.get("hatarido") and p["hatarido"] < (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
                or (p["allapot"] == ATVEHETO and not p.get("hatarido") and age > timedelta(days=7))
                or (p["allapot"] in DONE and not p.get("rejtve") and age > timedelta(days=3))
                or (p["allapot"] == MA_ERKEZIK and age > timedelta(days=3))
                or (p["allapot"] == ATVEHETO and p.get("hatarido") and p["hatarido"] < now.strftime("%Y-%m-%dT%H:%M"))
            ):
                del self.parcels[pid]

    def items(self, now: datetime, codes: bool = False) -> list[dict[str, Any]]:
        """The incoming parcels to show now, the most urgent first."""
        today = now.date().isoformat()
        out = []
        for p in self.parcels.values():
            updated = datetime.fromisoformat(p["frissitve"]).astimezone(now.tzinfo).date().isoformat()
            status = p["allapot"]
            if p.get("irany") == SENT or p.get("rejtve") or (status == KEZBESITVE and updated != today):
                continue
            if status == MA_ERKEZIK and p.get("nap", today) < today:
                continue  # not every courier writes after the delivery
            courier = COURIERS.get(p.get("futar_kod", ""), {})
            item = {
                "id": p["id"],
                "futar": courier.get("name", ""),
                "futar_kod": p.get("futar_kod", ""),
                "felado": p.get("felado", ""),
                "allapot": status,
                "allapot_szoveg": STATUS_TEXT[status],
                "nap": p.get("nap", ""),
                "tol": p.get("tol", ""),
                "ig": p.get("ig", ""),
                "idoablak": window_text(p),
                "kesik": bool(p.get("kesik")) and status == MA_ERKEZIK,
                "hely": p.get("hely", ""),
                "cim": p.get("cim", ""),
                "hatarido": p.get("hatarido", ""),
                "utanvet": p.get("utanvet", 0),
                "kovetes": _track(p),
                "frissitve": p["frissitve"],
                "postafiokok": list(p.get("postafiokok", [])),
            }
            if codes and status in (ATVEHETO, MA_ERKEZIK):  # some couriers ask for one at the door
                item["kod"] = p.get("kod", "")
            out.append(item)
        order = {MA_ERKEZIK: 0, ATVEHETO: 1, UTON: 2, BEJELENTVE: 3, KEZBESITVE: 4}
        out.sort(key=lambda i: (order[i["allapot"]], i["nap"] or "9", i["tol"] or i["ig"] or "99", i["hatarido"] or "9"))
        return out

    def sent(self, now: datetime, codes: bool = False) -> list[dict[str, Any]]:
        """The parcels the user has sent: first what still has to be posted, then the latest news."""
        out = []
        for p in self.parcels.values():
            updated = datetime.fromisoformat(p["frissitve"]).astimezone(now.tzinfo)
            status = p["allapot"]
            if p.get("irany") != SENT or p.get("rejtve") or (status == ATVETTE and updated.date() != now.date()):
                continue
            to_post = status == FELADANDO
            item = {
                "id": p["id"],
                "futar": COURIERS.get(p.get("futar_kod", ""), {}).get("name", ""),
                "futar_kod": p.get("futar_kod", ""),
                "targy": p.get("targy", ""),
                "cimzett": p.get("cimzett", ""),
                "allapot": status,
                "allapot_szoveg": STATUS_TEXT[status],
                "hely": p.get("hely", ""),
                "varhato": p.get("varhato", "") if status in (FELADVA, UTON) else "",
                "hatarido": p.get("hatarido", "") if to_post else "",
                "utanvet": p.get("utanvet", 0),
                "kovetes": _track(p),
                "frissitve": p["frissitve"],
                "postafiokok": list(p.get("postafiokok", [])),
            }
            if codes and to_post:
                item["kod"] = p.get("kod", "")
            out.append(item)
        out.sort(key=lambda i: i["frissitve"], reverse=True)
        out.sort(key=lambda i: (i["allapot"] != FELADANDO, i["allapot"] == ATVETTE))
        return out


def _may_be_of(parcel: dict[str, Any], mailbox: str) -> bool:
    known = parcel.get("postafiokok")
    return not known or not mailbox or mailbox in known


_GUESSED = ("allapot", "kod", "hatarido", "hely", "cim", "felado")  # what a message tells about a parcel in a locker


def _same_network(courier: str) -> tuple[str, ...]:
    """Foxpost writes about the parcels of Packeta, too."""
    return ("foxpost", "packeta") if courier in ("foxpost", "packeta") else (courier,)


def _same_news(parcel: dict[str, Any], update: dict[str, Any]) -> bool:
    if parcel["allapot"] != update["allapot"]:
        return False
    if update["allapot"] == ATVEHETO:
        return bool(update.get("kod")) and parcel.get("kod") == update["kod"]
    return (update["allapot"] == MA_ERKEZIK and bool(update.get("tol")) and _alike(parcel, update, "felado")
            and all(parcel.get(k) == update.get(k) for k in ("nap", "tol", "ig")))


def _alike(parcel: dict[str, Any], update: dict[str, Any], field: str) -> bool:
    """The same, or not known. The messages often have a shorter name."""
    a, b = _plain(parcel, field), _plain(update, field)
    return a in b or b in a


def _plain(parcel: dict[str, Any], field: str) -> str:
    return "".join(c for c in parcel.get(field, "").lower() if c.isalnum())


def _taken_off(parcel: dict[str, Any], stamp: str, early: str = "") -> dict[str, Any]:
    """Only what is needed to recognise its mails. ``early``: its state, if it had not arrived yet."""
    sent = parcel.get("irany") == SENT
    return {
        "id": parcel["id"],
        "futar_kod": parcel.get("futar_kod", ""),
        "allapot": ATVETTE if sent else KEZBESITVE,
        "rejtve": True,
        "frissitve": stamp,
    } | ({"irany": SENT} if sent else {}) | ({"levetelkor": early} if early else {})


def _track(parcel: dict[str, Any]) -> str:
    courier = parcel.get("futar_kod", "")
    if parcel["id"].startswith(f"{courier}-"):
        return ""  # made up, see the guesses
    return COURIERS.get(courier, {}).get("track", "").format(id=parcel["id"])


def window_text(parcel: dict[str, Any]) -> str:
    """``13:22–15:22``, or ``kb. 16:56`` for a late parcel."""
    if parcel.get("kesik"):
        return f"kb. {parcel['ig']}" if parcel.get("ig") else ""
    if parcel.get("tol") and parcel.get("ig"):
        return f"{parcel['tol']}–{parcel['ig']}"
    return ""


def summary_sent(items: list[dict[str, Any]]) -> str:
    """``Kesztyű: Úton · Minta Mária: Átvették``."""
    return " · ".join(f"{i['targy'] or i['cimzett'] or i['futar']}: {i['allapot_szoveg']}" for i in items)


def summary(items: list[dict[str, Any]]) -> str:
    """``GLS (11:00–14:00) · DPD``, ready to be read out or sent."""
    return " · ".join(i["futar"] + (f" ({i['idoablak']})" if i["idoablak"] else "") for i in items)
