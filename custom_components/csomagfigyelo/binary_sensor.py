"""On while a courier is expected today."""
from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .book import summary
from .entity import ParcelEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([ArrivesToday(entry.runtime_data, entry, "arrives_today", "mdi:truck-delivery-outline")])


class ArrivesToday(ParcelEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool:
        return bool(self.manager.today)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"osszefoglalo": summary(self.manager.today)}
