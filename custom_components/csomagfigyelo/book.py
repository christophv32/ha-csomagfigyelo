"""The list of known parcels: merges the updates and forgets the finished ones."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .parser import ATVEHETO, BEJELENTVE, COURIERS, KEZBESITVE, MA_ERKEZIK, UTON

RANK = {BEJELENTVE: 0, UTON: 1, MA_ERKEZIK: 2, ATVEHETO: 3, KEZBESITVE: 4}
STATUS_TEXT = {
    BEJELENTVE: "Bejelentve",
    UTON: "Úton",
    MA_ERKEZIK: "Ma érkezik",
    ATVEHETO: "Átvehető",
    KEZBESITVE: "Kézbesítve",
}
FORGET_AFTER = timedelta(days=21)  # announced or on the way, but nothing happened since


class ParcelBook:
    """Parcels by number. ``parcels`` is plain JSON data, ready to be stored."""

    def __init__(self, parcels: dict[str, dict[str, Any]] | None = None) -> None:
        self.parcels = parcels or {}

    def apply(self, update: dict[str, Any], when: datetime) -> dict[str, Any] | None:
        """Merge an update. Returns the parcel if its state or time changed."""
        update = dict(update)
        pid = update.pop("id", "")
        courier = update["futar_kod"]
        if not pid:
            if not (pid := self._guess(update)):
                return None
        stamp = when.isoformat()
        parcel = self.parcels.get(pid)
        if parcel is None:
            if update["allapot"] == KEZBESITVE:
                return None  # never seen on its way, nothing to tell
            parcel = self.parcels[pid] = {"id": pid, "allapot": "", "elso": stamp}
        elif stamp < parcel["frissitve"] or RANK[update["allapot"]] < RANK[parcel["allapot"]]:
            # an older mail arrived late: it can only fill in what is missing
            if RANK[update["allapot"]] > RANK[parcel["allapot"]]:
                parcel["allapot"] = update["allapot"]
            for key, value in update.items():
                parcel.setdefault(key, value)
            return None
        before = {k: parcel.get(k) for k in ("allapot", "nap", "tol", "ig", "kesik")}
        if update["allapot"] == MA_ERKEZIK and "kesik" not in update:
            parcel.pop("kesik", None)  # a new delivery day, or a new time window
        if courier == "eurodis" and "futar_kod" in parcel:
            update.pop("futar_kod")
        parcel.update(update)
        parcel["frissitve"] = stamp
        changed = {k: parcel.get(k) for k in before} != before
        return parcel if changed else None

    def _guess(self, update: dict[str, Any]) -> str:
        """Some mails have no number: use the only waiting parcel of the courier."""
        courier, status = update["futar_kod"], update["allapot"]
        waiting = [
            p["id"] for p in self.parcels.values()
            if p.get("futar_kod") == courier and p["allapot"] in (ATVEHETO, MA_ERKEZIK)
        ]
        if status == KEZBESITVE:
            return waiting[0] if len(waiting) == 1 else ""
        if status not in (ATVEHETO, MA_ERKEZIK):
            return ""
        return f"{courier}-{update.get('nap') or status}"

    def received(self, pid: str) -> bool:
        """The user has it. Kept until the end of the day so that a late mail does not bring it back."""
        if pid not in self.parcels:
            return False
        self.parcels[pid]["allapot"] = KEZBESITVE
        self.parcels[pid]["rejtve"] = True
        return True

    def prune(self, now: datetime) -> None:
        """Drop the finished and forgotten parcels."""
        for pid, p in list(self.parcels.items()):
            age = now - datetime.fromisoformat(p["frissitve"])
            if (
                age > FORGET_AFTER
                or (p["allapot"] == ATVEHETO and not p.get("hatarido") and age > timedelta(days=7))
                or (p["allapot"] == KEZBESITVE and age > timedelta(days=3))
                or (p["allapot"] == MA_ERKEZIK and age > timedelta(days=3))
                or (p["allapot"] == ATVEHETO and p.get("hatarido") and p["hatarido"] < now.strftime("%Y-%m-%dT%H:%M"))
            ):
                del self.parcels[pid]

    def items(self, now: datetime, codes: bool = False) -> list[dict[str, Any]]:
        """What to show now, the most urgent first."""
        today = now.date().isoformat()
        out = []
        for p in self.parcels.values():
            updated = datetime.fromisoformat(p["frissitve"]).astimezone(now.tzinfo).date().isoformat()
            status = p["allapot"]
            if p.get("rejtve") or (status == KEZBESITVE and updated != today):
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
                "kovetes": "" if p["id"].startswith(f"{p.get('futar_kod')}-") else courier.get("track", "").format(id=p["id"]),
                "frissitve": p["frissitve"],
            }
            if codes and status == ATVEHETO:
                item["kod"] = p.get("kod", "")
            out.append(item)
        order = {MA_ERKEZIK: 0, ATVEHETO: 1, UTON: 2, BEJELENTVE: 3, KEZBESITVE: 4}
        out.sort(key=lambda i: (order[i["allapot"]], i["nap"] or "9", i["tol"] or i["ig"] or "99", i["hatarido"] or "9"))
        return out


def window_text(parcel: dict[str, Any]) -> str:
    """``13:22–15:22``, or ``kb. 16:56`` for a late parcel."""
    if parcel.get("kesik"):
        return f"kb. {parcel['ig']}" if parcel.get("ig") else ""
    if parcel.get("tol") and parcel.get("ig"):
        return f"{parcel['tol']}–{parcel['ig']}"
    return ""


def summary(items: list[dict[str, Any]]) -> str:
    """``GLS (11:00–14:00) · DPD``, ready to be read out or sent."""
    return " · ".join(i["futar"] + (f" ({i['idoablak']})" if i["idoablak"] else "") for i in items)
