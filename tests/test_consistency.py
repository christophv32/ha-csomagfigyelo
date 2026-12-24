"""Things that are written down in more than one place have to be the same."""
import json
from pathlib import Path
import re

from custom_components.csomagfigyelo.const import VERSION
from custom_components.csomagfigyelo.parser import COURIERS, courier_of

ROOT = Path(__file__).parent.parent
COMPONENT = ROOT / "custom_components" / "csomagfigyelo"
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_version():
    """The browsers load the new card only if the version in const.py changes."""
    assert json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))["version"] == VERSION


def test_gmail_filter_has_every_courier():
    (line,) = [line.strip() for line in README.splitlines() if line.strip().startswith("gls-hungary.com OR ")]
    listed = line.split(" OR ")
    assert len(listed) == len(set(listed))
    assert [address for address in listed if not courier_of(f"x@{address.rpartition('@')[2]}")] == []
    wanted = {address for courier in COURIERS.values() for address in courier.get("from", courier["domains"])}
    assert [w for w in sorted(wanted) if not any(have == w or have.endswith(f".{w}") for have in listed)] == []


def _keys(data, path=""):
    for key, value in data.items():
        yield from _keys(value, f"{path}{key}.") if isinstance(value, dict) else [f"{path}{key}"]


def _texts(language):
    return json.loads((COMPONENT / "translations" / f"{language}.json").read_text(encoding="utf-8"))


def test_both_translations_are_complete():
    assert sorted(_keys(_texts("hu"))) == sorted(_keys(_texts("en")))


def test_translations_have_the_same_placeholders():
    for key, hungarian in _texts("hu")["issues"].items():
        english = _texts("en")["issues"][key]
        assert set(re.findall(r"{\w+}", hungarian["description"])) == set(re.findall(r"{\w+}", english["description"]))


def test_card_knows_every_courier():
    card = (COMPONENT / "frontend" / "csomagfigyelo-card.js").read_text(encoding="utf-8")
    table = card[card.index("const COURIER"):]
    table = table[:table.index("};")]
    assert [key for key in COURIERS if not re.search(rf"\b{key}\b", table)] == []
