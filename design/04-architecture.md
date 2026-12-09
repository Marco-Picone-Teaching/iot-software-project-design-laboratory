# 04 - Architecture

[← 03 - ADR Definition](03-adr-definition.md) · [↑ F1 Telemetry](../README.md) · [05 - Data Model →](05-data-model.md)

Which parts make the system, and who talks to whom. The format of the messages and the inside of each part are not fixed here. Requirement IDs refer to [REQ](02-requirements.md), decisions to the ADRs of [ADRD.1](03-adr-definition.md#1-summary).

## 1. Context

```mermaid
flowchart LR
    O["Operator"]
    V["Viewer"]
    U["HTTP client<br/><i>external</i>"]
    F[("Lap CSV<br/><i>saved by the client</i>")]
    B[("MQTT broker<br/><i>external</i>")]
    RAW[("Raw dataset<br/>CSV")]

    subgraph SYS["F1 Telemetry system"]
        direction LR
        P["Preprocessor<br/><i>run once</i>"]
        PD[("Processed dataset<br/>CSV")]
        D["Car Telemetry Device<br/><i>one per driver</i>"]
        C["Data Collector & Manager<br/><i>1</i>"]
        CFG[/"Configuration file<br/><i>read by device and collector</i>"/]
        UI["User Interface<br/><i>matplotlib</i>"]
    end

    RAW --> P
    P --> PD
    PD --> D
    D -- "telemetry, events" --> B
    B -- "telemetry, events" --> C
    U -- "read race, laps,<br/>telemetry" --> C
    U -- "telemetry of a<br/>lap in CSV" --> F
    F --> UI
    V --- UI
    CFG -.-> D
    CFG -.-> C
    O --- P
    O --- D
    O --- C
```

Three facts shape the whole picture:

- **The device does not know the collector.** It publishes on the broker, whoever listens; the collector can start before or after it ([ADR-0005](adr/ADR-0005.md)).
- **The device sends samples, the collector computes.** The device only selects the samples of each window and notices the lap changes ([ADR-0001](adr/ADR-0001.md)); every mean is computed by the collector ([ADR-0003](adr/ADR-0003.md), [ADR-0004](adr/ADR-0004.md)).
- **The collector is the only part with a memory of the race**, and it keeps it in memory only (CON-06).
- **The User Interface reads files only** (CON-08): the CSV of a lap saved from the HTTP API, or the processed dataset itself, which has the same structure. It works without the broker and without the collector.

## 2. Components

| Component | Responsibility | Requirements | Decisions |
|---|---|---|---|
| Preprocessor | Turn the raw dataset into the processed dataset; check the result | FR-01 | – |
| Processed dataset | The samples of a driver, with `RaceTime` and the times of its laps | FR-01, CON-07 | – |
| Car Telemetry Device (one per driver) | Replay the processed dataset of one driver; publish the telemetry of every window and the events of the race | FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, QR-01, QR-02 | [ADR-0001](adr/ADR-0001.md), [ADR-0005](adr/ADR-0005.md), [ADR-0007](adr/ADR-0007.md), [ADR-0008](adr/ADR-0008.md), [ADR-0009](adr/ADR-0009.md) |
| Data Collector & Manager (1) | Receive telemetry and events of the known drivers; keep the samples by lap; compute the aggregates; follow races and laps; offer them through the HTTP API, the telemetry of a lap in SenML or CSV, the stats of a completed lap | FR-08 – FR-20, QR-03, QR-05 | [ADR-0002](adr/ADR-0002.md), [ADR-0003](adr/ADR-0003.md), [ADR-0004](adr/ADR-0004.md), [ADR-0005](adr/ADR-0005.md), [ADR-0006](adr/ADR-0006.md), [ADR-0007](adr/ADR-0007.md), [ADR-0008](adr/ADR-0008.md), [ADR-0009](adr/ADR-0009.md), [ADR-0010](adr/ADR-0010.md) |
| Configuration file | Keep the settings shared by the device and the collector | QR-04 | [ADR-0007](adr/ADR-0007.md) |
| User Interface | Read one CSV file with the structure of the processed dataset, the whole race or one lap; show the position of the car and its speed, throttle and brake; choose the laps, animate the car, save the picture | FR-21 – FR-27, QR-06, CON-08 | [ADR-0011](adr/ADR-0011.md), [ADR-0012](adr/ADR-0012.md) |
| MQTT broker (external) | Deliver the messages of the devices to the collector | CON-02, CON-03 | [ADR-0008](adr/ADR-0008.md) |

The preprocessor is a separate program, run once before the replays: the device reads only its result (CON-07). The User Interface is a separate program too, started by the viewer whenever there is a file to look at.

## 3. Main Scenarios

The diagrams show the order of the exchanges, not their content, which is fixed in the [contracts](06-contracts.md).

### 3.1 Start Of A Race

```mermaid
sequenceDiagram
    participant O as Operator
    participant D as Device (ANT)
    participant B as MQTT broker
    participant C as Data Collector

    O->>C: start
    C->>B: subscribe telemetry and events of all drivers
    O->>D: start --driver ANT
    D->>D: load the processed dataset, read the settings
    D->>B: connect
    D->>D: race start time = now
    D->>B: start of the race (race start time, car number) (QoS 1)
    B->>C: start of the race
    C->>C: new race of ANT, status running
```

### 3.2 Telemetry Of A Window

Every second of race time ([ADR-0001](adr/ADR-0001.md)):

```mermaid
sequenceDiagram
    participant D as Device (ANT)
    participant B as MQTT broker
    participant C as Data Collector

    D->>D: wait until start + end / speed
    D->>D: select the samples of [end - 1, end)
    alt the window has samples
        D->>B: telemetry (SenML, QoS 0)
        B->>C: telemetry
        C->>C: race of the message (ADR-0005)
        C->>C: instants, aggregate, lap of the aggregate (ADR-0002, ADR-0003, ADR-0004)
        C->>C: keep the samples and the aggregate in their laps, update race time and current lap
    else the window is empty
        D->>D: nothing is published
    end
```

### 3.3 Completion Of A Lap

```mermaid
sequenceDiagram
    participant D as Device (ANT)
    participant B as MQTT broker
    participant C as Data Collector

    D->>D: the first sample of lap L + 1 enters the replay
    D->>B: lap completed (lap L, lap time, race time) (QoS 1)
    D->>B: telemetry of the same send
    B->>C: lap completed
    C->>C: lap L completed, if not already (ADR-0006)
    B->>C: telemetry
    C->>C: aggregate of lap L + 1
```

At the end of the race the device notifies the completion of the last lap and the end of the race, then it stops; the collector sets the race to `finished` and keeps it (FR-07).

### 3.4 Reading The Data

```mermaid
sequenceDiagram
    participant U as HTTP client
    participant C as Data Collector

    U->>C: GET race of ANT (F1)
    C-->>U: state of the race, latest aggregate
    U->>C: GET laps of ANT (F2)
    C-->>U: completed laps and the lap in progress
    U->>C: GET telemetry of lap 14 of ANT (F4), SenML accepted
    C-->>U: samples of lap 14 (SenML)
    U->>C: GET telemetry of lap 14 of ANT (F4), CSV accepted (ADR-0010)
    C-->>U: samples of lap 14 (CSV, as the processed dataset)
    U->>C: GET stats of lap 14 of ANT (F5)
    C-->>U: aggregates of lap 14 (SenML)
    U->>C: GET race of HAM
    C-->>U: error: unknown driver
```

### 3.5 Collector Started Late, Device Restarted

```mermaid
sequenceDiagram
    participant D as Device (ANT)
    participant B as MQTT broker
    participant C as Data Collector

    Note over D,B: the race is running since 2 minutes
    C->>B: subscribe
    D->>B: telemetry (race start time in every block, ADR-0009)
    B->>C: telemetry
    C->>C: no race of ANT: start one with that race start (ADR-0005)
    Note over D: the device is stopped and started again
    D->>B: start of the race (new race start time)
    B->>C: start of the race
    C->>C: later race start: new race, the old one is discarded (FR-12)
```

### 3.6 Looking At A Lap

```mermaid
sequenceDiagram
    actor V as Viewer
    participant U as HTTP client
    participant C as Data Collector
    participant UI as User Interface

    V->>U: save lap 14 of ANT
    U->>C: GET telemetry of lap 14 of ANT (F4), CSV accepted
    C-->>U: samples of lap 14 (CSV, as the processed dataset)
    U->>U: write the file lap_14.csv
    V->>UI: open lap_14.csv, a single lap
    UI->>UI: read the file, check its columns (FR-23)
    UI-->>V: trajectory, speed, throttle, brake of lap 14
    V->>UI: open the processed dataset, the whole race: laps 14-16, animated
    UI-->>V: the car moving along laps 14-16 at speed 10 (ADR-0011)
```

The same program shows a lap saved from the HTTP API and any laps of the processed dataset (FR-21). A lap in progress cannot be saved: its telemetry is not available until it ends (FR-19).

---

[← 03 - ADR Definition](03-adr-definition.md) · [↑ F1 Telemetry](../README.md) · [05 - Data Model →](05-data-model.md)
