""" The input of the User Interface: one CSV file with the structure of the processed dataset (C-08, OQ.16) """

import csv
from pathlib import Path

from f1_telemetry.ui.car_samples import CarSamples
from f1_telemetry.ui.lap_range import LapRange


class RaceCsvReader:
    """
    Reads the whole race (the processed dataset, DS.5.2) or the CSV of a completed lap returned by the HTTP API
    (CTR.1.9): the two have the same columns, so they are read in the same way. A file that cannot be read, or that does
    not have the columns of DS.5.2, raises ValueError with the reason (FR-23).
    """

    COLUMNS: list[str] = ["RaceTime", "LapNumber", "LapStartTime", "LapElapsedTime", "LapDuration", "RPM", "Speed",
                          "nGear", "Throttle", "Brake", "RelativeDistance", "X", "Y", "Z"]

    def read(self, path: Path, laps: LapRange) -> CarSamples:
        """ The samples of the laps in `laps`, in the order of the file (the order of RaceTime) """
        samples: CarSamples = CarSamples()
        try:
            with path.open(newline="", encoding="utf-8") as file:
                reader: csv.DictReader[str] = csv.DictReader(file)
                if reader.fieldnames != self.COLUMNS:
                    raise ValueError(f"{path} does not have the columns of the processed dataset (DS.5.2): "
                                     f"{', '.join(reader.fieldnames or [])}")
                for line, row in enumerate(reader, start=2):
                    lap: int = self._number(row, "LapNumber", line, int)
                    if laps.contains(lap):
                        self._append(samples, row, lap, line)
        except OSError as error:
            raise ValueError(f"cannot read {path}: {error}") from error
        return samples

    def _append(self, samples: CarSamples, row: dict[str, str], lap: int, line: int) -> None:
        samples.race_time.append(self._number(row, "RaceTime", line, float))
        samples.lap.append(lap)
        samples.lap_time.append(self._number(row, "LapElapsedTime", line, float))
        samples.x.append(self._number(row, "X", line, float) / 10)   # 1/10 m -> m
        samples.y.append(self._number(row, "Y", line, float) / 10)
        samples.z.append(self._number(row, "Z", line, float) / 10)
        samples.speed.append(self._number(row, "Speed", line, float))
        samples.throttle.append(self._number(row, "Throttle", line, float))
        samples.brake.append(self._number(row, "Brake", line, int))

    @staticmethod
    def _number[T: (int, float)](row: dict[str, str], column: str, line: int, kind: type[T]) -> T:
        """ The value of a column, or ValueError naming the line and the column """
        try:
            return kind(row[column])
        except ValueError:
            raise ValueError(f"line {line}: {column} is not a number: {row[column]!r}") from None
