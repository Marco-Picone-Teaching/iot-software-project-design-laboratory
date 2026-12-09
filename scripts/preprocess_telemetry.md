# Preprocessing – Logic And Algorithms

[↑ Scripts](README.md)

How the preprocessing works, step by step. How to run `preprocess_telemetry.py` is in the [README](README.md#1-preprocessing-preprocess_telemetrypy); the rules it applies are those of [docs/01-dataset.md, Section 5](../docs/01-dataset.md#5-preprocessing).

The problem is split into a few steps (Section 3); every step is then refined into its own algorithm (Sections 4–8). In the flowcharts, a rhombus is a question: a decision, or the check that tells whether a repetition goes on. An arrow that goes back to a rhombus means "repeat".

## 1. The Problem

The raw TracingInsights file has one row per telemetry sample, but its time **restarts from zero at every lap**. The emulated device needs one clock that keeps increasing from the start to the end of the race. The preprocessing has to:

- rebuild that clock, the **race time**, from the time in the lap and the duration of the previous laps;
- clean the values (rounding, limits, types);
- keep only the 14 columns of the processed dataset.

No sample is removed: the output has as many rows as the input (36,453), in the same order.

## 2. Input And Output

| | File | Rows | Columns |
|---|---|---|---|
| Input | `dataset/2026_antonelli_italian_gp_telemetry.csv` | 36,453 | 21 |
| Output | `dataset/telemetry_processed.csv` | 36,453 | 14 |

What happens to every column:

| Column of the output | Comes from | How |
|---|---|---|
| `RaceTime` | `Time`, `LapNumber` | Rebuilt: start of the lap + time in the lap (Section 7) |
| `LapNumber` | `LapNumber` | Converted to an integer |
| `LapStartTime` | `Time`, `LapNumber` | Rebuilt: sum of the durations of the previous laps (Section 6) |
| `LapElapsedTime` | `Time` | Text converted into seconds (Section 4) |
| `LapDuration` | `Time`, `LapNumber` | Rebuilt: largest time in the lap (Section 5) |
| `RPM` | `RPM` | Rounded to an integer |
| `Speed` | `Speed` | Rounded to 1 decimal |
| `nGear` | `nGear` | Converted to an integer |
| `Throttle` | `Throttle` | Limited to 0–100, rounded to 1 decimal |
| `Brake` | `Brake` | Text `True` / `False` → `1` / `0` |
| `RelativeDistance` | `RelativeDistance` | Limited to 0–1, rounded to 4 decimals |
| `X`, `Y`, `Z` | `X`, `Y`, `Z` | Rounded to 1 decimal (unit unchanged: 1/10 m) |

The other input columns (the unnamed index, `DRS`, `Distance`, `DriverAhead`, `DistanceToDriverAhead`, `AccelerationX/Y/Z`, `Driver`, `Lap`) are not needed and are dropped.

## 3. The Steps

```mermaid
flowchart TD
    A([Start]) --> B["Read all the raw samples"]
    B --> C["Find the duration of every lap<br/>(Section 5)"]
    C --> D["Find when every lap starts<br/>(Section 6)"]
    D --> E{"Another raw sample<br/>to process?"}
    E -- yes --> F["Build the processed sample<br/>(Section 7)"]
    F --> E
    E -- no --> G["Save the processed samples,<br/>in the same order"]
    G --> H["Report how many samples, how many laps<br/>and the first and last race time"]
    H --> I([End])
```

**Why the samples are read twice.** The race time of a sample of lap N needs the start of lap N, that is the sum of the durations of laps 1…N−1. The duration of a lap is known only after its **last** sample has been seen. So a first reading of all the samples finds the durations of the laps (Sections 5 and 6); only then a second reading can compute the race time of every sample (Section 7). The file is small (about 8 MB), so all the samples can be kept in memory.

## 4. Converting The Time In The Lap Into Seconds

The raw time is a text such as `0 days 00:01:35.628000`. Its format is always the same, so the conversion is a fixed sequence of steps, with no decision and no repetition.

```mermaid
flowchart TD
    A(["Text of the time<br/>'0 days 00:01:35.628000'"]) --> B["Separate the days<br/>from the clock part"]
    B --> C["Separate hours, minutes and seconds<br/>in the clock part"]
    C --> D["Turn every part into seconds and add them up<br/>days × 86400 + hours × 3600 + minutes × 60 + seconds"]
    D --> E(["95.628 s"])
```

The seconds keep their decimal part (milliseconds).

## 5. Finding The Duration Of Every Lap

The duration of a lap is the time in the lap of its **last** sample, that is the **largest** time in the lap among its samples. One look at all the samples is enough to find the largest value of every lap.

```mermaid
flowchart TD
    A([Start]) --> B["Start with no lap known"]
    B --> C{"Another sample?"}
    C -- yes --> D["Take its lap and its time in the lap<br/>(Section 4)"]
    D --> E{"Is this lap<br/>already known?"}
    E -- no --> F["Record this time<br/>as the duration of the lap"]
    E -- yes --> G{"Is this time larger than<br/>the duration recorded so far?"}
    G -- yes --> F
    G -- no --> C
    F --> C
    C -- no --> H(["Duration of every lap<br/>lap 1: 95.628 s, lap 2: 87.011 s, lap 3: 146.043 s, ..."])
```

Looking for the largest value, instead of taking "the last sample of the lap", gives the right result whatever the order of the samples.

## 6. Finding When Every Lap Starts

A lap starts exactly when the previous one ends: lap 1 starts at 0, every other lap at the start of the previous lap plus its duration. It is a **running sum**, and the laps must be taken in increasing order, because the start of a lap depends on the lap before it.

```mermaid
flowchart TD
    A([Start]) --> B["Put the laps in increasing order"]
    B --> C["The next start is 0<br/>(the race starts with lap 1)"]
    C --> D{"Another lap?"}
    D -- yes --> E["Record the next start<br/>as the start of this lap"]
    E --> F["Add the duration of this lap<br/>to the next start"]
    F --> D
    D -- no --> G(["Start of every lap"])
```

The first repetitions, with the real data:

| Lap | Start of the lap | Next start, after adding the duration |
|---|---|---|
| 1 | 0.000 | 0.000 + 95.628 = 95.628 |
| 2 | 95.628 | 95.628 + 87.011 = 182.639 |
| 3 | 182.639 | 182.639 + 146.043 = 328.682 |
| … | … | … |

## 7. Building One Processed Sample

Every raw sample becomes one processed sample: first the times are computed, then the other values are cleaned.

```mermaid
flowchart TD
    A(["Raw sample"]) --> B["Convert its time in the lap into seconds<br/>(Section 4)"]
    B --> C["Look up the start and the duration of its lap<br/>(Sections 5 and 6)"]
    C --> D["Race time = start of the lap + time in the lap"]
    D --> E["Round the times to the millisecond"]
    E --> F["Round RPM, speed and position;<br/>turn lap and gear into integers"]
    F --> G["Keep the throttle within 0–100 %<br/>(Section 8)"]
    G --> H["Keep the position in the lap within 0–1<br/>(Section 8)"]
    H --> I{"Is the brake applied?"}
    I -- yes --> J["Brake = 1"]
    I -- no --> K["Brake = 0"]
    J --> L(["Processed sample<br/>with the 14 columns, in order"])
    K --> L
```

Example: a sample of lap 2, taken 0.064 s after the start of the lap, has race time 95.628 + 0.064 = 95.692 s.

The times are rounded only at the end, after the sum, so that the rounding errors do not add up from one lap to the next.

## 8. Keeping A Value Within Its Limits

Some raw values are slightly out of their range: 24 samples have the throttle above 100 %, 52 samples have the position in the lap slightly below 0. A value out of range is replaced by the nearest limit.

```mermaid
flowchart TD
    A(["Value, lowest and highest allowed"]) --> B{"Is the value below<br/>the lowest?"}
    B -- yes --> C(["Use the lowest"])
    B -- no --> D{"Is the value above<br/>the highest?"}
    D -- yes --> E(["Use the highest"])
    D -- no --> F(["Keep the value"])
```

The rules are those of [docs/01-dataset.md, Section 5.4](../docs/01-dataset.md#54-other-processing-rules).

## 9. Two Samples At The Same Instant

At every lap change the input has two samples taken at the same instant: the last one of lap N (time in the lap = duration of lap N) and the first one of lap N+1 (time in the lap = 0). Both are kept, so in the output they have the same race time:

| RaceTime | LapNumber | LapElapsedTime |
|---|---|---|
| 95.628 | 1 | 95.628 |
| 95.628 | 2 | 0.0 |

The preprocessing removes nothing: deciding how to treat them is part of the design of the system (see the note in [docs/01-dataset.md, Section 5.3](../docs/01-dataset.md#53-rebuilding-the-race-time)).

## 10. Result And Cost

The report at the end can be compared with the acceptance checks of [docs/01-dataset.md, Section 5.5](../docs/01-dataset.md#55-acceptance-checks):

```
Read 36453 rows from .../dataset/2026_antonelli_italian_gp_telemetry.csv
Wrote 36453 rows (53 laps) to .../dataset/telemetry_processed.csv
Race time: 0.0 s -> 4874.978 s
```

| Repetition | How many times |
|---|---|
| Reading the samples | 36,453, once per sample |
| Finding the durations (Section 5) | 36,453, once per sample |
| Finding the starts (Section 6) | 53, once per lap |
| Building the processed samples (Section 7) | 36,453, once per sample |
| Saving the samples | 36,453, once per sample |

The repetitions come one after the other, never one inside another: the time grows linearly with the number of samples.

## 11. Where The Steps Are In The Code

| Step | Function of `preprocess_telemetry.py` |
|---|---|
| Read all the raw samples | `read_rows` |
| Convert the time in the lap into seconds (Section 4) | `parse_time` |
| Find the duration of every lap (Section 5) | `compute_lap_durations` |
| Find when every lap starts (Section 6) | `compute_lap_start_times` |
| Build one processed sample (Section 7) | `process_row` |
| Keep a value within its limits (Section 8) | `clip` |
| Save the processed samples | `write_rows` |
| The steps in order (Section 3) | `main` |

Only the Python standard library is used (`argparse`, `csv`, `pathlib`).

---

[↑ Scripts](README.md)
