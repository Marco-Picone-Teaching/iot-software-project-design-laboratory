# 07 - Software Design

[← 06 - Contracts](06-contracts.md) · [↑ F1 Telemetry](../README.md) · [08 - Implementation Plan →](08-implementation-plan.md)

How the code realizes the components of [ARCH.2](04-architecture.md#2-components), the data of [DM](05-data-model.md) and the contracts of [CTR](06-contracts.md): packages, classes, and how the classes work together. The constraints of [REQ.4](02-requirements.md#4-constraints) apply here: Python 3.12, `src/` layout, type hints, plain classes; Paho for MQTT, Flask and Flask-RESTful for HTTP, matplotlib for the User Interface (CON-01, CON-02, CON-08).

The document follows the path of the data: the parts shared by everybody, the preprocessor, the device, the Data Collector & Manager, then the User Interface, which reads what the others write.

In the class diagrams, values (`str`, `float`, enumerations, data classes) are written as **attributes**; the objects that a class works with are drawn as **associations**, with the name of the attribute on the arrow. A filled diamond (◆, composition) means that the other object belongs only to that class and lives as long as it; a plain arrow means that the object is shared, or belongs to someone else.

## 1. Code Structure

### 1.1 Folders

One Python package, `f1_telemetry`, in the `src/` layout, divided by responsibility:

```
src/f1_telemetry/
├── model/        data classes, one for each entity of the data model
├── config/       settings (config.json)
├── dataset/      preprocessing, acceptance checks, loading of the processed dataset
├── codec/        SenML, JSON and CSV encodings, times for people
├── device/       the replay of a driver, independent of the protocol
├── collector/    core of the Data Collector & Manager: aggregates and races
├── mqtt/         MQTT side of the device, MQTT input of the collector
├── http/         HTTP API of the collector: the Flask application and the representations
│   └── resources/  one Flask-RESTful class per resource
├── ui/           User Interface: reading a CSV file, the figure, the animation
└── process/      one entry point for each program
```

**Dependency rule:** `model` imports nothing of the project; `device` and `collector` import `model`, `codec` and `dataset`, never a network library; Paho is used only in `mqtt` and `process`, Flask only in `http`, matplotlib only in `ui`, which imports nothing else of the project ([ADR-0012](adr/ADR-0012.md)). So the replay and the aggregates can be run and checked without a broker ([ADR-0001](adr/ADR-0001.md), [ADR-0004](adr/ADR-0004.md)). `process` is the only package that imports all the others.

### 1.2 From Components to Classes

Each program of [ARCH.2](04-architecture.md#2-components) is a class with a `run()` method in the package `process`, which reads the settings and the command line, builds the other classes and starts them.

| Component | Program | Program class | Main classes | Described in |
|---|---|---|---|---|
| Preprocessor | `preprocess_process` | `PreprocessProcess` | `TelemetryPreprocessor`, `AcceptanceChecker` | [SWD.3](#3-preprocessor) |
| Car Telemetry Device | `device_process` | `DeviceProcess` | `CarTelemetryDevice`, `ProcessedDataset`, `ReplayClock`, `WindowSelector`, `MqttDevicePublisher` | [SWD.4](#4-car-telemetry-device) |
| Data Collector & Manager | `data_collector_process` | `DataCollectorProcess` | `DataCollector`, `DriverRace`, `WindowAggregator`, `MqttCollectorListener`, `CollectorHttpApi` and its resources | [SWD.5](#5-data-collector--manager) |
| User Interface | `ui_process` | `UiProcess` | `RaceCsvReader`, `CarSamples`, `TelemetryFigure`, `CarAnimation` | [SWD.6](#6-user-interface) |
| Configuration file | – | `SystemConfig` | `DriverConfig` | [SWD.2.3](#23-configuration) |

Every program is started from the folder `implementation`, which contains the uv project; the datasets are in the folder `dataset` next to it:

```bash
uv run python -m f1_telemetry.process.preprocess_process
uv run python -m f1_telemetry.process.data_collector_process
uv run python -m f1_telemetry.process.device_process --driver ANT
uv run python -m f1_telemetry.process.ui_process --laps 14 --animate
```

## 2. Shared Parts

### 2.1 Data Classes

The package `model` has one class for each entity of [DM.1](05-data-model.md#1-entities). They are immutable data classes (`@dataclass(frozen=True)`), with the values in the units of the contracts ([CTR.1.1](06-contracts.md#11-sample-senml)): the conversion from the units of the CSV is done once, when the dataset is loaded.

```mermaid
classDiagram
    class TelemetrySample {
        +race_time: float
        +lap: int
        +speed: float
        +rpm: int
        +gear: int
        +throttle: float
        +brake: bool
        +rel_distance: float
        +x: float
        +y: float
        +z: float
    }
    class TelemetryPack {
        +driver_id: str
        +race_start_time: float
        +samples: list~TelemetrySample~
    }
    class DatasetLap {
        +lap_number: int
        +start_time: float
        +duration: float
        +end_time() float
    }
    class WindowAggregate {
        +race_time: float
        +lap: int
        +instants: int
        +avg_speed: float
        +avg_rpm: int
        +avg_throttle: float
        +brake_ratio: float
        +gear: int
    }
    class RaceEvent {
        +type: EventType
        +driver_id: str
        +race_time: float
        +race_start_time: float | None
        +car_number: int | None
        +lap_number: int | None
        +lap_time: float | None
        +completed_laps: int | None
    }
    class Lap {
        +lap_number: int
        +status: LapStatus
        +start_time: float | None
        +lap_time: float | None
    }
    class RaceSnapshot {
        +driver_id: str
        +car_number: int
        +status: RaceStatus
        +race_start_time: float | None
        +race_time: float
        +current_lap: int | None
        +completed_laps: int
        +last_lap: Lap | None
        +best_lap: Lap | None
        +latest_aggregate: WindowAggregate | None
    }
    TelemetryPack *-- "1..*" TelemetrySample : samples
```

| Entity of DM | Class |
|---|---|
| Sample | `TelemetrySample`; the samples of one message are a `TelemetryPack` |
| Lap (in the dataset) | `DatasetLap` |
| Aggregate | `WindowAggregate` |
| Event | `RaceEvent`, with an `EventType` (`SESSION_STARTED`, `LAP_COMPLETED`, `SESSION_ENDED`) |
| Lap (in the collector) | `Lap`, with a `LapStatus` (`completed`, `in_progress`) |
| Race | `RaceSnapshot`, with a `RaceStatus` (`not_started`, `running`, `finished`): a copy of the race, for the HTTP API |
| Driver | `DriverConfig` ([SWD.2.3](#23-configuration)) |

`RaceEvent` keeps the data of all three types of event in optional fields: only those of its type are set. The class methods `session_started`, `lap_completed` and `session_ended` build a valid event of each type.

### 2.2 Codecs

The package `codec` realizes the encodings of [CTR.1](06-contracts.md#1-encoding-of-the-data). A decoder raises `ValueError` with the reason for every invalid input: the class that receives a message logs it and discards it (FR-13).

| Class | Encodes and decodes | Main methods |
|---|---|---|
| `SenmlTelemetryCodec` | The telemetry of one window ([CTR.1.1](06-contracts.md#11-sample-senml), [CTR.1.2](06-contracts.md#12-telemetry-pack-senml)) | `encode(pack)`, `decode(text)` |
| `SenmlAggregateCodec` | The aggregates, as a list of SenML records ready for JSON ([CTR.1.3](06-contracts.md#13-aggregate-senml)) | `records(driver_id, race_start_time, aggregates)` |
| `CsvLapCodec` | The samples of a lap in CSV, with the columns of the processed dataset ([CTR.1.9](06-contracts.md#19-telemetry-of-a-lap-csv)); encoding only | `encode(lap, samples)` |
| `EventJsonCodec` | The events ([CTR.1.4](06-contracts.md#14-event-json)) | `encode(event)`, `decode(text)` |
| `TimeFormatter` | Times for people ([CTR.1.5](06-contracts.md#15-times-for-people)) | `lap_time(seconds)`, `race_time(seconds)` |

`SenmlTelemetryCodec` keeps the 11 records of a sample in one table, `RECORDS` (name, unit, value field), in the order of CTR.1.1: the encoder and the decoder read the same table, so they cannot disagree. The encoder opens every block with `bt` = race start + race time, rounded to the millisecond; the decoder gets the race start back as `bt − raceTime`, rounded to the millisecond. The decoder checks the whole pack before building any sample: the number of records, `bn` only in the first record, `bt` only at the start of every block, no `t`, then name, unit and value of every record, and the same race start in every block. `SenmlAggregateCodec` writes the blocks of the aggregates in the same way (CTR.1.3).

`CsvLapCodec` keeps the 14 columns of DS.5.2 in `COLUMNS` and converts every sample back to the units of the dataset, rounding as the preprocessor does; the lap columns come from the `Lap` given to it, which must be completed: a lap without start or lap time raises `ValueError` (CTR.1.9). With the same rounding, a completed lap comes out identical to its rows of the processed dataset.

`TimeFormatter` rounds to the millisecond before splitting the time into minutes and seconds, so that 59.9996 s is written `1:00.000` and never `0:60.000`.

### 2.3 Configuration

The configuration file of [ADR-0007](adr/ADR-0007.md), `config.json`, is read at start-up by the device and by the collector from the folder where they are started, or from the file given with `--config`:

```json
{
  "mqtt": {"host": "localhost", "port": 1883, "topic_prefix": "f1"},
  "replay": {"speed": 1.0},
  "collector": {"http_host": "0.0.0.0", "http_port": 7070},
  "drivers": {
    "ANT": {"car_number": 12, "dataset": "../dataset/telemetry_processed.csv"}
  }
}
```

```mermaid
classDiagram
    class SystemConfig {
        +broker_host: str
        +broker_port: int
        +topic_prefix: str
        +replay_speed: float
        +http_host: str
        +http_port: int
        +load(path)$ SystemConfig
        +load_or_exit(path)$ SystemConfig
        +driver(driver_id) DriverConfig
    }
    class DriverConfig {
        +driver_id: str
        +car_number: int
        +dataset: Path
    }
    SystemConfig *-- "1..*" DriverConfig : drivers
```

`load` checks every setting and raises `ValueError` naming the first wrong one: a missing section or key, a value of the wrong type, a speed that is not positive, no driver. `load_or_exit` is used by the programs: it logs the reason and ends the program with exit code 1 (QR-04). A JSON integer is accepted where a number is expected (`"speed": 20`); a boolean is never accepted as a number.

The device takes the driver to emulate from the command line (`--driver ANT`) and looks it up with `driver(driver_id)`: a driver that is not in the file stops the device at once ([ADR-0007](adr/ADR-0007.md)). The collector knows all the drivers of the file (OQ.10).

## 3. Preprocessor

### 3.1 Classes

```mermaid
classDiagram
    class PreprocessProcess {
        +input_path: Path
        +output_path: Path
        +run() int
    }
    class TelemetryPreprocessor {
        +read_raw(path) list
        +process(raw_rows) list
        +write(path, rows)
        +parse_time(value)$ float
        +lap_durations(raw_rows) dict
        +lap_start_times(durations)$ dict
    }
    class AcceptanceChecker {
        +check(raw_row_count, rows) list~str~
    }
    PreprocessProcess ..> TelemetryPreprocessor : uses
    PreprocessProcess ..> AcceptanceChecker : uses
```

| Class | Responsibility |
|---|---|
| `TelemetryPreprocessor` | The steps of [DS.5.3](../docs/01-dataset.md#53-rebuilding-the-race-time) and the rules of [DS.5.4](../docs/01-dataset.md#54-other-processing-rules), with the Python standard library only (`csv`) |
| `AcceptanceChecker` | The checks of [DS.5.5](../docs/01-dataset.md#55-acceptance-checks) that hold for any race; returns the description of every failure |
| `PreprocessProcess` | Reads, processes, checks, writes; prints the values to compare with DS.5.5; exit code 1 if a check fails |

### 3.2 Steps

1. `read_raw` reads all the raw rows as text: the duration of a lap is known only after its last row, so every `RaceTime` needs the whole file first.
2. `lap_durations` finds the largest `LapElapsedTime` of each lap; `lap_start_times` adds the durations of the laps in order of number.
3. `process` builds every output row in the order of the raw rows; the times are added in full precision and rounded only at the end, so that the rounding errors do not add up.
4. `AcceptanceChecker.check` verifies the rows: same number of rows, no empty value, `RaceTime` never decreasing, equal `RaceTime` only at a lap change (one pair per lap change), `(LapNumber, RaceTime)` unique, `RaceTime = LapStartTime + LapElapsedTime`, laps numbered without gaps and back to back, values in range.
5. `write` writes the 14 columns of [DS.5.2](../docs/01-dataset.md#52-expected-output); the file is written also when a check fails, so that it can be inspected.

```
INFO read 36453 rows from ../dataset/2026_antonelli_italian_gp_telemetry.csv
INFO wrote 36453 rows (53 laps) to ../dataset/telemetry_processed.csv
INFO RaceTime from 0.0 to 4874.978; lap 2 starts at 95.628, lap 53 at 4791.474
INFO all the acceptance checks passed (DS.5.5)
```

## 4. Car Telemetry Device

### 4.1 Classes

```mermaid
classDiagram
    class DeviceProcess {
        +run() int
    }
    class CarTelemetryDevice {
        +race_start_time: float
        +completed_laps: int
        +run()
    }
    class ProcessedDataset {
        +samples: list~TelemetrySample~
        +laps: dict~int, DatasetLap~
        +race_times: list~float~
        +load(path)$ ProcessedDataset
    }
    class ReplayClock {
        +WINDOW_S: int$
        +speed: float
        +start()
        +window_end(send) int
        +wait_for(send)
    }
    class WindowSelector {
        +between(start, end) list
    }
    class DevicePublisher {
        <<abstract>>
        +publish_telemetry(pack)
        +publish_event(event)
    }
    class MqttDevicePublisher {
        +publish_telemetry(pack)
        +publish_event(event)
        +wait_for_events(timeout_s) bool
    }
    class MqttTopics {
        +telemetry(driver_id) str
        +events(driver_id) str
    }
    DeviceProcess ..> CarTelemetryDevice : creates
    CarTelemetryDevice --> "1" DriverConfig : driver
    CarTelemetryDevice --> "1" ProcessedDataset : dataset
    CarTelemetryDevice *-- "1" WindowSelector : selector
    CarTelemetryDevice --> "1" ReplayClock : clock
    CarTelemetryDevice --> "1" DevicePublisher : publisher
    WindowSelector --> "1" ProcessedDataset : dataset
    DevicePublisher <|-- MqttDevicePublisher
    MqttDevicePublisher --> "1" MqttTopics : topics
```

| Class | Responsibility |
|---|---|
| `ProcessedDataset` | Loads the processed CSV in memory, converts the values to the units of CTR.1.1 (km/h → m/s, % → ratio, 1/10 m → m), keeps the start and the duration of every lap; refuses a file that is not in order of `RaceTime` |
| `ReplayClock` | The grid of [ADR-0001](adr/ADR-0001.md): send `k` covers the window `[k - 1, k)` s of race time and is done at the wall time `start + k / speed` |
| `WindowSelector` | The samples of a range of race time `[start, end)`, found with two binary searches (`bisect`) on the sorted race times |
| `CarTelemetryDevice` | The replay loop: what to publish, and when |
| `DevicePublisher` | What the device needs to publish, whatever the protocol |
| `MqttDevicePublisher` | Encodes the messages and publishes them on the topics of [CTR.2](06-contracts.md#2-mqtt), with their QoS |

`CarTelemetryDevice` knows only the abstract `DevicePublisher`: the replay can run with a publisher that prints the messages, without a broker.

### 4.2 The Replay Loop

```mermaid
sequenceDiagram
    participant D as CarTelemetryDevice
    participant C as ReplayClock
    participant S as WindowSelector
    participant P as MqttDevicePublisher

    D->>D: race_start_time = now (Unix time)
    D->>C: start()
    D->>P: publish_event(SESSION_STARTED)
    loop send k = 1, 2, ...
        D->>C: wait_for(k)
        D->>C: end = window_end(k)
        D->>S: window = between(previous end, end)
        opt a sample of a new lap
            D->>P: publish_event(LAP_COMPLETED of the previous lap)
        end
        opt end > last RaceTime
            D->>P: publish_event(LAP_COMPLETED of the last lap)
            D->>P: publish_event(SESSION_ENDED)
        end
        opt the window is not empty
            D->>P: publish_telemetry(pack)
        end
    end
```

- **Time.** The wall time of every send is computed from the start of the replay, never from the previous send: a late send does not delay the following ones (QR-01). The clock is `time.monotonic()`, not affected by changes of the system clock; the race start time is `time.time()`, rounded to the millisecond, because it is a Unix time for the receivers ([ADR-0005](adr/ADR-0005.md)). The windows are whole seconds (`ReplayClock.WINDOW_S`), so their ends are exact integers.
- **Speed.** The speed divides only the wall times: the race times, the windows and so the messages are the same at every speed (QR-02).
- **Window.** The windows `[0, 1)`, `[1, 2)`, … touch and never overlap: every sample is sent once ([OQ.2](01-open-questions-and-answers.md#2-boundaries-of-a-time-window)). The window of a send is also the set of samples that entered the replay since the previous send.
- **Laps.** The samples of the window are scanned in order; the first sample of a new lap means that the previous lap is completed. `LAP_COMPLETED` carries the duration of the lap and its end (`start + duration`) from the dataset, not the time of the send ([ADR-0001](adr/ADR-0001.md)).
- **Order.** In a send, the events come before the telemetry: when the collector receives the first window of a new lap, the previous lap is already completed.
- **End.** The first send whose end is past the last sample (`[4874, 4875)`) publishes the last `LAP_COMPLETED` and `SESSION_ENDED`, then its window (the last samples), and ends the loop.

### 4.3 MQTT Side

`DeviceProcess` creates a Paho client with the identifier `f1-device-{driverId}` ([ADR-0008](adr/ADR-0008.md)) and connects with `connect_async` and `loop_start`: Paho connects in its own thread and reconnects by itself. The replay starts only when `on_connect` reports the connection, so that `SESSION_STARTED` is not lost; while it waits, a log line every 5 s says which broker it is waiting for.

| Message | Topic | QoS | Retained |
|---|---|---|---|
| Telemetry | `f1/drivers/{driverId}/telemetry` | 0 | no |
| Event | `f1/drivers/{driverId}/events` | 1 | no |

With QoS 1 Paho keeps an event until the broker confirms it, also across a reconnection. At the end of the replay `wait_for_events` waits (at most 5 s) for the confirmation of the last event, `SESSION_ENDED`, before the program disconnects and ends. Ctrl+C stops the replay and disconnects.

## 5. Data Collector & Manager

### 5.1 Classes

```mermaid
classDiagram
    class DataCollectorProcess {
        +run()
    }
    class MqttCollectorListener {
        +attach(client)
        +on_connect(...)
        +on_message(...)
    }
    class DataCollector {
        +lock: Lock
        +handle_telemetry(topic_driver, payload)
        +handle_event(topic_driver, payload)
        +race(driver_id) RaceSnapshot
        +laps(driver_id) list~Lap~
        +lap(driver_id, lap_number) Lap
        +lap_telemetry(driver_id, lap_number) tuple
        +lap_stats(driver_id, lap_number) tuple
    }
    class WindowAggregator {
        +instants(samples)$ list
        +aggregate(samples) WindowAggregate
    }
    class DriverRace {
        +driver_id: str
        +car_number: int
        +status: RaceStatus
        +race_start_time: float | None
        +race_time: float
        +current_lap: int | None
        +completed: dict~int, Lap~
        +samples: dict~int, list~
        +aggregates: list~WindowAggregate~
        +apply_telemetry(race_start_time, samples, aggregate) bool
        +apply_event(event) bool
        +laps() list~Lap~
        +lap(lap_number) Lap | None
        +lap_samples(lap_number) list
        +lap_aggregates(lap_number) list
        +snapshot() RaceSnapshot
    }
    class CollectorHttpApi {
        +app: Flask
        +handle_error(e) Response
    }
    DataCollectorProcess ..> DataCollector : creates
    MqttCollectorListener --> "1" DataCollector : collector
    DataCollector *-- "1..*" DriverRace : races
    DataCollector --> "1" WindowAggregator : aggregator
    CollectorHttpApi ..> DataCollector : gives to the resources
```

| Class | Responsibility |
|---|---|
| `MqttCollectorListener` | Subscribes at every connection; reads the driver from the topic and passes the payload to the collector |
| `DataCollector` | Checks every message (topic driver known, valid content, same driver in topic and content), computes the aggregate, applies the samples and the aggregate to the race of the driver; answers the queries of the HTTP API with copies; gives the telemetry and the stats only of a completed lap |
| `WindowAggregator` | The aggregate of a window ([ADR-0002](adr/ADR-0002.md), [ADR-0003](adr/ADR-0003.md), [ADR-0004](adr/ADR-0004.md)) |
| `DriverRace` | The current race of one driver: race selection by race start time ([ADR-0005](adr/ADR-0005.md)), events as facts ([ADR-0006](adr/ADR-0006.md)), the samples received by lap, the aggregates, the views of the laps and of their stats |
| `NotFoundError` | An unknown driver, a lap not in the list, or the telemetry or the stats of the lap in progress; its message is the text of the error (FR-19) |

There is one `DriverRace` for each driver of the configuration, created at start-up with the status `not_started` (OQ.10). A message of any other driver is discarded.

### 5.2 Aggregates And Races

**Aggregate of a window.** `WindowAggregator.aggregate`:

1. groups the samples by race time and keeps, for each instant, the sample of the higher lap (the start of the new lap, [ADR-0003](adr/ADR-0003.md));
2. computes the plain means of the instants, rounded as in [CTR.1.3](06-contracts.md#13-aggregate-senml), and the most frequent gear, the highest in a tie ([ADR-0004](adr/ADR-0004.md));
3. gives the aggregate the race time and the lap of the latest instant ([ADR-0002](adr/ADR-0002.md)).

The aggregate is computed outside the lock: it needs only the message.

**Race of a driver.** `DriverRace` applies the rules of [ADR-0005](adr/ADR-0005.md) and [ADR-0006](adr/ADR-0006.md):

| Input | Effect |
|---|---|
| Any message with a race start time later than the current one (or the first one) | New race: status `running`, no laps, no samples, no aggregates |
| Any message with an earlier race start time | Discarded, logged |
| Telemetry of the current race | Every sample appended to the list of its `lap` (the two samples of a lap change go one to each lap); the aggregate appended; current lap and race time updated |
| `SESSION_STARTED` of the current race | Nothing more (duplicated) |
| `LAP_COMPLETED` | The lap is stored by its number, with start time `raceTime - lapTime`; a lap already known is ignored (FR-11) |
| `SESSION_ENDED` | Status `finished` |
| `LAP_COMPLETED`, `SESSION_ENDED` with no race known | Discarded, logged |

The number of completed laps, the last lap and the best lap are not counters: `snapshot()` derives them from the stored laps every time, so a duplicated event cannot change them. The lap in progress is not stored either: `laps()` adds it when the race is `running` and the current lap is not completed, with the start time from the previous completed lap if it is known ([DM.1.2](05-data-model.md#12-data-dictionary)).

**Concurrency.** The messages arrive in the network thread of Paho, the requests in the threads of Flask. Every access to the races is done under the single `lock` of `DataCollector`, and the HTTP API receives immutable objects or copies (`RaceSnapshot`, `Lap`, new lists of `TelemetrySample` and `WindowAggregate`), never the objects that change. The samples kept are about 36,000 for a full race, a few MB.

### 5.3 RESTful Resource Modeling

| Resource | URI | Methods | Contract |
|---|---|---|---|
| Race of a driver | `/drivers/{driverId}/race` | GET | [C-03](06-contracts.md#33-c-03---race) |
| Laps of a driver | `/drivers/{driverId}/laps` | GET | [C-04](06-contracts.md#34-c-04---laps) |
| Lap | `/drivers/{driverId}/laps/{lapNumber}` | GET | [C-05](06-contracts.md#35-c-05---lap) |
| Telemetry of a lap | `/drivers/{driverId}/laps/{lapNumber}/telemetry` | GET | [C-06](06-contracts.md#36-c-06---lap-telemetry) |
| Stats of a lap | `/drivers/{driverId}/laps/{lapNumber}/stats` | GET | [C-07](06-contracts.md#37-c-07---lap-stats) |

The API is read-only (CON-05): the data enter the system only through MQTT. The driver and the lap are parts of the path because they identify a resource; there is no query parameter.

### 5.4 HTTP Resources In The Code

Each resource is a class of the package `http.resources` that extends `Resource` of Flask-RESTful, with one `get` method. The package `http` keeps the application, `CollectorHttpApi`, and `Representations`.

```mermaid
classDiagram
    class Api {
        <<external library>>
    }
    class Resource {
        <<external library>>
    }
    class CollectorHttpApi {
        +app: Flask
        +handle_error(e) Response
    }
    class RaceResource {
        +get(driver_id)
    }
    class LapListResource {
        +get(driver_id)
    }
    class LapResource {
        +get(driver_id, lap_number)
    }
    class LapTelemetryResource {
        +MEDIA_TYPES: list~str~$
        +get(driver_id, lap_number)
    }
    class LapStatsResource {
        +get(driver_id, lap_number)
    }
    class DataCollector
    class Representations {
        +error(message, status)$ tuple
        +lap_to_json(lap)$ dict
        +race_to_json(race)$ dict
        +lap_senml_response(driver_id, race_start_time, samples)$ Response
        +lap_csv_response(lap, samples)$ Response
        +stats_senml_response(driver_id, race_start_time, aggregates)$ Response
    }
    Api <|-- CollectorHttpApi
    Resource <|-- RaceResource
    Resource <|-- LapListResource
    Resource <|-- LapResource
    Resource <|-- LapTelemetryResource
    Resource <|-- LapStatsResource
    RaceResource --> "1" DataCollector : collector
    LapListResource --> "1" DataCollector : collector
    LapResource --> "1" DataCollector : collector
    LapTelemetryResource --> "1" DataCollector : collector
    LapStatsResource --> "1" DataCollector : collector
    LapTelemetryResource ..> Representations : bodies
    LapStatsResource ..> Representations : bodies
```

`CollectorHttpApi` builds the Flask application and registers every resource on its URI, giving it the `DataCollector` through `resource_class_kwargs`:

```python
self.add_resource(LapTelemetryResource, "/drivers/<string:driver_id>/laps/<int:lap_number>/telemetry",
                  resource_class_kwargs={"collector": collector})
```

A resource only translates between HTTP and the collector: it calls one method of `DataCollector` and turns the result into a body with the static methods of the class `Representations` (`race_to_json`, `lap_to_json`, `error`), which has no state. A `NotFoundError` becomes `404` with the Error of [CTR.1.8](06-contracts.md#18-error-json). Flask-RESTful turns a returned dictionary or list into `application/json`; the telemetry of C-06 is returned as a Flask `Response` with its own media type, built by `Representations.lap_senml_response` or `Representations.lap_csv_response`; the stats of C-07 likewise, by `Representations.stats_senml_response`.

`LapTelemetryResource` negotiates the format ([ADR-0010](adr/ADR-0010.md)): its list `MEDIA_TYPES` has SenML first and CSV second, and `request.accept_mimetypes.best_match(MEDIA_TYPES)` of Werkzeug picks the one the client prefers, SenML on a tie or for `*/*`. Without an `Accept` header the answer is SenML; when `best_match` finds nothing the answer is `406`. The format is chosen before the collector is asked, so a `406` does not depend on the driver or the lap.

The framework itself answers `404` for a URI that matches no resource (also `/laps/abc`: `<int:lap_number>` does not match) and `405` for a method other than GET. `CollectorHttpApi` redefines `handle_error`, so that these answers are an Error of CTR.1.8 too; the `405` also gives the allowed methods in the `Allow` header.

### 5.5 Start-up And Failures

```mermaid
sequenceDiagram
    participant P as DataCollectorProcess
    participant C as DataCollector
    participant L as MqttCollectorListener
    participant H as CollectorHttpApi

    P->>C: create: one DriverRace per driver of config.json (not_started)
    P->>L: attach to an MQTT client, connect in the background (f1-data-collector)
    L->>L: on every connection: subscribe to f1/drivers/+/telemetry (QoS 0) and f1/drivers/+/events (QoS 1)
    P->>H: create the Flask application, register the resources
    P->>H: app.run(), until Ctrl+C
```

- **Start order.** The HTTP API answers at once; the MQTT client connects in the background and reconnects by itself, subscribing again at every connection (QR-03). A collector started during a race shows the race from the first message it receives: the laps completed before are not known, and the lap in progress has no start time until the next `LAP_COMPLETED` ([OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector)).
- **Wrong messages.** `DataCollector` logs and discards, without raising: a topic that is not of the system, an unknown driver, an invalid payload, a driver in the content different from the one of the topic (FR-13).
- **Restart.** The data are kept in memory only (CON-06): after a restart of the collector they are lost ([OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector)).

## 6. User Interface

The User Interface is a separate program, `ui_process`, that reads one CSV file and draws it with matplotlib (FR-21 – FR-27). A visualization looks like a graphics problem, but most of the work is **data processing**: choosing the data, converting it, finding the lap changes in it and, for the animation, deciding which sample to show at every instant. Drawing is the last, small step. This section refines only the data processing; the drawing is left as single blocks.

In the flowcharts a rectangle is an action on the data, a rhombus is a question; an arrow that goes back to a rhombus means "repeat". A **grey dashed block** is a drawing step (for example *Draw Position Chart*): it uses the data prepared before it, and its details are those of matplotlib.

### 6.1 Classes

```mermaid
classDiagram
    class UiProcess {
        +file: Path
        +file_type: FileType
        +laps: LapRange
        +z_scale: float
        +animate: bool
        +speed: float
        +output: Path | None
        +run() int
    }
    class FileType {
        <<enumeration>>
        RACE
        LAP
    }
    class LapRange {
        +first: int
        +last: int
        +parse(text)$ LapRange
        +contains(lap) bool
        +text() str
    }
    class RaceCsvReader {
        +COLUMNS: list~str~
        +read(path, laps) CarSamples
    }
    class CarSamples {
        +race_time: list~float~
        +lap: list~int~
        +lap_time: list~float~
        +x, y, z: list~float~
        +speed: list~float~
        +throttle: list~float~
        +brake: list~int~
        +laps_text() str
        +lap_starts() list~float~
    }
    class TelemetryFigure {
        +figure: Figure
        +axes_3d: Axes3D
        +axes_time: list~Axes~
        +save(path)
        +show()$
    }
    class CarAnimation {
        +FRAME_INTERVAL_MS: int
        +speed: float
        +animation: FuncAnimation
        +index_at(race_time) int
    }
    class DisplayTimeFormatter {
        +lap_time(seconds)$ str
        +race_time(seconds)$ str
    }
    UiProcess ..> RaceCsvReader : uses
    UiProcess --> LapRange : laps
    UiProcess --> FileType : file_type
    RaceCsvReader ..> CarSamples : creates
    TelemetryFigure --> CarSamples : samples
    CarAnimation --> TelemetryFigure : figure
    CarAnimation ..> DisplayTimeFormatter : uses
    UiProcess ..> TelemetryFigure : creates
    UiProcess ..> CarAnimation : creates
```

| Class | Responsibility |
|---|---|
| `FileType` | The kind of the file, given with `-t`: `race` (the whole race, the laps can be chosen) or `lap` (one lap, shown whole) (FR-21) |
| `LapRange` | The laps to show, first and last; built from `--laps`, given only with `race`: nothing, one lap (`14`) or a range (`14-16`) (FR-24) |
| `RaceCsvReader` | Reads the file of [C-08](06-contracts.md#41-c-08---input-of-the-user-interface), checks its header, keeps the rows of the chosen laps as shown samples; `ValueError` with the reason for a wrong file (FR-23) |
| `CarSamples` | The shown samples of [DM.1.2](05-data-model.md#12-data-dictionary), one list per value, in order of race time, in the units of the dataset ([ADR-0012](adr/ADR-0012.md)); finds the lap changes |
| `TelemetryFigure` | The window: on the left the trajectory in 3D coloured by race time, on the right speed, throttle and brake over the race time, with the lap changes (FR-22, FR-25); shows it or saves it (FR-27) |
| `CarAnimation` | The car moving along the trajectory, with the time that follows the clock ([ADR-0011](adr/ADR-0011.md), FR-26, QR-06) |
| `DisplayTimeFormatter` | The times of the label, with one decimal: `1:23.5`, `0:25:49.8` |
| `UiProcess` | Reads the file, checks that a file of type `lap` has one lap, builds the figure, animates it, shows or saves it; exit code 1 on a wrong file or no samples |

The package `ui` imports only `matplotlib` and the standard library: nothing of `model`, `codec` or `dataset` ([ADR-0012](adr/ADR-0012.md)).

### 6.2 Steps

```mermaid
flowchart TD
    A([Start]) --> C["Decide which laps to use<br/>(Section 6.3)"]
    C --> D["Read the file and keep the samples<br/>of those laps (Section 6.4)"]
    D --> B{"Could the file<br/>be read?"}
    B -- no --> X1(["Stop: the reason, exit code 1"])
    B -- yes --> E{"Any sample found?"}
    E -- no --> X2(["Stop: no samples of those laps"])
    E -- yes --> T{"Type lap, but more<br/>than one lap?"}
    T -- yes --> X3(["Stop: use the type race"])
    T -- no --> F["Find the lap changes<br/>(Section 6.5)"]
    F --> G["Draw Position Chart"]
    G --> H["Draw Speed, Throttle And Brake Charts"]
    H --> I["Draw Lap Change Marks"]
    I --> S{"Save to a file?"}
    S -- yes --> SV(["Save The Picture"])
    S -- no --> J{"Animate?"}
    J -- yes --> K["Replay the samples at the chosen speed<br/>(Section 6.6)"]
    J -- no --> L(["Show The Window"])
    K --> L

    classDef ui fill:#eeeeee,stroke:#888888,stroke-dasharray:5 3,color:#333333
    class G,H,I,L,SV ui
```

The drawing steps only use what the data steps have prepared. Each data step can be checked on its own: for example, the lap changes can be printed and compared with the dataset before anything is drawn.

### 6.3 Deciding Which Laps To Use

The file and its kind are given with `-f` and `-t`. Only for a file of type `race`, the viewer gives nothing (all the laps of the file), one lap (`14`) or a range of laps (`14-16`) with `--laps`; `--laps` with a file of type `lap` is refused, and the range is then all the laps of the file. Whatever the choice, the result is always a **range**, first lap and last lap: the next steps need only one case. `LapRange.parse` refuses anything else, and a range whose last lap comes before the first.

```mermaid
flowchart TD
    A(["Choice of the viewer"]) --> B{"Were laps given?"}
    B -- no --> C(["All the laps of the file"])
    B -- yes --> D{"Is it a range<br/>such as 14-16?"}
    D -- yes --> E(["From the first number<br/>to the second one"])
    D -- no --> F(["From that lap to the same lap"])
```

### 6.4 Reading The File

The header is checked first: a file with other columns is not read further. Then all the rows are looked at; only those of the chosen laps are kept, and only with the values to show. The position is converted on the way, so that no later step has to remember the unit of the dataset.

```mermaid
flowchart TD
    A([Start]) --> H{"Is the header the 14<br/>columns of DS.5.2?"}
    H -- no --> X(["Stop: wrong file"])
    H -- yes --> B["Start with no sample"]
    B --> C{"Another row<br/>in the file?"}
    C -- yes --> D{"Is its lap<br/>among the chosen ones?"}
    D -- no --> C
    D -- yes --> E["Convert the position X, Y, Z<br/>from 1/10 m to m"]
    E --> F["Keep race time, lap, time in the lap,<br/>position, speed, throttle, brake"]
    F --> C
    C -- no --> G(["Samples of the chosen laps,<br/>in order of race time"])
```

The rows of both kinds of file are already in order of race time (C-08), so the samples kept are too: the animation relies on it (Section 6.6). A gap left by a lost message is not looked for: the line of the charts joins the two samples around it ([OQ.16](01-open-questions-and-answers.md#16-input-of-the-user-interface)).

### 6.5 Finding The Lap Changes

A lap change is a sample whose lap is different from the lap of the sample before it (`CarSamples.lap_starts`); its race time is where a dotted line goes on the charts.

```mermaid
flowchart TD
    A([Start]) --> B["Start with no lap change"]
    B --> C{"Another sample,<br/>after the first one?"}
    C -- yes --> D{"Is its lap different<br/>from the previous sample's?"}
    D -- yes --> E["Record its race time<br/>as a lap change"]
    D -- no --> C
    E --> C
    C -- no --> F(["Race times of the lap changes"])
```

On the whole race, 53 laps give 52 lap changes. The first one is at 95.628 s, where lap 1 ends and lap 2 starts.

### 6.6 Replaying The Samples At The Chosen Speed

The speed tells how much race time passes for every second of real time:

| Speed | 1 s of real time shows | One lap (about 86 s) lasts | The whole race (4875 s) lasts |
|---|---|---|---|
| 1 | 1 s of race | about 1 min 26 s | about 1 h 21 min |
| 10 (default) | 10 s of race | about 9 s | about 8 min |
| 60 | 60 s of race | about 1.4 s | about 1 min 21 s |

The race time on screen depends on the **clock**, not on the number of frames ([ADR-0011](adr/ADR-0011.md)). At every frame, `CarAnimation`:

```mermaid
flowchart TD
    A([Start]) --> B["Note the clock time of the first frame"]
    B --> C{"Is the window still open?"}
    C -- no --> Z([End])
    C -- yes --> D["Wait for the next frame (40 ms)"]
    D --> E["Real time passed =<br/>clock time now − clock time of the first frame"]
    E --> F["Race time to show =<br/>first race time + real time passed × speed"]
    F --> G["Find the last sample<br/>not after that race time<br/>(binary search)"]
    G --> H["Update Position Marker"]
    H --> I["Update Label<br/>(lap, time in the lap, race time,<br/>speed, throttle, brake)"]
    I --> J["Update Time Cursors"]
    J --> K{"Was it the last sample?"}
    K -- no --> C
    K -- yes --> Z

    classDef ui fill:#eeeeee,stroke:#888888,stroke-dasharray:5 3,color:#333333
    class H,I,J ui
```

**Example**, lap 14 at speed 10. The lap starts at race time 1425.843 s. After 4 s of real time the race time to show is 1425.843 + 4 × 10 = 1465.843 s, and the sample shown is the last one not after it, 40 s into the lap, whatever the number of frames drawn in those 4 s.

**Finding the sample of a given time** (`CarAnimation.index_at`). Looking at the samples one by one would take up to 36,453 checks per frame, 25 times a second. Since the samples are in order of race time, a **binary search** (`bisect.bisect_right` of the standard library) looks at the sample in the middle of the part still possible, and throws away the half where the answer cannot be:

```mermaid
flowchart TD
    A(["Time to show"]) --> B["The answer can be<br/>anywhere among all the samples"]
    B --> C{"Is more than one sample<br/>still possible?"}
    C -- yes --> D["Look at the sample<br/>in the middle of the possible part"]
    D --> E{"Is its race time<br/>after the time to show?"}
    E -- yes --> F["Keep the half before it"]
    E -- no --> G["Keep the half from it on"]
    F --> C
    G --> C
    C -- no --> H(["The sample left<br/>is the one to show"])
```

Every repetition halves the possible part: among the 36,453 samples of the whole race, at most 16 repetitions are enough. Beyond the last sample, the last sample is shown and the animation stops; only the moving parts are drawn again (blitting).

### 6.7 Times On Screen

`DisplayTimeFormatter` splits the seconds into minutes and seconds by an integer division by 60 and its remainder, the minutes into hours and minutes in the same way, and keeps one decimal ([ADR-0012](adr/ADR-0012.md)):

| Shown as | Example | Meaning |
|---|---|---|
| minutes:seconds | `0:39.7` | time since the start of the lap |
| hours:minutes:seconds | `0:24:25.5` | time since the start of the race |

---

[← 06 - Contracts](06-contracts.md) · [↑ F1 Telemetry](../README.md) · [08 - Implementation Plan →](08-implementation-plan.md)
