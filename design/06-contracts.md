# 06 - Contracts

[← 05 - Data Model](05-data-model.md) · [↑ F1 Telemetry](../README.md) · [07 - Software Design →](07-software-design.md)

A **contract** fixes one exchange between two components of [ARCH.2](04-architecture.md#2-components) exactly: where it goes (topic, endpoint), what it contains, which values are valid, and what happens when they are not. Both sides are written against the contract, so they can be developed and checked separately. [FS](../docs/02-functional-specifications.md) says what the exchanges must carry, and leaves their form to the design ([FS.8](../docs/02-functional-specifications.md#8-left-to-the-design)): the contracts fix it, within CON-03, CON-04, CON-05 and the decisions of the ADRs, mainly [ADR-0008](adr/ADR-0008.md) (topics and QoS), [ADR-0009](adr/ADR-0009.md) (SenML blocks) and [ADR-0010](adr/ADR-0010.md) (SenML or CSV). The structure of the events and the resources of the HTTP API, which need no ADR ([ADRD.13](03-adr-definition.md#13-structure-of-the-events), [ADRD.14](03-adr-definition.md#14-resources-of-the-http-api)), are fixed here.

The document has four parts:

1. [Encoding Of The Data](#1-encoding-of-the-data): how the entities of the [data model](05-data-model.md) are written in a message;
2. [MQTT](#2-mqtt): contracts C-01, C-02;
3. [HTTP API](#3-http-api): contracts C-03, C-04, C-05, C-06, C-07;
4. [User Interface](#4-user-interface): contract C-08.

The examples use the real data of the dataset and a race start time of `1796652000.0`.

## 1. Encoding Of The Data

### 1.1 Sample (SenML)

A sample is written as a **block of 11 consecutive SenML records**, in this order ([ADR-0009](adr/ADR-0009.md)), with the units suggested by [FS.3.2](../docs/02-functional-specifications.md#32-suggested-units). The first record of the block carries the base time `bt`, the absolute time of the sample; no record has `t`, so all the records of the block hold at the time `bt`.

| # | `n` | `u` | Value field | From the processed CSV | Rounding |
|---|---|---|---|---|---|
| 1 | `raceTime` | `s` | `v` | `RaceTime` | 3 decimals |
| 2 | `speed` | `m/s` | `v` | `Speed / 3.6` | 3 decimals |
| 3 | `rpm` | `1/min` | `v` | `RPM` | integer |
| 4 | `gear` | – | `v` | `nGear` | integer |
| 5 | `throttle` | `/` | `v` | `Throttle / 100` | 3 decimals |
| 6 | `brake` | – | `vb` | `Brake` = 1 → `true` | – |
| 7 | `lap` | – | `v` | `LapNumber` | integer |
| 8 | `relDistance` | `/` | `v` | `RelativeDistance` | 4 decimals |
| 9 | `x` | `m` | `v` | `X / 10` | 2 decimals |
| 10 | `y` | `m` | `v` | `Y / 10` | 2 decimals |
| 11 | `z` | `m` | `v` | `Z / 10` | 2 decimals |

`u` is omitted where the table has `–`. The first record also has `bt` = race start + `RaceTime`, a Unix time in seconds rounded to the millisecond. The race start is therefore `bt − raceTime`, rounded to the millisecond ([ADR-0005](adr/ADR-0005.md)).

### 1.2 Telemetry Pack (SenML)

A telemetry pack is a JSON array with the blocks of the samples of one window, in order of `RaceTime` (two samples with the same `RaceTime` in the order of the dataset). The **first** record of the pack also has the base name `bn` = `{driverId}:`, e.g. `ANT:`, which holds for the whole pack.

A valid telemetry pack:

- is a non-empty JSON array of objects, with a number of records multiple of 11;
- has `bn` in the first record and nowhere else;
- has `bt`, a number ≥ 2^28, in the first record of every block (records 1, 12, 23, …) and nowhere else;
- has no `t` in any record;
- has, in every block, the names, units and value fields of [CTR.1.1](#11-sample-senml), in that order, with `raceTime` ≥ 0;
- has the same race start, `bt − raceTime`, in every block: a pack belongs to one race.

### 1.3 Aggregate (SenML)

An aggregate is written as a **block of 6 consecutive SenML records**, like a sample ([ADR-0009](adr/ADR-0009.md)): the first record carries `bt` = race start + race time of the aggregate ([ADR-0004](adr/ADR-0004.md)), rounded to the millisecond, and no record has `t`.

| # | `n` | `u` | Value field | Meaning | Rounding |
|---|---|---|---|---|---|
| 1 | `raceTime` | `s` | `v` | Race time of the aggregate | 3 decimals |
| 2 | `avgSpeed` | `m/s` | `v` | Mean speed | 3 decimals |
| 3 | `avgRpm` | `1/min` | `v` | Mean RPM | integer |
| 4 | `avgThrottle` | `/` | `v` | Mean throttle | 3 decimals |
| 5 | `brakeRatio` | `/` | `v` | Fraction of the instants with the brake applied | 3 decimals |
| 6 | `gear` | – | `v` | Most frequent gear | integer |

A pack of aggregates has the base name `bn` (`{driverId}:`) in its first record, as a telemetry pack, and one block per aggregate, oldest first. A pack with no aggregates is the empty array `[]`.

### 1.4 Event (JSON)

An object with `type`, `driverId`, `raceTime` and `data`: the information of [FS.4](../docs/02-functional-specifications.md#4-events), with the race start time of the start of the race ([ADR-0005](adr/ADR-0005.md)) and the car number. The fields of `data` depend on `type`:

| `type` | Fields of `data` |
|---|---|
| `SESSION_STARTED` | `raceStartTime` (number, Unix time, ≥ 2^28), `carNumber` (integer) |
| `LAP_COMPLETED` | `lapNumber` (integer ≥ 1), `lapTime` (number > 0) |
| `SESSION_ENDED` | `completedLaps` (integer ≥ 0) |

`raceTime` is the `RaceTime` at which the event occurred, a number ≥ 0, with 3 decimals. `raceStartTime` is the same race start time carried by the telemetry of the race. Other fields are ignored.

### 1.5 Times For People

| Value | Format | Rule | Example |
|---|---|---|---|
| Lap time | `m:ss.sss` | Rounded to the millisecond; minutes without leading zero | `85.828` → `"1:25.828"` |
| Race time | `h:mm:ss.sss` | Rounded to the millisecond; hours without leading zero | `1549.819` → `"0:25:49.819"` |

### 1.6 Lap (JSON)

```json
{ "lapNumber": 14, "status": "completed", "startTime": 1425.843, "lapTime": 85.828, "lapTimeFormatted": "1:25.828" }
```

| Field | Type | Meaning |
|---|---|---|
| `lapNumber` | integer | Lap number |
| `status` | string | `completed` or `in_progress` |
| `startTime` | number or `null` | Race time of the start of the lap; `null` if not known ([DM.1.2](05-data-model.md#12-data-dictionary)) |
| `lapTime`, `lapTimeFormatted` | number and string, or `null` | Lap time; `null` while in progress |

A **lap summary**, used for the last and the best lap, has only `lapNumber`, `lapTime`, `lapTimeFormatted`.

### 1.7 Race (JSON)

| Field | Type | Meaning |
|---|---|---|
| `driver` | string | Driver identifier |
| `carNumber` | integer | From the settings ([ADR-0007](adr/ADR-0007.md)) |
| `status` | string | `not_started`, `running`, `finished` |
| `raceTime`, `raceTimeFormatted` | number and string | Latest race time known; `0.0` before the start |
| `currentLap` | integer or `null` | Lap of the latest aggregate |
| `completedLaps` | integer | Number of completed laps |
| `lastLap`, `bestLap` | lap summary or `null` | [DM.1.2](05-data-model.md#12-data-dictionary) |
| `latestTelemetry` | pack of aggregates or `null` | The latest aggregate, as a pack of one aggregate ([CTR.1.3](#13-aggregate-senml)) |

### 1.8 Error (JSON)

```json
{ "error": "unknown driver: HAM" }
```

### 1.9 Telemetry Of A Lap (CSV)

The samples of a lap in CSV have the structure of the processed dataset ([DS.5.2](../docs/01-dataset.md#52-expected-output)): `,` as separator, `.` as decimal separator, lines ended by CRLF (`\r\n`, as RFC 4180 and the processed dataset), the header on the first line, one line per sample, in order of `RaceTime`, and exactly the columns of DS.5.2, in the same order, with the same units and decimals. The values of the samples are converted back from the units of [CTR.1.1](#11-sample-senml): `speed × 3.6` (km/h, 1 decimal), `throttle × 100` (%, 1 decimal), `brake` → `1` or `0`, `x`, `y`, `z` `× 10` (1/10 m, 1 decimal).

The three lap columns are not in the telemetry: they come from the lap as the collector knows it, as in [CTR.1.6](#16-lap-json) ([OQ.15](01-open-questions-and-answers.md#15-telemetry-of-a-lap-in-csv)). Only a completed lap is returned (C-06), so the three values are always known:

| Column | Value |
|---|---|
| `LapStartTime` | `startTime` of the lap |
| `LapElapsedTime` | `RaceTime − LapStartTime`, 3 decimals |
| `LapDuration` | `lapTime` of the lap |

A lap without samples is the header alone. For a completed lap whose messages all arrived, the CSV is identical to the rows of the lap in the processed dataset.

## 2. MQTT

### 2.1 Rules

| Rule | Value |
|---|---|
| Topics | `{prefix}/drivers/{driverId}/telemetry`, `{prefix}/drivers/{driverId}/events`; the prefix is a setting, `f1` by default ([ADR-0008](adr/ADR-0008.md)) |
| Subscriptions of the collector | `{prefix}/drivers/+/telemetry` (QoS 0), `{prefix}/drivers/+/events` (QoS 1) |
| Retained | Never |
| Client identifiers | `f1-device-{driverId}`, `f1-data-collector` ([ADR-0008](adr/ADR-0008.md)) |
| Payload | UTF-8 JSON text |
| Wrong message | Discarded and logged by the collector; nothing changes (FR-13) |
| Unknown driver | A driver of the topic not in the settings: the message is discarded and logged |

### 2.2 Exchanges

| Contract | From → To | Topic | QoS | When |
|---|---|---|---|---|
| C-01 Telemetry | Device → Collector | `f1/drivers/{driverId}/telemetry` | 0 | Every second of race time, when the window has samples ([ADR-0001](adr/ADR-0001.md)) |
| C-02 Event | Device → Collector | `f1/drivers/{driverId}/events` | 1 | Start of the race, every completed lap, end of the race |

### 2.3 C-01 - Telemetry

**Payload:** a telemetry pack ([CTR.1.2](#12-telemetry-pack-senml)). Example: the window `[1549, 1550)`, which has 6 samples (only the first and the last are shown):

```json
[
  { "bn": "ANT:", "bt": 1796653549.227, "n": "raceTime", "u": "s", "v": 1549.227 },
  { "n": "speed", "u": "m/s", "v": 59.5 },
  { "n": "rpm", "u": "1/min", "v": 10829 },
  { "n": "gear", "v": 5 },
  { "n": "throttle", "u": "/", "v": 1.0 },
  { "n": "brake", "vb": false },
  { "n": "lap", "v": 15 },
  { "n": "relDistance", "u": "/", "v": 0.4085 },
  { "n": "x", "u": "m", "v": 903.8 },
  { "n": "y", "u": "m", "v": 1560.8 },
  { "n": "z", "u": "m", "v": 195.0 },
  …
  { "bt": 1796653549.819, "n": "raceTime", "u": "s", "v": 1549.819 },
  { "n": "speed", "u": "m/s", "v": 61.389 },
  { "n": "rpm", "u": "1/min", "v": 11057 },
  { "n": "gear", "v": 5 },
  { "n": "throttle", "u": "/", "v": 1.0 },
  { "n": "brake", "vb": false },
  { "n": "lap", "v": 15 },
  { "n": "relDistance", "u": "/", "v": 0.4147 },
  { "n": "x", "u": "m", "v": 945.83 },
  { "n": "y", "u": "m", "v": 1575.21 },
  { "n": "z", "u": "m", "v": 195.0 }
]
```

At a lap change the pack has two blocks with the same `bt`: the end of the old lap and the start of the new one, told apart by `lap` ([ADR-0003](adr/ADR-0003.md)).

**Receiver:** the collector checks the pack (CTR.1.2) and that `bn` is the driver of the topic; then it applies the pack to the race of its race start, `bt − raceTime` ([ADR-0005](adr/ADR-0005.md)), and computes one aggregate ([ADR-0002](adr/ADR-0002.md), [ADR-0003](adr/ADR-0003.md), [ADR-0004](adr/ADR-0004.md)). For the example: `raceTime` = 1549.819, lap 15, `avgSpeed` 60.454, `avgRpm` 10962, `avgThrottle` 1.0, `brakeRatio` 0.0, `gear` 5.

### 2.4 C-02 - Event

**Payload:** an event ([CTR.1.4](#14-event-json)), e.g.:

```json
{ "type": "SESSION_STARTED", "driverId": "ANT", "raceTime": 0.0, "data": { "raceStartTime": 1796652000.0, "carNumber": 12 } }
{ "type": "LAP_COMPLETED", "driverId": "ANT", "raceTime": 1511.671, "data": { "lapNumber": 14, "lapTime": 85.828 } }
{ "type": "SESSION_ENDED", "driverId": "ANT", "raceTime": 4874.978, "data": { "completedLaps": 53 } }
```

**Receiver:** the collector checks the event and that `driverId` is the driver of the topic, then applies it as a fact ([ADR-0006](adr/ADR-0006.md)):

| `type` | Effect on the race of the driver |
|---|---|
| `SESSION_STARTED` | Race of `raceStartTime` ([ADR-0005](adr/ADR-0005.md)); status `running`; `raceTime` updated |
| `LAP_COMPLETED` | If there is a current race and lap `lapNumber` is not completed: it becomes completed with `lapTime` and `startTime` = `raceTime - lapTime`; `raceTime` updated. Otherwise nothing |
| `SESSION_ENDED` | If there is a current race: status `finished`; `raceTime` updated. Otherwise nothing |

"`raceTime` updated" means: it becomes the larger of the current value and the one of the message.

## 3. HTTP API

### 3.1 Rules

| Rule | Value |
|---|---|
| Address | `http://{host}:{port}`, from the settings; port `7070` by default |
| Methods | `GET` only; any other method gives `405` |
| Content type | `application/json`; for C-06, `application/senml+json` or `text/csv; charset=utf-8`, chosen with the header `Accept` of the request ([ADR-0010](adr/ADR-0010.md)); `application/senml+json` for C-07 |
| `driverId` | Exactly as in the settings, case-sensitive: `ant` is not `ANT` |
| `lapNumber` | A positive integer |
| Resources | The race of a driver (F1), its laps (F2), one lap (F3), the telemetry of one lap (F4), the stats of one lap (F5) of [FS.6](../docs/02-functional-specifications.md#6-http-api), the laps nested under the driver ([ADRD.14](03-adr-definition.md#14-resources-of-the-http-api)) |
| Errors | `404` with an error ([CTR.1.8](#18-error-json)) for an unknown driver, a lap not in the list of the laps (C-04), the telemetry or the stats of the lap in progress (C-06, C-07), or any other unknown address ([OQ.12](01-open-questions-and-answers.md#12-errors-of-the-http-api)); `406` with an error for C-06 when the client accepts neither SenML nor CSV |

### 3.2 Exchanges

| Contract | Method and path | Success | Errors |
|---|---|---|---|
| C-03 Race | `GET /drivers/{driverId}/race` | `200` race | `404` driver |
| C-04 Laps | `GET /drivers/{driverId}/laps` | `200` array of laps | `404` driver |
| C-05 Lap | `GET /drivers/{driverId}/laps/{lapNumber}` | `200` lap | `404` driver, lap |
| C-06 Lap Telemetry | `GET /drivers/{driverId}/laps/{lapNumber}/telemetry` | `200` telemetry pack or CSV | `404` driver, lap, lap in progress; `406` format |
| C-07 Lap Stats | `GET /drivers/{driverId}/laps/{lapNumber}/stats` | `200` pack of aggregates | `404` driver, lap, lap in progress |

### 3.3 C-03 - Race

`GET /drivers/ANT/race` → `200`:

```json
{
  "driver": "ANT",
  "carNumber": 12,
  "status": "running",
  "raceTime": 1549.819,
  "raceTimeFormatted": "0:25:49.819",
  "currentLap": 15,
  "completedLaps": 14,
  "lastLap": { "lapNumber": 14, "lapTime": 85.828, "lapTimeFormatted": "1:25.828" },
  "bestLap": { "lapNumber": 13, "lapTime": 85.469, "lapTimeFormatted": "1:25.469" },
  "latestTelemetry": [
    { "bn": "ANT:", "bt": 1796653549.819, "n": "raceTime", "u": "s", "v": 1549.819 },
    { "n": "avgSpeed", "u": "m/s", "v": 60.454 },
    { "n": "avgRpm", "u": "1/min", "v": 10962 },
    { "n": "avgThrottle", "u": "/", "v": 1.0 },
    { "n": "brakeRatio", "u": "/", "v": 0.0 },
    { "n": "gear", "v": 5 }
  ]
}
```

Before the start: `status` `not_started`, `raceTime` `0.0`, `currentLap` `null`, `completedLaps` `0`, `lastLap`, `bestLap` and `latestTelemetry` `null`.

### 3.4 C-04 - Laps

`GET /drivers/ANT/laps` → `200`: the laps of the race in order of `lapNumber`: the completed laps, then the lap in progress, if any ([DM.1.2](05-data-model.md#12-data-dictionary)). An empty array before the first lap is known.

```json
[
  { "lapNumber": 1, "status": "completed", "startTime": 0.0, "lapTime": 95.628, "lapTimeFormatted": "1:35.628" },
  { "lapNumber": 2, "status": "completed", "startTime": 95.628, "lapTime": 87.011, "lapTimeFormatted": "1:27.011" },
  …
  { "lapNumber": 15, "status": "in_progress", "startTime": 1511.671, "lapTime": null, "lapTimeFormatted": null }
]
```

### 3.5 C-05 - Lap

`GET /drivers/ANT/laps/14` → `200`: the lap with that number in the list of C-04.

```json
{ "lapNumber": 14, "status": "completed", "startTime": 1425.843, "lapTime": 85.828, "lapTimeFormatted": "1:25.828" }
```

`GET /drivers/ANT/laps/60` → `404`: `{ "error": "lap 60 not found for driver ANT" }`.

### 3.6 C-06 - Lap Telemetry

All the samples of a **completed** lap received by the collector, in order of `RaceTime`, in the format asked with `Accept` ([ADR-0010](adr/ADR-0010.md)). The samples of a lap are those with that `lap`: the two samples of a lap change go one to each lap.

| `Accept` of the request | Response |
|---|---|
| none, `*/*`, `application/senml+json` | `200`, `application/senml+json`: one telemetry pack ([CTR.1.2](#12-telemetry-pack-senml)) with the samples of the lap; `[]` if the lap has none |
| `text/csv`, `text/*` | `200`, `text/csv; charset=utf-8`: the CSV of [CTR.1.9](#19-telemetry-of-a-lap-csv) |
| both, with the same preference | `200`, SenML |
| neither, e.g. `application/json` | `406`, `{ "error": "the telemetry of a lap is available only as application/senml+json or text/csv" }` |

`GET /drivers/ANT/laps/14/telemetry` → `200`, `application/senml+json`: 641 samples, of which the first two are:

```json
[
  { "bn": "ANT:", "bt": 1796653425.843, "n": "raceTime", "u": "s", "v": 1425.843 },
  { "n": "speed", "u": "m/s", "v": 87.694 },
  { "n": "rpm", "u": "1/min", "v": 10891 },
  { "n": "gear", "v": 8 },
  { "n": "throttle", "u": "/", "v": 1.0 },
  { "n": "brake", "vb": false },
  { "n": "lap", "v": 14 },
  { "n": "relDistance", "u": "/", "v": 0.0 },
  { "n": "x", "u": "m", "v": -137.64 },
  { "n": "y", "u": "m", "v": -70.44 },
  { "n": "z", "u": "m", "v": 187.12 },
  { "bt": 1796653425.939, "n": "raceTime", "u": "s", "v": 1425.939 },
  { "n": "speed", "u": "m/s", "v": 87.778 },
  …
]
```

`GET /drivers/ANT/laps/14/telemetry` with `Accept: text/csv` → `200`, `text/csv; charset=utf-8`: the 641 rows of lap 14 of the processed dataset (the first two and the last are shown):

```text
RaceTime,LapNumber,LapStartTime,LapElapsedTime,LapDuration,RPM,Speed,nGear,Throttle,Brake,RelativeDistance,X,Y,Z
1425.843,14,1425.843,0.0,85.828,10891,315.7,8,100.0,0,0.0,-1376.4,-704.4,1871.2
1425.939,14,1425.843,0.096,85.828,10900,316.0,8,100.0,0,0.0015,-1370.0,-631.7,1871.5
…
1511.671,14,1425.843,85.828,85.828,10704,310.7,8,100.0,0,0.999,-1379.8,-746.7,1871.2
```

During lap 15, the lap is in progress: `GET /drivers/ANT/laps/15/telemetry` → `404`: `{ "error": "telemetry of lap 15 not available for driver ANT: the lap is in progress" }`. The format is checked first: a request that accepts neither format gets `406` also for a lap in progress.

### 3.7 C-07 - Lap Stats

`GET /drivers/ANT/laps/15/stats` → `200`, `application/senml+json`: one pack with the aggregates of the completed lap ([CTR.1.3](#13-aggregate-senml), [ADR-0002](adr/ADR-0002.md)), oldest first; `[]` if the lap has none. After a full replay, lap 15 has 86 aggregates. During lap 15 the same request gives `404`: `{ "error": "stats of lap 15 not available for driver ANT: the lap is in progress" }`.

```json
[
  { "bn": "ANT:", "bt": 1796653511.979, "n": "raceTime", "u": "s", "v": 1511.979 },
  { "n": "avgSpeed", "u": "m/s", "v": 86.208 },
  { "n": "avgRpm", "u": "1/min", "v": 10696 },
  { "n": "avgThrottle", "u": "/", "v": 1.0 },
  { "n": "brakeRatio", "u": "/", "v": 0.0 },
  { "n": "gear", "v": 8 },
  { "bt": 1796653512.928, "n": "raceTime", "u": "s", "v": 1512.928 },
  …
]
```

The first aggregate of lap 15 is the one of the window `[1511, 1512)`, which also contains the end of lap 14: its latest sample is in lap 15 ([ADR-0002](adr/ADR-0002.md)).

## 4. User Interface

### 4.1 C-08 - Input Of The User Interface

The User Interface reads one file, given when it is started together with its kind, `race` or `lap`; it has no other input (CON-08). The exchange is between the file and the program: whoever wrote the file, the preprocessor or an HTTP client, is not known to it.

| Item | Value |
|---|---|
| File | CSV with the structure of the processed dataset: header, columns, order, units of [DS.5.2](../docs/01-dataset.md#52-expected-output); `,` as separator, `.` as decimal separator, UTF-8 |
| Accepted files | Kind `race`: the processed dataset, or any part of it with the header. Kind `lap`: the telemetry of a completed lap in CSV ([CTR.1.9](#19-telemetry-of-a-lap-csv), C-06), or any file with the header and the rows of one lap |
| Rows | In order of `RaceTime`, as in the two files above; the binary search of the animation relies on it ([ADR-0011](adr/ADR-0011.md)) |
| Columns used | `RaceTime`, `LapNumber`, `LapElapsedTime`, `Speed`, `Throttle`, `Brake`, `X`, `Y`, `Z`; the others are checked in the header and not read |
| Laps | Kind `race`: all the laps of the file, or the laps chosen by the viewer (FR-24); a lap not in the file gives no samples. Kind `lap`: the whole file, no choice |

| Case | Result |
|---|---|
| The file does not exist or cannot be read | Message `cannot read <file>: <reason>`, exit code `1`, nothing drawn |
| The header is not exactly the 14 columns of DS.5.2 | Message `<file> does not have the columns of the processed dataset (DS.5.2): <columns found>`, exit code `1` |
| A value used is not a number | Message `line <n>: <column> is not a number: <value>`, exit code `1` |
| No sample of the chosen laps | Message `<file> has no samples of <laps>`, exit code `1` |
| Kind `lap`, but more than one lap in the file | Message `<file> has laps <first>-<last>: a file of type lap must contain one lap; use -t race`, exit code `1` |

Example: the CSV of lap 14 saved with `curl -H 'Accept: text/csv' localhost:7070/drivers/ANT/laps/14/telemetry -o lap_14.csv` (C-06), read as kind `lap`, gives the same 641 samples, and the same picture, as lap 14 chosen from the processed dataset.

---

[← 05 - Data Model](05-data-model.md) · [↑ F1 Telemetry](../README.md) · [07 - Software Design →](07-software-design.md)
