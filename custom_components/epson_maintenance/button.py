"""Maintenance buttons: nozzle check and head cleaning."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import EpsonConfigEntry
from .const import ACTION_HEAD_CLEANING, ACTION_NOZZLE_CHECK
from .entity import EpsonEntity


async def async_setup_entry(hass: HomeAssistant, entry: EpsonConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager = entry.runtime_data
    async_add_entities(
        [
            EpsonJobButton(manager, ACTION_NOZZLE_CHECK, "mdi:printer-eye"),
            EpsonJobButton(manager, ACTION_HEAD_CLEANING, "mdi:water-sync"),
        ]
    )


class EpsonJobButton(EpsonEntity, ButtonEntity):
    """Send one maintenance job to the printer."""

    def __init__(self, manager, action: str, icon: str) -> None:
        super().__init__(manager, action)
        self._action = action
        self._attr_icon = icon

    async def async_press(self) -> None:
        if not await self.manager.async_run(self._action, trigger="manual"):
            raise HomeAssistantError(f"Could not reach {self.manager.title} at {self.manager.host}")
