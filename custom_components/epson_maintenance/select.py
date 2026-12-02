"""Schedule day for the automatic nozzle check."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import EpsonConfigEntry
from .const import SCHEDULE_OPTIONS
from .entity import EpsonEntity


async def async_setup_entry(hass: HomeAssistant, entry: EpsonConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([EpsonScheduleDay(entry.runtime_data, "schedule_day")])


class EpsonScheduleDay(EpsonEntity, SelectEntity, RestoreEntity):
    """Off, Daily, or a day of the week."""

    _attr_options = SCHEDULE_OPTIONS
    _attr_icon = "mdi:calendar-week"
    _attr_entity_category = EntityCategory.CONFIG

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.state in SCHEDULE_OPTIONS:
            self.manager.schedule_day = last.state
            self.manager.notify()

    @property
    def current_option(self) -> str:
        return self.manager.schedule_day

    async def async_select_option(self, option: str) -> None:
        self.manager.schedule_day = option
        self.manager.notify()
