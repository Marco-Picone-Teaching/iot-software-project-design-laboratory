""" One event of the device (CTR.1.4) """

from dataclasses import dataclass

from f1_telemetry.model.event_type import EventType


@dataclass(frozen=True)
class RaceEvent:
    """
    An event of the race of one driver. The fields after race_time are the data of the event: each type has its own,
    the others are None. Use the class methods to build a valid event.
    """

    type: EventType
    driver_id: str
    race_time: float                       # s since the race start
    race_start_time: float | None = None   # SESSION_STARTED: Unix time
    car_number: int | None = None          # SESSION_STARTED
    lap_number: int | None = None          # LAP_COMPLETED
    lap_time: float | None = None          # LAP_COMPLETED: s
    completed_laps: int | None = None      # SESSION_ENDED

    @classmethod
    def session_started(cls, driver_id: str, race_start_time: float, car_number: int) -> "RaceEvent":
        return cls(EventType.SESSION_STARTED, driver_id, 0.0, race_start_time=race_start_time, car_number=car_number)

    @classmethod
    def lap_completed(cls, driver_id: str, race_time: float, lap_number: int, lap_time: float) -> "RaceEvent":
        return cls(EventType.LAP_COMPLETED, driver_id, race_time, lap_number=lap_number, lap_time=lap_time)

    @classmethod
    def session_ended(cls, driver_id: str, race_time: float, completed_laps: int) -> "RaceEvent":
        return cls(EventType.SESSION_ENDED, driver_id, race_time, completed_laps=completed_laps)
