""" The current race of one driver, in the collector (FR-10 - FR-12, DM.1.2, DM.2.2) """

import logging

from f1_telemetry.model.event_type import EventType
from f1_telemetry.model.lap import Lap, LapStatus
from f1_telemetry.model.race_event import RaceEvent
from f1_telemetry.model.race_snapshot import RaceSnapshot
from f1_telemetry.model.race_status import RaceStatus
from f1_telemetry.model.telemetry_sample import TelemetrySample
from f1_telemetry.model.window_aggregate import WindowAggregate

logger: logging.Logger = logging.getLogger(__name__)


class DriverRace:
    """
    The state of the current race of one driver. Not thread-safe: the DataCollector calls it under its lock.

    The race start time identifies the race (ADR-0005): a message of a later race start time starts a new race and
    discards the old one; a message of an earlier one is discarded. The events are facts, not increments (ADR-0006):
    the completed laps are stored by number, and every count is derived from them.
    """

    def __init__(self, driver_id: str, car_number: int) -> None:
        self.driver_id: str = driver_id
        self.car_number: int = car_number
        self.status: RaceStatus = RaceStatus.NOT_STARTED
        self.race_start_time: float | None = None
        self.race_time: float = 0.0
        self.current_lap: int | None = None
        self.completed: dict[int, Lap] = {}
        self.samples: dict[int, list[TelemetrySample]] = {}   # the samples received, by lap (OQ.15)
        self.aggregates: list[WindowAggregate] = []           # the stats of the laps (C-07)

    # ---- input: telemetry and events -----------------------------------------------------------------------------

    def apply_telemetry(self, race_start_time: float, samples: list[TelemetrySample],
                        aggregate: WindowAggregate) -> bool:
        """ The samples of one telemetry message of the race `race_start_time` and their aggregate; False if discarded """
        if not self._select_race(race_start_time):
            return False
        if self.status is RaceStatus.NOT_STARTED:
            self.status = RaceStatus.RUNNING
        for sample in samples:   # the two samples of a lap change go each to its own lap
            self.samples.setdefault(sample.lap, []).append(sample)
        self.aggregates.append(aggregate)
        self.current_lap = aggregate.lap
        self.race_time = max(self.race_time, aggregate.race_time)
        return True

    def apply_event(self, event: RaceEvent) -> bool:
        """ One event (C-02); False if it was discarded """
        if event.type is EventType.SESSION_STARTED:
            assert event.race_start_time is not None
            if not self._select_race(event.race_start_time):
                return False
            if self.status is RaceStatus.NOT_STARTED:
                self.status = RaceStatus.RUNNING
        elif self.race_start_time is None:   # LAP_COMPLETED, SESSION_ENDED: only for a known race (ADR-0005)
            logger.warning("%s: %s discarded, no race known yet", self.driver_id, event.type.value)
            return False
        elif event.type is EventType.LAP_COMPLETED:
            assert event.lap_number is not None and event.lap_time is not None
            if event.lap_number in self.completed:   # already known: a duplicated event changes nothing
                logger.info("%s: lap %d already completed, event ignored", self.driver_id, event.lap_number)
                return True
            self.completed[event.lap_number] = Lap(event.lap_number, LapStatus.COMPLETED,
                                                   round(event.race_time - event.lap_time, 3), event.lap_time)
        else:
            self.status = RaceStatus.FINISHED
        self.race_time = max(self.race_time, event.race_time)
        return True

    def _select_race(self, race_start_time: float) -> bool:
        """ ADR-0005: the race of a message, by its race start time """
        if self.race_start_time is None or race_start_time > self.race_start_time:
            if self.race_start_time is not None:
                logger.info("%s: new race (start %.3f), the previous one (start %.3f) is discarded", self.driver_id,
                            race_start_time, self.race_start_time)
            self._reset(race_start_time)
            return True
        if race_start_time < self.race_start_time:
            logger.warning("%s: message of an old race (start %.3f) discarded", self.driver_id, race_start_time)
            return False
        return True

    def _reset(self, race_start_time: float) -> None:
        self.status = RaceStatus.RUNNING
        self.race_start_time = race_start_time
        self.race_time = 0.0
        self.current_lap = None
        self.completed = {}
        self.samples = {}
        self.aggregates = []

    # ---- output: the views of the HTTP API -----------------------------------------------------------------------

    def laps(self) -> list[Lap]:
        """ The completed laps and the lap in progress, in order of number (DM.1.2, C-04) """
        laps: list[Lap] = [self.completed[number] for number in sorted(self.completed)]
        if (self.status is RaceStatus.RUNNING and self.current_lap is not None
                and self.current_lap not in self.completed):
            previous: Lap | None = self.completed.get(self.current_lap - 1)
            start_time: float | None = None
            if previous is not None and previous.start_time is not None and previous.lap_time is not None:
                start_time = round(previous.start_time + previous.lap_time, 3)
            laps.append(Lap(self.current_lap, LapStatus.IN_PROGRESS, start_time, None))
        return laps

    def lap(self, lap_number: int) -> Lap | None:
        return next((lap for lap in self.laps() if lap.lap_number == lap_number), None)

    def lap_samples(self, lap_number: int) -> list[TelemetrySample]:
        """ The samples of a lap received so far, in order of race time (C-06) """
        return list(self.samples.get(lap_number, []))

    def lap_aggregates(self, lap_number: int) -> list[WindowAggregate]:
        """ The aggregates of a lap, oldest first: its stats (ADR-0002, C-07) """
        return [aggregate for aggregate in self.aggregates if aggregate.lap == lap_number]

    def snapshot(self) -> RaceSnapshot:
        completed: list[Lap] = [self.completed[number] for number in sorted(self.completed)]
        best: Lap | None = min(completed, key=lambda lap: (lap.lap_time or 0.0, lap.lap_number), default=None)
        return RaceSnapshot(
            driver_id=self.driver_id,
            car_number=self.car_number,
            status=self.status,
            race_start_time=self.race_start_time,
            race_time=self.race_time,
            current_lap=self.current_lap,
            completed_laps=len(completed),
            last_lap=completed[-1] if completed else None,
            best_lap=best,
            latest_aggregate=self.aggregates[-1] if self.aggregates else None)
