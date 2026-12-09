""" Selection of the samples of a window, on the samples sorted by race time (ADR-0001) """

from bisect import bisect_left

from f1_telemetry.dataset.processed_dataset import ProcessedDataset
from f1_telemetry.model.telemetry_sample import TelemetrySample


class WindowSelector:
    """ Every selection is a range [from, to) of race time, found with two binary searches """

    def __init__(self, dataset: ProcessedDataset) -> None:
        self.dataset: ProcessedDataset = dataset

    def between(self, start: float, end: float) -> list[TelemetrySample]:
        """ The samples with start <= RaceTime < end, in order (both samples of a lap change included) """
        first: int = bisect_left(self.dataset.race_times, start)
        last: int = bisect_left(self.dataset.race_times, end)
        return self.dataset.samples[first:last]
