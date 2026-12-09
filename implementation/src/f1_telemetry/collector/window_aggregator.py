""" The aggregate of one telemetry window (FR-09, ADR-0002, ADR-0003, ADR-0004) """

from collections import Counter

from f1_telemetry.model.telemetry_sample import TelemetrySample
from f1_telemetry.model.window_aggregate import WindowAggregate


class WindowAggregator:
    """
    1. Instants (ADR-0003): the samples with the same race time are one instant; of two samples of a lap change, the
       one of the higher lap (the start of the new lap) is kept.
    2. Plain means of the instants (ADR-0004), rounded as in CTR.1.3; the most frequent gear, the highest in a tie.
    3. Time and lap of the aggregate: those of the latest instant (OQ.5, ADR-0002).
    """

    @staticmethod
    def instants(samples: list[TelemetrySample]) -> list[TelemetrySample]:
        """ One sample per race time, in order of race time (ADR-0003) """
        by_time: dict[float, TelemetrySample] = {}
        for sample in samples:
            kept: TelemetrySample | None = by_time.get(sample.race_time)
            if kept is None or sample.lap > kept.lap:
                by_time[sample.race_time] = sample
        return [by_time[race_time] for race_time in sorted(by_time)]

    def aggregate(self, samples: list[TelemetrySample]) -> WindowAggregate:
        if not samples:
            raise ValueError("a window without samples has no aggregate")
        instants: list[TelemetrySample] = self.instants(samples)
        count: int = len(instants)
        gears: Counter[int] = Counter(instant.gear for instant in instants)
        most: int = max(gears.values())
        latest: TelemetrySample = instants[-1]
        return WindowAggregate(
            race_time=latest.race_time,
            lap=latest.lap,
            instants=count,
            avg_speed=round(sum(instant.speed for instant in instants) / count, 3),
            avg_rpm=round(sum(instant.rpm for instant in instants) / count),
            avg_throttle=round(sum(instant.throttle for instant in instants) / count, 3),
            brake_ratio=round(sum(1 for instant in instants if instant.brake) / count, 3),
            gear=max(gear for gear, times in gears.items() if times == most))
