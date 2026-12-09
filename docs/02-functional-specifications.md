# 02 – Functional Specifications

This document specifies **what** the system must do: the emulated device, the communication over MQTT, the representation of the telemetry, the Data Collector & Manager, the HTTP API and the user interface. **How** it is done (topics, message structures, resources, formats, charts) is decided by the team in the design: what is left to the design is listed in [Section 8](#8-left-to-the-design).

The system relies on the processed dataset described in [01 – Dataset](01-dataset.md), in particular on `RaceTime`, the time since the race start rebuilt during preprocessing.

The system is implemented in **Python** (3.12), as a **[uv](https://docs.astral.sh/uv/)** project: uv installs the Python version, creates the virtual environment and manages the dependencies, declared in `pyproject.toml` and fixed in `uv.lock`. Every program of the system (device, Data Collector & Manager, User Interface) is run with `uv run`.

## 1. Emulated Device

The **Car Telemetry Device** is a software device that emulates a car on the track by replaying the processed CSV (`dataset/telemetry_processed.csv`).

- **Replay:** the samples are replayed in order of `RaceTime`, in real time: a sample with `RaceTime` = 120.5 is "measured" 120.5 s after the start of the replay.
- **Telemetry:** the device sends the telemetry **every second**. Every second it takes the samples of the last second, the **time window**, and sends them all in one message (Section 3).
- **Events:** the device notifies the start of the race, every completed lap and the end of the race (Section 4).
- **Identity:** the processed CSV does not contain the driver, so the device is told which driver it emulates (e.g. `ANT`, the three-letter abbreviation of the dataset).

Example during lap 15 (the times are `RaceTime`):

| Message | Sent at | Time window | Samples in the message |
|---|---|---|---|
| 1 | 1550 s | from 1549 s to 1550 s | 6 samples, from 1549.227 to 1549.819 |
| 2 | 1551 s | from 1550 s to 1551 s | 6 samples, from 1550.180 to 1550.820 |
| 3 | 1552 s | from 1551 s to 1552 s | 3 samples, from 1551.628 to 1551.948 |

The windows follow one another without gaps and without overlapping, so every sample is sent once. The samples are irregular (about 7–8 per second, [DS.4](01-dataset.md#4-things-to-know)), so the number of samples changes from one message to the next.

The driver of the device and the address of the broker must be configurable without changing the code.

## 2. Communication: MQTT

The device and the Data Collector & Manager communicate through **MQTT**, the publish/subscribe protocol commonly used in IoT. They never talk to each other directly: the device **publishes** its messages to an **MQTT broker** (e.g. [Eclipse Mosquitto](https://mosquitto.org/)), and the Data Collector & Manager **subscribes** to what it needs. The device does not know who consumes its data: new consumers (e.g. a dashboard) can be added without changing it.

The communication must meet these needs:

- **Two flows.** The telemetry is periodic (one message every second); the events are asynchronous (they are sent when something happens). The two flows have different needs and must be kept separate.
- **Telemetry.** An occasional loss of a telemetry message is acceptable: the next one arrives one second later.
- **Events.** A notification of a completed lap must **never be lost**: a lost one would leave a hole in the list of the laps.
- **Drivers.** The Data Collector & Manager receives the telemetry and the events of all the drivers, and knows the driver of every message. Adding the device of another driver must not require changes to the code of the Data Collector & Manager.
- **Consumers.** A consumer must be able to receive only the flows it is interested in, e.g. only the events, or only the data of one driver.

## 3. Telemetry Format: SenML

The telemetry sent by the device is encoded in **SenML** (Sensor Measurement Lists, [RFC 8428](https://www.rfc-editor.org/rfc/rfc8428)), in its JSON representation. The telemetry returned by the HTTP API is in SenML too; only the samples of a lap can also be returned in CSV, if the client asks for it (Section 6). Lap information and events are not telemetry: they use plain JSON.

### 3.1 Content Of The Telemetry

For every sample of the window, a telemetry message contains:

- the speed, the RPM, the gear, the throttle, the brake (applied or not), the lap number, the relative distance in the lap and the position X, Y, Z of the car;
- the time of the sample.

A receiver must be able to rebuild, from a single message, every sample of the window with its `RaceTime`, and to know the driver it belongs to.

### 3.2 Suggested Units

We suggest the **official units** of the SenML registry ([RFC 8428, Section 12.1](https://www.rfc-editor.org/rfc/rfc8428#section-12.1)): they make the messages understandable by any SenML software. With them, some values of the processed CSV must be **converted** before being sent.

| CSV column | Suggested SenML unit | Conversion | Comment |
|---|---|---|---|
| `Speed` (km/h) | `m/s` | `Speed / 3.6` | `km/h` is not a SenML unit: RFC 8798 lists it only as a *secondary unit* of `m/s`, and SenML version 10 does not allow secondary units. Example: 221.0 km/h → 61.389 m/s |
| `RPM` | `1/min` | none | The only registered unit for revolutions per minute. The registry marks it as not recommended for new implementations, but it is still an official unit |
| `nGear` | none | none | A gear number has no unit |
| `Throttle` (%) | `/` | `Throttle / 100` | SenML expresses fractions as ratios from 0 to 1 with the unit `/`. The `%` symbol exists in the registry but it is deprecated and, despite its name, it also means a ratio from 0 to 1. Example: 82.4% → 0.824 |
| `Brake` (0/1) | none | `1` → `true`, `0` → `false` | An on/off state is a boolean, and SenML has a boolean value |
| `LapNumber` | none | none | A lap number has no unit |
| `RelativeDistance` | `/` | none | Already a ratio from 0 to 1 |
| `X`, `Y`, `Z` (1/10 m) | `m` | value `/ 10` | SenML has no unit for tenths of a meter. Example: 9458.3 → 945.83 m |

Some values are less familiar than in Formula 1 broadcasts: speeds are in m/s (300 km/h ≈ 83.3 m/s) and the throttle is a number from 0 to 1. Converting them back to km/h or percentages, if needed, is a job for whoever *displays* the data (for example a dashboard), not for the device. The only exception is the CSV of a lap returned by the HTTP API (Section 6), which has the units of the processed dataset.

## 4. Events

The device notifies three events. Every notification says which driver it refers to and the `RaceTime` at which the event occurred, and carries the information of the table:

| Event | When | Information |
|---|---|---|
| Start of the race | When the replay starts | – |
| Lap completed | When the replay reaches the first sample of the next lap | The lap number and its lap time (`LapDuration`); the event occurs at the end of the lap (`LapStartTime + LapDuration`) |
| End of the race | When the replay reaches the last sample of the dataset | The number of completed laps |

The events are notified **as soon as they occur**. The last lap is notified as completed before the end of the race. Example: lap 14 is completed at `RaceTime` 1511.671 with a lap time of 85.828 s.

## 5. Data Collector & Manager

The **Data Collector & Manager** is the central service of the system. It:

- receives the telemetry and the events of all the drivers (Section 2);
- keeps the samples it receives, lap by lap;
- for each telemetry message, computes the **aggregated values** of its window: mean speed, mean RPM, mean throttle, fraction of the window with the brake applied, most frequent gear; every aggregate refers to its window;
- from the events, builds the state of the race and the list of the laps with their lap times;
- keeps the data in memory and makes them available through the HTTP API.

The address of the broker and the port of the HTTP API must be configurable without changing the code.

## 6. HTTP API

The Data Collector & Manager offers a **RESTful** HTTP API. The API is **read-only**: the data are written only by the devices, through MQTT. It offers these functionalities:

| # | Functionality | What the client obtains |
|---|---|---|
| F1 | State of the race of a driver | The driver, the car number, the status of the race (not started, running, finished), the race time, the current lap, the number of completed laps, the last lap and the best lap with their lap times, the latest telemetry aggregate |
| F2 | Laps of a driver | The completed laps and the lap in progress, in order, each with its number, start time and lap time (none while in progress) |
| F3 | One lap of a driver | One lap of F2, given its number |
| F4 | Telemetry of a completed lap | All the samples of the lap received by the Data Collector & Manager, in one of two formats chosen by the client: **SenML**, as the telemetry of the device (Section 3), or **CSV**, with the structure of the processed dataset ([DS.5.2](01-dataset.md#52-expected-output)): the same columns, in the same order, with the same units and decimals |
| F5 | Stats of a completed lap | The telemetry aggregates computed during the lap (Section 5), in SenML (Section 3) |

The telemetry (F4) and the stats (F5) of a lap are available only when the lap is **completed**: the lap in progress is part of F2 and F3, but its data are not returned until it ends. A lap in CSV can be opened with the tools used for the processed dataset, for example to compare it with the dataset or to plot it.

- A driver is identified by the three-letter abbreviation of the dataset (e.g. `ANT`): the dataset contains a single driver, so `ANT` is the only valid value. A lap is identified by its number (1, 2, …, 53).
- A request for a driver or a lap that does not exist, or for the telemetry or the stats of a lap that is not completed yet, gives an **error**, from which the client can tell which case it is.
- Every time outside the telemetry (lap times, race times) is given both **in seconds**, to be used by programs (sorting, comparisons, differences), and **formatted**, to be read by people.

## 7. User Interface

The **User Interface** is a program, based on **[matplotlib](https://matplotlib.org/)**, that shows the data of a race. It reads **one CSV file** with the structure of the processed dataset ([DS.5.2](01-dataset.md#52-expected-output)), which can be:

- the **whole race**, the processed dataset itself (`dataset/telemetry_processed.csv`);
- a **single lap**, for example the CSV of a lap returned by the HTTP API (F4, Section 6).

The same program must work with both, and the file to open must be chosen without changing the code. The User Interface reads files only: it does not talk to the MQTT broker or to the Data Collector & Manager.

It must show at least:

- the **position** of the car on the track, from `X` and `Y`;
- the **speed**, the **throttle** and the **brake** over time.

Everything else is free: other values (gear, RPM, `Z`, relative distance), the layout of the charts, the choice of the laps to show, an animation of the car along the track.

## 8. Left To The Design

The team decides, and writes in the design:

- the MQTT topics, the QoS levels, the retained messages and the client identifiers;
- the structure of the SenML messages: names of the measurements, use of the base fields, how the time of every sample is written, the units (Section 3.2 suggests them);
- the structure of the events;
- the resources of the HTTP API, their URIs, the status codes and the JSON representations, including the error messages and the format of the times;
- how the client of the HTTP API chooses between SenML and CSV;
- the MQTT broker to use (e.g. a local Eclipse Mosquitto instance, possibly in a container);
- the libraries and the frameworks (e.g. Flask or FastAPI for HTTP, Paho for MQTT);
- the User Interface beyond its minimum content: which charts, their layout, how the laps are chosen, whether the car is animated;
- the replay speed: real time or accelerated (useful to try the system, since the race lasts ~81 minutes);
- optional extension: an MQTT *Last Will* message of the device, so that the Data Collector & Manager is notified if the device disconnects unexpectedly.
