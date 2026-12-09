""" The acceptance checks of the processed dataset (DS.5.5, FR-01) """

from typing import Any


class AcceptanceChecker:
    """
    Checks the processed rows against the rules of DS.5.5 that hold for any race: the expected values of the race of
    the laboratory (36,453 rows, RaceTime up to 4874.978) are printed by the preprocess program, to be compared by eye.
    Every check returns the description of its failures: an empty list means that the file is accepted.
    """

    TOLERANCE_S: float = 0.001   # rounding tolerance of the sums of times (DS.5.5)

    def check(self, raw_row_count: int, rows: list[dict[str, Any]]) -> list[str]:
        failures: list[str] = []
        if len(rows) != raw_row_count:
            failures.append(f"{len(rows)} rows instead of {raw_row_count}: no row must be removed")
        if not rows:
            return failures + ["the file has no rows"]
        failures += self._no_empty_values(rows)
        failures += self._race_time(rows)
        failures += self._laps(rows)
        failures += self._ranges(rows)
        return failures

    @staticmethod
    def _no_empty_values(rows: list[dict[str, Any]]) -> list[str]:
        empty: int = sum(1 for row in rows for value in row.values() if value is None or value == "")
        return [f"{empty} empty values"] if empty else []

    def _race_time(self, rows: list[dict[str, Any]]) -> list[str]:
        failures: list[str] = []
        equal_pairs: int = 0
        for index in range(1, len(rows)):
            previous, current = rows[index - 1], rows[index]
            if current["RaceTime"] < previous["RaceTime"]:
                failures.append(f"row {index}: RaceTime decreases ({previous['RaceTime']} -> {current['RaceTime']})")
            elif current["RaceTime"] == previous["RaceTime"]:
                equal_pairs += 1
                if current["LapNumber"] == previous["LapNumber"]:
                    failures.append(f"row {index}: same RaceTime {current['RaceTime']} inside lap "
                                    f"{current['LapNumber']}")
        lap_changes: int = len({row["LapNumber"] for row in rows}) - 1
        if equal_pairs != lap_changes:
            failures.append(f"{equal_pairs} pairs of rows with the same RaceTime, expected {lap_changes} "
                            f"(one per lap change)")
        pairs: set[tuple[int, float]] = {(row["LapNumber"], row["RaceTime"]) for row in rows}
        if len(pairs) != len(rows):
            failures.append("the pair (LapNumber, RaceTime) is not unique")
        wrong_sums: int = sum(1 for row in rows if abs(row["RaceTime"] - row["LapStartTime"] - row["LapElapsedTime"])
                              > self.TOLERANCE_S)
        if wrong_sums:
            failures.append(f"{wrong_sums} rows where RaceTime != LapStartTime + LapElapsedTime")
        return failures

    def _laps(self, rows: list[dict[str, Any]]) -> list[str]:
        failures: list[str] = []
        laps: dict[int, list[dict[str, Any]]] = {}
        for row in rows:
            laps.setdefault(row["LapNumber"], []).append(row)
        numbers: list[int] = sorted(laps)
        if numbers != list(range(1, len(numbers) + 1)):
            failures.append(f"the laps are not numbered from 1 without gaps: {numbers}")
        previous_end: float | None = None
        for number in numbers:
            lap_rows: list[dict[str, Any]] = laps[number]
            if len({row["LapStartTime"] for row in lap_rows}) != 1 or len({row["LapDuration"] for row in lap_rows}) != 1:
                failures.append(f"lap {number}: LapStartTime or LapDuration is not the same in all its rows")
                continue
            start, duration = lap_rows[0]["LapStartTime"], lap_rows[0]["LapDuration"]
            if any(row["LapElapsedTime"] > duration for row in lap_rows):
                failures.append(f"lap {number}: a LapElapsedTime is larger than LapDuration")
            if lap_rows[-1]["LapElapsedTime"] != duration:
                failures.append(f"lap {number}: the last row has LapElapsedTime != LapDuration")
            if previous_end is not None and abs(start - previous_end) > self.TOLERANCE_S:
                failures.append(f"lap {number}: LapStartTime {start} != end of the previous lap {previous_end:.3f}")
            previous_end = start + duration
        return failures

    @staticmethod
    def _ranges(rows: list[dict[str, Any]]) -> list[str]:
        failures: list[str] = []
        if any(row["Throttle"] > 100 or row["Throttle"] < 0 for row in rows):
            failures.append("Throttle out of [0, 100]")
        if any(row["RelativeDistance"] > 1 or row["RelativeDistance"] < 0 for row in rows):
            failures.append("RelativeDistance out of [0, 1]")
        return failures
