"""Time of day for the automatic nozzle check."""
from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import EpsonConfigEntry
from .entity import EpsonEntity


async def async_setup_entry(hass: HomeAssistant, entry: EpsonConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([EpsonScheduleTime(entry.runtime_data, "schedule_time")])


class EpsonScheduleTime(EpsonEntity, TimeEntity, RestoreEntity):
    """Local time the scheduled nozzle check runs."""

    _attr_icon = "mdi:clock-outline"
    _attr_entity_category = EntityCategory.CONFIG

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.state not in (None, "unknown", "unavailable"):
            try:
                self.manager.schedule_time = time.fromisoformat(last.state)
                self.manager.notify()
            except ValueError:
                pass

    @property
    def native_value(self) -> time:
        return self.manager.schedule_time

    async def async_set_value(self, value: time) -> None:
        self.manager.schedule_time = value.replace(second=0, microsecond=0)
        self.manager.notify()
