""" The timing of one lap, as rebuilt by the preprocessing (DS.5.3) """

from dataclasses import dataclass


@dataclass(frozen=True)
class DatasetLap:
    """ LapStartTime and LapDuration of one lap of the processed dataset: used by the device for LAP_COMPLETED """

    lap_number: int
    start_time: float   # s since the race start (LapStartTime)
    duration: float     # s (LapDuration)

    @property
    def end_time(self) -> float:
        """ Race time at which the lap ends: the start of the next lap """
        return round(self.start_time + self.duration, 3)
