""" The samples shown by the User Interface (ADR-0012, DM.1.2) """

from dataclasses import dataclass, field


@dataclass
class CarSamples:
    """
    The samples of the laps to show, one list per value, in order of race time. The values keep the units of the
    processed dataset (km/h, %, 0/1), the ones a person expects to read (FS.3.2); only X, Y, Z are shown in metres.
    """

    race_time: list[float] = field(default_factory=list)   # s since the race start (RaceTime)
    lap: list[int] = field(default_factory=list)           # LapNumber
    lap_time: list[float] = field(default_factory=list)    # s since the start of the lap (LapElapsedTime)
    x: list[float] = field(default_factory=list)           # m
    y: list[float] = field(default_factory=list)           # m
    z: list[float] = field(default_factory=list)           # m
    speed: list[float] = field(default_factory=list)       # km/h
    throttle: list[float] = field(default_factory=list)    # % (0 - 100)
    brake: list[int] = field(default_factory=list)         # 1 = brake applied, 0 = not applied

    def __len__(self) -> int:
        return len(self.race_time)

    def laps_text(self) -> str:
        """ 'lap 14' or 'laps 14-16', for the title """
        first, last = self.lap[0], self.lap[-1]
        return f"lap {first}" if first == last else f"laps {first}-{last}"

    def lap_starts(self) -> list[float]:
        """ The race times at which a new lap starts inside the samples """
        return [self.race_time[index] for index in range(1, len(self)) if self.lap[index] != self.lap[index - 1]]
