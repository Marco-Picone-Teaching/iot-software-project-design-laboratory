""" The processed dataset of one driver, loaded by the device (CON-07) """

import csv
from pathlib import Path

from f1_telemetry.model.dataset_lap import DatasetLap
from f1_telemetry.model.telemetry_sample import TelemetrySample


class ProcessedDataset:
    """
    All the samples of the processed file (DS.5.2), in order of RaceTime, converted to the units of the contracts
    (CTR.1.1), and the timing of every lap. Loaded at once in memory: the replay selects the samples of each window
    with a binary search on the race times (ADR-0001).
    """

    def __init__(self, samples: list[TelemetrySample], laps: dict[int, DatasetLap]) -> None:
        if not samples:
            raise ValueError("the dataset has no samples")
        self.samples: list[TelemetrySample] = samples
        self.laps: dict[int, DatasetLap] = laps
        self.race_times: list[float] = [sample.race_time for sample in samples]   # sorted: for bisect

    @property
    def last_race_time(self) -> float:
        return self.samples[-1].race_time

    @classmethod
    def load(cls, path: Path) -> "ProcessedDataset":
        """ Reads the processed CSV; raises ValueError if it cannot be read, or is not in order of RaceTime """
        samples: list[TelemetrySample] = []
        laps: dict[int, DatasetLap] = {}
        try:
            with path.open(newline="", encoding="utf-8") as file:
                for row in csv.DictReader(file):
                    lap: int = int(row["LapNumber"])
                    samples.append(TelemetrySample(
                        race_time=float(row["RaceTime"]),
                        lap=lap,
                        speed=round(float(row["Speed"]) / 3.6, 3),          # km/h -> m/s
                        rpm=int(row["RPM"]),
                        gear=int(row["nGear"]),
                        throttle=round(float(row["Throttle"]) / 100, 3),    # % -> ratio
                        brake=row["Brake"] == "1",
                        rel_distance=float(row["RelativeDistance"]),
                        x=round(float(row["X"]) / 10, 2),                   # 1/10 m -> m
                        y=round(float(row["Y"]) / 10, 2),
                        z=round(float(row["Z"]) / 10, 2)))
                    laps.setdefault(lap, DatasetLap(lap, float(row["LapStartTime"]), float(row["LapDuration"])))
        except OSError as error:
            raise ValueError(f"cannot read the dataset {path}: {error}") from error
        except (KeyError, ValueError) as error:
            raise ValueError(f"the dataset {path} is not a processed dataset (DS.5.2): {error}") from error
        if any(later.race_time < earlier.race_time for earlier, later in zip(samples, samples[1:])):
            raise ValueError(f"the dataset {path} is not in order of RaceTime")
        return cls(samples, laps)
