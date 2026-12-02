"""Timestamps: last nozzle check, last head cleaning, next scheduled check."""
from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import RestoreSensor, SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import EpsonConfigEntry
from .const import ACTION_HEAD_CLEANING, ACTION_NOZZLE_CHECK
from .entity import EpsonEntity


async def async_setup_entry(hass: HomeAssistant, entry: EpsonConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [
            EpsonLastRun(manager, ACTION_NOZZLE_CHECK, "last_nozzle_check", "mdi:printer-check"),
            EpsonLastRun(manager, ACTION_HEAD_CLEANING, "last_head_cleaning", "mdi:water-check"),
            EpsonNextCheck(manager, "next_nozzle_check"),
        ]
    )


class EpsonLastRun(EpsonEntity, RestoreSensor):
    """When a maintenance job was last sent successfully (survives restarts)."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, manager, action: str, key: str, icon: str) -> None:
        super().__init__(manager, key)
        self._action = action
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self.manager.last_run[self._action] is None and (last := await self.async_get_last_sensor_data()):
            value = last.native_value
            if isinstance(value, str):
                value = dt_util.parse_datetime(value)
            if isinstance(value, datetime):
                self.manager.last_run[self._action] = value

    @property
    def native_value(self) -> datetime | None:
        return self.manager.last_run[self._action]


class EpsonNextCheck(EpsonEntity, SensorEntity):
    """When the next scheduled nozzle check will run."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:calendar-clock"

    @property
    def native_value(self) -> datetime | None:
        return self.manager.next_scheduled()
