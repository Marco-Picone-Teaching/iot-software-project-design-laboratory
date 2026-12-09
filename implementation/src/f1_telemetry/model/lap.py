""" One lap of a race, as known by the collector (CTR.1.6, DM.1.2) """

from dataclasses import dataclass
from enum import Enum


class LapStatus(Enum):
    COMPLETED = "completed"
    IN_PROGRESS = "in_progress"


@dataclass(frozen=True)
class Lap:
    """ A completed lap (from LAP_COMPLETED) or the lap in progress (the current lap) """

    lap_number: int
    status: LapStatus
    start_time: float | None   # s since the race start; None if not known (collector started late)
    lap_time: float | None     # s; None while in progress
