""" The aggregate of one telemetry window (CTR.1.3, DM.1.2) """

from dataclasses import dataclass


@dataclass(frozen=True)
class WindowAggregate:
    """ Mean values of the instants of one window (ADR-0004), at the race time of its latest instant (OQ.5) """

    race_time: float      # s since the race start: race time of the latest instant
    lap: int              # lap of the latest instant (ADR-0002)
    instants: int         # number of instants used (ADR-0003)
    avg_speed: float      # m/s
    avg_rpm: int          # 1/min
    avg_throttle: float   # ratio 0 - 1
    brake_ratio: float    # ratio 0 - 1
    gear: int             # most frequent gear, the highest in a tie
