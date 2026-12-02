"""Printer reachability."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import EpsonConfigEntry
from .entity import EpsonEntity


async def async_setup_entry(hass: HomeAssistant, entry: EpsonConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([EpsonOnline(entry.runtime_data, "online")])


class EpsonOnline(EpsonEntity, BinarySensorEntity):
    """On when the printer's raw print port answers."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool | None:
        return self.manager.online
