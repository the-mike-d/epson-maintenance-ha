"""Runtime state, scheduler and job runner for one printer."""
from __future__ import annotations

from collections.abc import Callable
import asyncio
from datetime import datetime, time, timedelta
import logging

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import (
    ACTION_HEAD_CLEANING,
    ACTION_NOZZLE_CHECK,
    DEFAULT_SCHEDULE_DAY,
    DEFAULT_SCHEDULE_TIME,
    EVENT_JOB,
    ONLINE_SCAN_SECONDS,
    SCHEDULE_DAILY,
    SCHEDULE_OFF,
    WEEKDAYS,
)
from .printer import CMD_HEAD_CLEANING, CMD_NOZZLE_CHECK, PrinterError, async_is_online, async_send, build_job

_LOGGER = logging.getLogger(__name__)

COMMANDS = {ACTION_NOZZLE_CHECK: CMD_NOZZLE_CHECK, ACTION_HEAD_CLEANING: CMD_HEAD_CLEANING}


class PrinterManager:
    """Holds settings and state shared by the entities of one config entry."""

    def __init__(self, hass: HomeAssistant, entry_id: str, title: str, host: str, port: int) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.title = title
        self.host = host
        self.port = port
        self.online: bool | None = None
        self.schedule_day: str = DEFAULT_SCHEDULE_DAY
        self.schedule_time: time = time.fromisoformat(DEFAULT_SCHEDULE_TIME)
        self.last_run: dict[str, datetime | None] = {ACTION_NOZZLE_CHECK: None, ACTION_HEAD_CLEANING: None}
        self.last_result: str | None = None
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._lock = asyncio.Lock()

    # ----- listeners -----
    @callback
    def add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)

        @callback
        def remove() -> None:
            self._listeners.remove(update)

        return remove

    @callback
    def notify(self) -> None:
        for update in list(self._listeners):
            update()

    # ----- lifecycle -----
    async def async_start(self) -> None:
        await self.async_refresh_online()
        self._unsubs.append(
            async_track_time_interval(self.hass, self._interval_online, timedelta(seconds=ONLINE_SCAN_SECONDS))
        )
        self._unsubs.append(async_track_time_change(self.hass, self._minute_tick, second=0))

    @callback
    def async_stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    async def _interval_online(self, _now: datetime) -> None:
        await self.async_refresh_online()

    async def async_refresh_online(self) -> bool:
        online = await async_is_online(self.host, self.port)
        if online != self.online:
            self.online = online
            self.notify()
        return online

    # ----- schedule -----
    def next_scheduled(self, now: datetime | None = None) -> datetime | None:
        """Next scheduled nozzle check, in local time."""
        if self.schedule_day == SCHEDULE_OFF:
            return None
        now = dt_util.as_local(now or dt_util.now())
        for days_ahead in range(0, 8):
            day = (now + timedelta(days=days_ahead)).date()
            if self.schedule_day != SCHEDULE_DAILY and WEEKDAYS[day.weekday()] != self.schedule_day:
                continue
            candidate = datetime.combine(day, self.schedule_time, tzinfo=now.tzinfo)
            if candidate > now:
                return candidate
        return None

    async def _minute_tick(self, now: datetime) -> None:
        if self.schedule_day == SCHEDULE_OFF:
            return
        local = dt_util.as_local(now)
        if (local.hour, local.minute) != (self.schedule_time.hour, self.schedule_time.minute):
            return
        if self.schedule_day != SCHEDULE_DAILY and WEEKDAYS[local.weekday()] != self.schedule_day:
            return
        _LOGGER.info("Scheduled nozzle check for %s", self.title)
        await self.async_run(ACTION_NOZZLE_CHECK, trigger="schedule")
        self.notify()  # next-run sensor moves on

    # ----- jobs -----
    async def async_run(self, action: str, trigger: str = "manual") -> bool:
        """Send a maintenance job. Fires an event either way; returns success."""
        error: str | None = None
        async with self._lock:
            try:
                await async_send(
                    self.host, self.port, build_job(COMMANDS[action], eject=action == ACTION_NOZZLE_CHECK)
                )
            except PrinterError as err:
                error = str(err)
                _LOGGER.warning("%s for %s failed: %s", action, self.title, err)
        success = error is None
        if success:
            self.last_run[action] = dt_util.now()
            self.online = True
        else:
            self.online = await async_is_online(self.host, self.port)
        self.last_result = "ok" if success else "failed"
        self.hass.bus.async_fire(
            EVENT_JOB,
            {
                "entry_id": self.entry_id,
                "printer": self.title,
                "action": action,
                "trigger": trigger,
                "success": success,
                "error": error,
            },
        )
        self.notify()
        return success
