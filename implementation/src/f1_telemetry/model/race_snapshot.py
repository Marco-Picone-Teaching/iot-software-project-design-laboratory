""" A consistent copy of the state of the race of one driver, read by the HTTP API (CTR.1.7) """

from dataclasses import dataclass

from f1_telemetry.model.lap import Lap
from f1_telemetry.model.race_status import RaceStatus
from f1_telemetry.model.window_aggregate import WindowAggregate


@dataclass(frozen=True)
class RaceSnapshot:
    driver_id: str
    car_number: int
    status: RaceStatus
    race_start_time: float | None             # Unix time; None while not started
    race_time: float                          # latest race time known, 0.0 before the start
    current_lap: int | None                   # lap of the latest aggregate
    completed_laps: int
    last_lap: Lap | None                      # completed lap with the highest number
    best_lap: Lap | None                      # completed lap with the lowest lap time
    latest_aggregate: WindowAggregate | None
