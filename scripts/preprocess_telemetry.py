"""
Preprocessing of the raw TracingInsights telemetry CSV (step P3 of the laboratory).

What This Script Does
---------------------
The raw file downloaded from TracingInsights contains one row per telemetry
sample, but its time column (`Time`) restarts from zero at every lap. The
emulated device needs a single clock that keeps increasing from the start to
the end of the race. This script:

  1. converts `Time` into seconds          -> LapElapsedTime
  2. computes the duration of every lap    -> LapDuration
  3. computes when every lap started       -> LapStartTime
  4. rebuilds the time since race start    -> RaceTime = LapStartTime + LapElapsedTime
  5. keeps the partial values as columns
  6. cleans the values and keeps only the columns needed by the laboratory

Steps 1-5 follow the numbering of docs/01-dataset.md, Section 5.3; step 6 is Section 5.4.

Input:  dataset/2026_antonelli_italian_gp_telemetry.csv  (36,453 rows, 21 columns)
Output: dataset/telemetry_processed.csv                  (36,453 rows, 14 columns)

No row is removed. At every lap change the input contains two samples taken at
the same instant (the end of lap N and the start of lap N+1): both are kept, so
in the output they have the same RaceTime (see the note in docs/01-dataset.md, Section 5.3).

Usage (From The Folder Scripts)
-------------------------------
    python3 preprocess_telemetry.py
    python3 preprocess_telemetry.py --input <raw.csv> --output <processed.csv>

Only the Python standard library is used: no external package, no virtual environment and no uv project are
required. Any Python 3.9 or later runs it.
"""

import argparse
import csv
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# The laboratory folder is the parent of the folder containing this script
# (scripts/ -> laboratory folder). Default paths are built from it, so the
# script works regardless of the folder it is launched from.
LAB_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = LAB_DIR / "dataset" / "2026_antonelli_italian_gp_telemetry.csv"
DEFAULT_OUTPUT = LAB_DIR / "dataset" / "telemetry_processed.csv"

# Columns of the output file, in the required order (docs/01-dataset.md, Section 5.2).
# Every other column of the input file (index, Time, DRS, Distance,
# DriverAhead, DistanceToDriverAhead, AccelerationX/Y/Z, Driver, Lap) is dropped
# simply by not being listed here.
OUTPUT_COLUMNS = [
    "RaceTime",          # s, time since the race start (rebuilt)
    "LapNumber",         # lap of the sample
    "LapStartTime",      # s, when the lap started, since the race start (partial value)
    "LapElapsedTime",    # s, time since the start of the lap (partial value)
    "LapDuration",       # s, duration of the lap (partial value)
    "RPM",               # rev/min
    "Speed",             # km/h
    "nGear",             # engaged gear, 0-8
    "Throttle",          # %, 0-100
    "Brake",             # 1 = brake applied, 0 = not applied
    "RelativeDistance",  # position in the lap, 0.0-1.0
    "X", "Y", "Z",       # position on the track, 1/10 m
]


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def parse_time(value: str) -> float:
    """Convert the text of the `Time` column into seconds (Step 1).

    The column stores a pandas timedelta as text, in the format
    '<days> days <hours>:<minutes>:<seconds>'. Example:

        '0 days 00:01:35.628000'  ->  0*86400 + 0*3600 + 1*60 + 35.628  =  95.628
    """
    # '0 days 00:01:35.628000' -> '0' and '00:01:35.628000'
    days_part, clock_part = value.split(" days ")
    # '00:01:35.628000' -> '00', '01', '35.628000'
    hours, minutes, seconds = clock_part.split(":")
    # Seconds keep their decimal part (milliseconds), so they are a float.
    return int(days_part) * 86400 + int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def clip(value: float, low: float, high: float) -> float:
    """Limit a value to the interval [low, high].

    Used for Throttle (a few raw samples reach 104%) and RelativeDistance
    (a few raw samples are slightly below 0).
    """
    return max(low, min(high, value))


def read_rows(path: Path) -> list[dict]:
    """Read the whole CSV file into memory.

    Every row becomes a dictionary {column name: value as text}. The file is
    small enough (~8 MB) to be loaded at once. All the rows are needed before
    computing RaceTime anyway, because the lap durations depend on the last
    sample of every lap.
    """
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------------------
# Rebuilding The Race Time (docs/01-dataset.md, Section 5.3)
# ---------------------------------------------------------------------------

def compute_lap_durations(rows: list[dict]) -> dict[int, float]:
    """Compute the duration of every lap (Step 2).

    The duration of a lap is the LapElapsedTime of its last sample, that is the
    largest LapElapsedTime among the samples of that lap. Using the maximum
    instead of "the last row" does not rely on the order of the rows.

    Returns a dictionary {lap number: duration in seconds}, for example
    {1: 95.628, 2: 87.011, 3: 146.043, ...}.
    """
    durations: dict[int, float] = {}
    for row in rows:
        lap = int(row["LapNumber"])
        elapsed = parse_time(row["Time"])
        # Keep the largest value seen so far for this lap
        # (0.0 if the lap has not been seen yet).
        durations[lap] = max(durations.get(lap, 0.0), elapsed)
    return durations


def compute_lap_start_times(durations: dict[int, float]) -> dict[int, float]:
    """Compute when every lap started, measured from the race start (Step 3).

    A lap starts exactly when the previous one ends, so:
        lap 1 starts at 0
        lap 2 starts at (start of lap 1) + (duration of lap 1)
        lap 3 starts at (start of lap 2) + (duration of lap 2)
        ...

    With the real data:
        lap 1 ->   0.000
        lap 2 ->   0.000 + 95.628 =  95.628
        lap 3 ->  95.628 + 87.011 = 182.639

    Returns a dictionary {lap number: start time in seconds}.
    """
    start_times: dict[int, float] = {}
    current_start = 0.0  # the race, and therefore lap 1, starts at 0
    # Laps must be visited in order: each start depends on the previous lap.
    for lap in sorted(durations):
        start_times[lap] = current_start
        # The next lap starts when this one ends.
        current_start += durations[lap]
    return start_times


# ---------------------------------------------------------------------------
# Building One Output Row (docs/01-dataset.md, Sections 5.3 And 5.4)
# ---------------------------------------------------------------------------

def process_row(row: dict, durations: dict[int, float], start_times: dict[int, float]) -> dict:
    """Turn one raw sample into one row of the output file.

    Applies Steps 1, 4 and 5 of Section 5.3 and the cleaning rules of
    Section 5.4. The values of the raw row are text, so every value is
    converted to the right type (int or float) before being processed.
    """
    lap = int(row["LapNumber"])

    # Step 1: time since the start of the lap, in seconds.
    lap_elapsed_time = parse_time(row["Time"])

    # Step 4: time since the start of the race.
    # Example (a sample of lap 2 with LapElapsedTime 0.064): 95.628 + 0.064 = 95.692
    lap_start_time = start_times[lap]
    race_time = lap_start_time + lap_elapsed_time

    # Times are rounded to 3 decimals (milliseconds, as in the input) only at
    # the end, so that rounding errors do not accumulate in the sums above.
    return {
        "RaceTime": round(race_time, 3),
        "LapNumber": lap,
        # Step 5: the partial values are written as columns too. They make the
        # result easy to check: RaceTime = LapStartTime + LapElapsedTime.
        "LapStartTime": round(lap_start_time, 3),
        "LapElapsedTime": round(lap_elapsed_time, 3),
        "LapDuration": round(durations[lap], 3),
        # Cleaning rules (Section 5.4): rounding, clipping and type conversion.
        "RPM": round(float(row["RPM"])),            # integer rev/min
        "Speed": round(float(row["Speed"]), 1),
        "nGear": int(row["nGear"]),
        "Throttle": round(clip(float(row["Throttle"]), 0.0, 100.0), 1),
        "Brake": 1 if row["Brake"] == "True" else 0,  # text 'True'/'False' -> 1/0
        "RelativeDistance": round(clip(float(row["RelativeDistance"]), 0.0, 1.0), 4),
        "X": round(float(row["X"]), 1),
        "Y": round(float(row["Y"]), 1),
        "Z": round(float(row["Z"]), 1),
    }


def write_rows(path: Path, rows: list[dict]) -> None:
    """Write the processed rows to a CSV file with a header line.

    DictWriter writes the columns in the order of OUTPUT_COLUMNS, whatever
    the order of the keys in the dictionaries.
    """
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# Main Program
# ---------------------------------------------------------------------------

def main() -> None:
    # Command line options: input and output paths, with sensible defaults.
    parser = argparse.ArgumentParser(description="Preprocess the raw F1 telemetry CSV.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="raw CSV file")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="processed CSV file")
    args = parser.parse_args()

    # 1. Read all the raw samples.
    raw_rows = read_rows(args.input)

    # 2-3. First pass over the data: lap durations and lap start times.
    #      They must be known before any RaceTime can be computed.
    durations = compute_lap_durations(raw_rows)
    start_times = compute_lap_start_times(durations)

    # 4-6. Second pass: build every output row, in the same order as the input.
    #      No row is removed, so the output has as many rows as the input.
    processed_rows = [process_row(row, durations, start_times) for row in raw_rows]

    # Write the result and print a short summary, useful to compare with the
    # acceptance checks of docs/01-dataset.md (Section 5.5).
    write_rows(args.output, processed_rows)

    print(f"Read {len(raw_rows)} rows from {args.input}")
    print(f"Wrote {len(processed_rows)} rows ({len(durations)} laps) to {args.output}")
    print(f"Race time: {processed_rows[0]['RaceTime']} s -> {processed_rows[-1]['RaceTime']} s")


if __name__ == "__main__":
    main()
