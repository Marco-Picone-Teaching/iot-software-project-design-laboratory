""" One telemetry sample of a car, in the units of the contracts (CTR.1.1, DM.1.2) """

from dataclasses import dataclass


@dataclass(frozen=True)
class TelemetrySample:
    """
    One row of the processed dataset (DS.5.2), converted to the SenML units suggested by FS.3.2: the device reads it from the
    dataset, the collector decodes it from a telemetry pack. Two samples can have the same race time: the end of a lap
    and the start of the next one (DS.5.3).
    """

    race_time: float      # s since the race start (RaceTime)
    lap: int              # LapNumber
    speed: float          # m/s
    rpm: int              # 1/min
    gear: int             # 0 - 8
    throttle: float       # ratio 0 - 1
    brake: bool
    rel_distance: float   # ratio 0 - 1
    x: float              # m
    y: float              # m
    z: float              # m
