""" The preprocessing of the raw TracingInsights CSV into the processed dataset (DS.5, FR-01) """

import csv
from pathlib import Path
from typing import Any

# Columns of the processed file, in the required order (DS.5.2). Every other column of the raw file is dropped.
OUTPUT_COLUMNS: list[str] = [
    "RaceTime", "LapNumber", "LapStartTime", "LapElapsedTime", "LapDuration",
    "RPM", "Speed", "nGear", "Throttle", "Brake", "RelativeDistance", "X", "Y", "Z",
]


class TelemetryPreprocessor:
    """
    Rebuilds the race time (DS.5.3) and cleans the values (DS.5.4) of the raw file. No row is removed: the two samples
    of every lap change are both kept, with the same RaceTime (DS.5.3, note on the duplicated lap boundary samples).

        LapElapsedTime = Time in seconds                                  (step 1)
        LapDuration    = largest LapElapsedTime of the lap                (step 2)
        LapStartTime   = LapStartTime + LapDuration of the previous lap   (step 3; 0 for lap 1)
        RaceTime       = LapStartTime + LapElapsedTime                    (step 4)
    """

    def read_raw(self, path: Path) -> list[dict[str, str]]:
        """ All the rows of the raw file, as text: the lap durations need every row before any RaceTime """
        with path.open(newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    def process(self, raw_rows: list[dict[str, str]]) -> list[dict[str, Any]]:
        """ The processed rows, in the same order as the raw rows """
        durations: dict[int, float] = self.lap_durations(raw_rows)
        start_times: dict[int, float] = self.lap_start_times(durations)
        return [self._process_row(row, durations, start_times) for row in raw_rows]

    def write(self, path: Path, rows: list[dict[str, Any]]) -> None:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer: csv.DictWriter[str] = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)

    @staticmethod
    def parse_time(value: str) -> float:
        """ Step 1: '0 days 00:01:35.628000' -> 0*86400 + 0*3600 + 1*60 + 35.628 = 95.628 """
        days, clock = value.split(" days ")
        hours, minutes, seconds = clock.split(":")
        return int(days) * 86400 + int(hours) * 3600 + int(minutes) * 60 + float(seconds)

    def lap_durations(self, raw_rows: list[dict[str, str]]) -> dict[int, float]:
        """ Step 2: {lap number: largest LapElapsedTime of the lap} """
        durations: dict[int, float] = {}
        for row in raw_rows:
            lap: int = int(row["LapNumber"])
            durations[lap] = max(durations.get(lap, 0.0), self.parse_time(row["Time"]))
        return durations

    @staticmethod
    def lap_start_times(durations: dict[int, float]) -> dict[int, float]:
        """ Step 3: lap 1 starts at 0; every lap starts when the previous one ends (laps visited in order) """
        start_times: dict[int, float] = {}
        current_start: float = 0.0
        for lap in sorted(durations):
            start_times[lap] = current_start
            current_start += durations[lap]
        return start_times

    def _process_row(self, row: dict[str, str], durations: dict[int, float],
                     start_times: dict[int, float]) -> dict[str, Any]:
        lap: int = int(row["LapNumber"])
        lap_elapsed_time: float = self.parse_time(row["Time"])
        lap_start_time: float = start_times[lap]
        # rounding only at the end, so that the rounding errors do not add up (step 4)
        return {
            "RaceTime": round(lap_start_time + lap_elapsed_time, 3),
            "LapNumber": lap,
            "LapStartTime": round(lap_start_time, 3),         # step 5: the partial values are kept
            "LapElapsedTime": round(lap_elapsed_time, 3),
            "LapDuration": round(durations[lap], 3),
            "RPM": round(float(row["RPM"])),                  # DS.5.4: rounding, clipping, conversions
            "Speed": round(float(row["Speed"]), 1),
            "nGear": int(row["nGear"]),
            "Throttle": round(self._clip(float(row["Throttle"]), 0.0, 100.0), 1),
            "Brake": 1 if row["Brake"] == "True" else 0,
            "RelativeDistance": round(self._clip(float(row["RelativeDistance"]), 0.0, 1.0), 4),
            "X": round(float(row["X"]), 1),
            "Y": round(float(row["Y"]), 1),
            "Z": round(float(row["Z"]), 1),
        }

    @staticmethod
    def _clip(value: float, low: float, high: float) -> float:
        return max(low, min(high, value))
