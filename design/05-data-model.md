# 05 - Data Model

[← 04 - Architecture](04-architecture.md) · [↑ F1 Telemetry](../README.md) · [06 - Contracts →](06-contracts.md)

Which data exist in the system, what they mean, who creates them, where they are kept and for how long. The data model does not say how the data are encoded in a message, nor which classes hold them: it is the common ground on which both are built.

## 1. Entities

### 1.1 Entities And Relations

```mermaid
erDiagram
    DRIVER ||--o| RACE : "runs (current race)"
    DRIVER ||--o{ SAMPLE : "has in its dataset"
    RACE ||--o{ LAP : contains
    RACE ||--o{ SAMPLE : "keeps (received)"
    LAP ||--o{ SAMPLE : "groups (lap of the sample)"
    RACE ||--o{ AGGREGATE : contains
    LAP ||--o{ AGGREGATE : "groups, its stats (ADR-0002)"
    RACE ||--o{ EVENT : "is described by"
```

- A **driver** is known in advance, from the settings ([ADR-0007](adr/ADR-0007.md)). It has at most one **current race** in the collector: a new race replaces it (FR-12).
- A **sample** is one row of the processed dataset of a driver: it exists in the device, travels in the telemetry messages, and is kept by the collector in the race that received it, in the lap of its `lap` ([OQ.15](01-open-questions-and-answers.md#15-telemetry-of-a-lap-in-csv)). The two samples of a lap change go one to each lap.
- An **aggregate** summarizes the samples of one telemetry message; it belongs to one race and to one lap ([ADR-0002](adr/ADR-0002.md)). The aggregates of a lap are its **stats**; the lap of the latest aggregate is the current lap of the race.
- A **lap** of a race is completed (known from `LAP_COMPLETED`) or in progress (the current lap of the race).
- An **event** is a message of the device: it changes the race and is not kept as such.
- A **shown sample** is a row of a CSV file read by the User Interface, with only the values it shows, in the units of the dataset ([ADR-0012](adr/ADR-0012.md)). It is not related to the other entities: the User Interface reads files only (CON-08).

### 1.2 Data Dictionary

Times are in seconds. *Race time* is the time since the race start (`RaceTime` of [DS.5.3](../docs/01-dataset.md#53-rebuilding-the-race-time)); *Unix time* is the absolute time in seconds since 1970-01-01 UTC.

| Entity | Attribute | Type | Unit | Meaning |
|---|---|---|---|---|
| Driver | `driverId` | string | – | Three capital letters, e.g. `ANT`; unique |
| | `carNumber` | integer | – | Car number, e.g. 12 |
| | `dataset` | path | – | Processed dataset of the driver |
| Sample | `raceTime` | number | s (race time) | When the sample was taken; not unique, see [DS.5.3](../docs/01-dataset.md#53-rebuilding-the-race-time) |
| | `lap` | integer | – | Lap of the sample, 1 – 53 |
| | `speed` | number | m/s | Car speed |
| | `rpm` | number | 1/min | Engine speed |
| | `gear` | integer | – | Engaged gear, 0 – 8 |
| | `throttle` | number | ratio 0 – 1 | Throttle pedal |
| | `brake` | boolean | – | Brake applied |
| | `relDistance` | number | ratio 0 – 1 | Position in the lap |
| | `x`, `y`, `z` | number | m | Position on the track |
| Race | `raceStartTime` | number | Unix time | When the replay started; **identity** of the race ([ADR-0005](adr/ADR-0005.md)) |
| | `status` | enumeration | – | `not_started`, `running`, `finished` |
| | `raceTime` | number | s (race time) | Latest race time known: of the latest aggregate or event |
| | `currentLap` | integer or none | – | Lap of the latest aggregate; none before the first aggregate |
| Lap | `lapNumber` | integer | – | 1 – 53; unique in a race |
| | `status` | enumeration | – | `completed`, `in_progress` |
| | `startTime` | number or none | s (race time) | When the lap started; none if not known (collector started late) |
| | `lapTime` | number or none | s | Duration of the lap; none while in progress |
| Aggregate | `raceTime` | number | s (race time) | Race time of the latest instant of the window ([OQ.5](01-open-questions-and-answers.md#5-computation-of-the-aggregates)) |
| | `lap` | integer | – | Lap of the aggregate ([ADR-0002](adr/ADR-0002.md)) |
| | `avgSpeed` | number | m/s | Mean speed ([ADR-0004](adr/ADR-0004.md)) |
| | `avgRpm` | integer | 1/min | Mean RPM |
| | `avgThrottle` | number | ratio 0 – 1 | Mean throttle |
| | `brakeRatio` | number | ratio 0 – 1 | Fraction of the instants with the brake applied |
| | `gear` | integer | – | Most frequent gear, the highest in a tie |
| Event | `type` | enumeration | – | `SESSION_STARTED`, `LAP_COMPLETED`, `SESSION_ENDED` |
| | `driverId` | string | – | Driver of the event |
| | `raceTime` | number | s (race time) | When the event occurred |
| | `raceStartTime`, `carNumber` | number, integer | Unix time, – | Only `SESSION_STARTED` |
| | `lapNumber`, `lapTime` | integer, number | –, s | Only `LAP_COMPLETED` |
| | `completedLaps` | integer | – | Only `SESSION_ENDED` |
| Shown sample | `raceTime` | number | s (race time) | `RaceTime` of the row |
| | `lap` | integer | – | `LapNumber` of the row |
| | `lapTime` | number | s | Time since the start of the lap, `LapElapsedTime` of the row |
| | `x`, `y`, `z` | number | m | Position on the track, from the 1/10 m of the row |
| | `speed` | number | km/h | As in the row |
| | `throttle` | number | % (0 – 100) | As in the row |
| | `brake` | integer | – | 1 = applied, 0 = not applied, as in the row |

Derived values, computed when they are needed and never stored ([ADR-0006](adr/ADR-0006.md)):

| Value | Rule |
|---|---|
| Completed laps of a race | Number of its completed laps |
| Last lap | The completed lap with the highest number |
| Best lap | The completed lap with the lowest lap time; in a tie, the lowest number |
| Lap in progress | The current lap, if the race is `running` and the lap is not completed |
| Start time of the lap in progress | `startTime + lapTime` of the previous lap, if it is completed; otherwise none |
| Start time of a completed lap | `raceTime` of its `LAP_COMPLETED` minus its `lapTime` |

## 2. Ownership And Lifetime

### 2.1 Who Creates And Who Keeps Each Datum

| Datum | Created by | Kept by | For how long |
|---|---|---|---|
| Driver | Operator (configuration file) | Device and collector, read at start-up | Until the program stops |
| Sample | Preprocessor (processed dataset) | Device, all in memory during the replay | Until the device stops |
| Sample (received) | Device, in a telemetry message | Collector, in memory, inside its race and its lap | As its race |
| Race | Collector, from the first message of a new race start time | Collector, in memory | Until a new race of the driver, or the collector stops |
| Lap | Collector, from `LAP_COMPLETED` (completed) or from the current lap (in progress) | Collector, in memory, inside its race | As its race |
| Aggregate | Collector, from each telemetry message | Collector, in memory, inside its race | As its race |
| Event | Device | Nobody: it changes the race and is discarded | – |
| Lap CSV | Collector, on request (F4) | The HTTP client, in a file | As long as the viewer wants |
| Shown sample | User Interface, from a CSV file | User Interface, in memory | Until its window is closed |

### 2.2 Life Of A Race In The Collector

```mermaid
stateDiagram-v2
    [*] --> not_started : collector start (driver in the settings)
    not_started --> running : first message with a race start time
    running --> running : telemetry, LAP_COMPLETED
    running --> finished : SESSION_ENDED
    running --> running : message with a later race start time (new race)
    finished --> running : message with a later race start time (new race)
```

A driver whose race is `not_started` has no laps, no samples and no aggregate. A new race starts with no laps, no samples and no aggregates: the previous one is discarded.

### 2.3 Where The Data Live

| Where | What | Size of a full race (1 driver) |
|---|---|---|
| Raw dataset (CSV) | Input of the preprocessor | 36,453 rows, ~8.4 MB |
| Processed dataset (CSV) | Samples of a driver | 36,453 rows, ~3.1 MB |
| Device memory | All the samples of its driver | 36,453 samples |
| Collector memory | For each driver: its current race, laps, the samples received, the aggregates | 53 laps; 36,453 samples, a few MB; 4,873 aggregates |
| Lap CSV (file of the client) | The samples of one completed lap, as the processed dataset | ~690 rows, ~55 KB (lap 14: 641 rows) |
| User Interface memory | The shown samples of the chosen laps | Up to 36,453 samples (the whole race) |

Nothing is written by the device or by the collector, and the User Interface writes only the pictures it is asked to save: after a restart of the collector its data are lost (OUT-01).

---

[← 04 - Architecture](04-architecture.md) · [↑ F1 Telemetry](../README.md) · [06 - Contracts →](06-contracts.md)
