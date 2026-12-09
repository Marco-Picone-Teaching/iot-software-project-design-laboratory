# IoT Software Project Design – Laboratory - IoT Telemetry System For Formula 1 Race Data

![Lap 14 of the race: trajectory, speed, throttle and brake of the car](images/lap-14-telemetry.gif)

This laboratory guides students step by step through a complete IoT project: from **design** (requirements, architecture, data model, interfaces) to **development** (code, execution).

The case study is a simple **telemetry monitoring system for a Formula 1 car**. The car is emulated by a software *device* that replays a real race dataset and periodically publishes the data over **MQTT**; a central service receives it through an MQTT broker, aggregates it and exposes it through an HTTP API.

## Architecture

```mermaid
flowchart LR
    subgraph DEV["Device Side"]
        CSV[("Processed CSV<br/>(race telemetry)")]
        D["Car Telemetry Device<br/>(emulated)"]
    end
    B[["MQTT Broker"]]
    C["Data Collector<br/>& Manager"]
    subgraph CLI["Clients"]
        U["HTTP Client<br/>(curl, browser)"]
        L[("Lap CSV")]
        UI["User Interface<br/>(matplotlib)"]
    end

    CSV --> D
    D -- "MQTT publish<br/>Telemetry: SenML, every 1 s<br/>Events: JSON, when they occur" --> B
    B -- "MQTT subscribe<br/>Telemetry + Events" --> C
    C <-->|"HTTP API<br/>GET"| U
    U -- "CSV of a lap" --> L
    L --> UI
```

- **Car Telemetry Device:** replays the race from the processed dataset; it is an MQTT client that every second publishes the telemetry of the last second and publishes events such as the completion of a lap.
- **MQTT Broker:** delivers the messages published by the device to the subscribers (e.g. Eclipse Mosquitto).
- **Data Collector & Manager:** subscribes to telemetry and events through the broker, keeps the samples of every lap, computes the mean values over each window (the stats), keeps the list of laps and exposes everything through an HTTP API.
- **Client:** any HTTP client that reads the state of the race, the laps, their telemetry (SenML or CSV) and their stats.
- **User Interface:** a matplotlib program that shows the data of a race from a CSV file: the whole processed dataset, or the CSV of a single lap returned by the HTTP API.

## Documents

| Document | Content |
|---|---|
| [01 – Dataset](docs/01-dataset.md) | Origin and structure of the dataset, its peculiarities, and how to preprocess it (input, expected output, rebuilding the race time, acceptance checks) |
| [02 – Functional Specifications](docs/02-functional-specifications.md) | What the system must do: emulated device, MQTT communication, telemetry in SenML (with suggested units), events, Data Collector & Manager, functionalities of the HTTP API, User Interface; what is left to the design |

## Laboratory Path

The laboratory has a **preparation** part, followed by two phases: **design** and **implementation**. The design must be complete before the implementation starts, and the implementation follows the design.

```mermaid
flowchart LR
    P["Preparation<br/>scenario, dataset,<br/>preprocessing, specifications"] --> D["Phase 1<br/>Design<br/>design documents"] --> I["Phase 2<br/>Implementation<br/>code, running system"]
```

### Preparation

| Step | Activity | Reference | Result |
|---|---|---|---|
| P1 | Study the scenario: goal, components, how they communicate | This README | Understanding of the system |
| P2 | Understand the dataset: origin, structure, peculiarities | [01 – Dataset](docs/01-dataset.md), Sections 1–4 | Understanding of the data |
| P3 | Develop the preprocessing of the CSV file and verify it with the acceptance checks | [01 – Dataset](docs/01-dataset.md), Section 5 | `dataset/telemetry_processed.csv` and the preprocessing code |
| P4 | Study the functional specifications | [02 – Functional Specifications](docs/02-functional-specifications.md) | Understanding of what the system must do, User Interface included |

### Phase 1 – Design

Students write the design documents of the system in the `design/` folder, in the same way as in the [IoT Software Project Design Playground](../iot-software-project-design-playground/README.md). The two documents in `docs/` play the role of the **project specification**: they are the starting point of the design.

| Step | Document | What it answers |
|---|---|---|
| D1 | 01 – Open Questions and Answers | What is unclear or incomplete in the specifications, and the answers |
| D2 | 02 – Requirements | What the system must do, and how well; the open points of **how** |
| D3 | 03 – ADR Definition and ADRs | Which open points need a decision, and the decisions |
| D4 | 04 – Architecture | Which programs, and how they talk |
| D5 | 05 – Data Model | Which data, who owns them, where they are kept |
| D6 | 06 – Contracts | The exact messages: MQTT topics and payloads (SenML, events), HTTP API (JSON, SenML, CSV) |
| D7 | 07 – Software Design | Packages, classes, interactions, REST resources, User Interface |
| D8 | 08 – Implementation Plan | In which order the system is built |

Documents are written and read in order: each document refers only to the documents before it and to the specifications in `docs/`.

### Phase 2 – Implementation

Students implement the system following their design, in the order fixed by the Implementation Plan. An indicative sequence:

| Step | Component | What is implemented |
|---|---|---|
| I1 | Emulated device | Replay of the processed CSV on `RaceTime`, time window, MQTT publishing of SenML telemetry |
| I2 | Emulated device | MQTT publishing of the events |
| I3 | Data Collector & Manager | MQTT subscription, samples by lap, computation of the aggregates, in-memory storage |
| I4 | Data Collector & Manager | HTTP API: race, laps, telemetry of a lap in SenML and CSV, stats of a lap |
| I5 | User Interface | matplotlib program that shows a race from a CSV file: at least the position X/Y, the speed, the throttle and the brake |
| I6 | Whole system | Broker, device and collector running together; the results are checked through the HTTP API, and the CSV of a lap is opened with the User Interface |

When the implementation reveals a problem not foreseen by the design, the design documents are updated first, then the code.

## Repository Structure

```
iot-software-project-design-laboratory/
├── README.md                              Project overview (this file)
├── docs/                                  Specifications (given)
│   ├── 01-dataset.md                      Dataset description and preprocessing
│   └── 02-functional-specifications.md    Functional specifications
├── dataset/
│   ├── 2026_antonelli_italian_gp_telemetry.csv   Raw dataset (given)
│   └── lap_14.csv                         Lap 14 saved from the HTTP API, to try the User Interface
├── images/
│   └── lap-14-telemetry.gif               Animation of lap 14, shown at the top of this file
├── scripts/                               Support tool, a plain Python script (standard library only)
│   ├── README.md                          The basics: what the script does and how to run it
│   ├── preprocess_telemetry.py            Example of the preprocessing
│   └── preprocess_telemetry.md            Logic and algorithms of the preprocessing, with flowcharts
├── design/                                Design documents (Phase 1, written by the students)
└── implementation/                        Code and settings, a uv project, User Interface included (Preparation and Phase 2, written by the students)
```
