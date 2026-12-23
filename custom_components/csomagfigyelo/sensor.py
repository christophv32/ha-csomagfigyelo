"""Parcel counts with the list in the attributes."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .book import summary, summary_sent
from .entity import ParcelEntity
from .manager import ParcelManager
from .parser import ATVEHETO, ATVETTE, KEZBESITVE


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager: ParcelManager = entry.runtime_data
    async_add_entities(
        [
            ParcelSensor(manager, entry, "parcels", "mdi:package-variant-closed", lambda: manager.items),
            ParcelSensor(manager, entry, "today", "mdi:truck-delivery", lambda: manager.today),
            ParcelSensor(manager, entry, "pickup", "mdi:locker", lambda: manager.by_status(ATVEHETO)),
            ParcelSensor(manager, entry, "sent", "mdi:package-up", lambda: manager.sent, summary_sent),
        ]
    )


class ParcelSensor(ParcelEntity, SensorEntity):
    """Number of parcels in one group."""

    _attr_native_unit_of_measurement = "db"

    def __init__(self, manager: ParcelManager, entry: ConfigEntry, key: str, icon: str, items: Callable[[], list],
                 describe: Callable[[list], str] = summary) -> None:
        super().__init__(manager, entry, key, icon)
        self._items = items
        self._describe = describe

    @property
    def native_value(self) -> int:
        return sum(1 for i in self._items() if i["allapot"] not in (KEZBESITVE, ATVETTE))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        items = self._items()
        return {"csomagok": items, "osszefoglalo": self._describe(items), "postafiokok": self.manager.mailboxes}
