# 08 - Implementation Plan

[← 07 - Software Design](07-software-design.md) · [↑ F1 Telemetry](../README.md)

The system is built in phases, in this order. Each phase ends with programs that run and can be checked by hand: with the logs, with `mosquitto_sub`, with `curl`, or by looking at the window of the User Interface.

## 1. Phases

| Phase | Component | What is implemented | Depends on |
|---|---|---|---|
| 1 | Preprocessor | Processed dataset and acceptance checks | — |
| 2 | Car Telemetry Device | Replay and telemetry | 1 |
| 3 | Car Telemetry Device | Events of the race | 2 |
| 4 | Data Collector & Manager | Aggregates and races | 2, 3 |
| 5 | Data Collector & Manager | HTTP API | 4 |
| 6 | User Interface | Reading a CSV file, charts, animation | 1 (and 5 for a lap saved from the HTTP API) |
| 7 | Whole system | Robustness, restarts and capacity | 5 |

## 2. Description Of The Phases

### 2.1 Preprocessor: Processed Dataset And Acceptance Checks

- The preprocessor rebuilds the race time and writes the 14 columns of DS.5.2, keeping every row.
- It checks the result against DS.5.5 and reports every failed check.
- Check: 36,453 rows, `RaceTime` from `0.0` to `4874.978`, lap 2 starts at `95.628`, lap 53 at `4791.474`.

**Folders:** `dataset`, `process` · **Requirements:** FR-01, CON-07

### 2.2 Car Telemetry Device: Replay And Telemetry

- The settings are read from `config.json`; the driver is given on the command line.
- The device loads the processed dataset, waits for the broker, and replays the race on the grid of ADR-0001.
- Every second of race time it publishes the window `[end - 1, end)` as a SenML pack, with QoS 0.
- Check with `mosquitto_sub -t 'f1/drivers/+/telemetry'`: one message per second at speed 1, the times of the samples inside the window, no sample in two messages, the units of CTR.1.1; the same messages, faster, at speed 20.

**Folders:** `model`, `config`, `dataset`, `codec`, `device`, `mqtt`, `process` ·
**Requirements:** FR-02, FR-03, FR-04, QR-01, QR-02, QR-04

### 2.3 Car Telemetry Device: Events Of The Race

- `SESSION_STARTED` before the first telemetry, with the same race start time as `bt − raceTime` of every block of the telemetry.
- `LAP_COMPLETED` for every lap, with the lap time and the end of the lap from the dataset, at most 1 s of race time after the end of the lap, and before the telemetry of the same send.
- `LAP_COMPLETED` of the last lap and `SESSION_ENDED` at the end; then the device stops.
- Check with `mosquitto_sub -t 'f1/drivers/+/events'`: 53 `LAP_COMPLETED`; lap 14 with `lapTime` 85.828 and `raceTime` 1511.671.

**Folders:** `model`, `codec`, `device`, `mqtt` · **Requirements:** FR-05, FR-06, FR-07

### 2.4 Data Collector & Manager: Aggregates And Races

- The collector subscribes to the telemetry and the events of every driver, with the known drivers from `config.json`.
- For every telemetry message it keeps the samples, by lap, and computes the aggregate of the window (ADR-0002, ADR-0003, ADR-0004).
- It follows the race of each driver from the events and the telemetry (ADR-0005, ADR-0006): new race, duplicated events.
- It discards and logs every wrong message.
- Check with the logs: one line per event; a message published by hand with `mosquitto_pub` on `f1/drivers/HAM/telemetry` is discarded with a reason.

**Folders:** `model`, `codec`, `collector`, `mqtt`, `process` ·
**Requirements:** FR-08, FR-09, FR-10, FR-11, FR-12, FR-13

### 2.5 Data Collector & Manager: HTTP API

- The five read-only resources of CTR.3, with times in seconds and formatted.
- The telemetry of a lap in SenML or CSV, chosen with `Accept` (ADR-0010, CTR.1.9); the stats of a lap in SenML.
- `404` for an unknown driver, a lap not in the list, the telemetry or the stats of the lap in progress, or an unknown address; `405` for every method other than GET; `406` for the telemetry of a lap in a format that is neither SenML nor CSV.
- Check with `curl` during and after a replay: the race advances, the laps end with the lap in progress, lap 14 is `1:25.828`, `/drivers/HAM/race`, `/drivers/ant/race`, `/drivers/ANT/laps/60` and, during the replay, the telemetry and the stats of the lap in progress give `404`. After the replay, the CSV of lap 14 is identical to its rows of the processed dataset: `curl -H 'Accept: text/csv' …/laps/14/telemetry | diff - <(head -1 telemetry_processed.csv; grep -E '^[^,]+,14,' telemetry_processed.csv)`.

**Folders:** `codec`, `collector`, `http`, `process` ·
**Requirements:** FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20, CON-05

### 2.6 User Interface: Reading A CSV File, Charts, Animation

- The program reads the file given with `-f`, of the kind given with `-t` (`race` or `lap`), checks its header and keeps the samples of the chosen laps, which can be chosen only in a file of the whole race (C-08).
- It draws the trajectory in 3D and speed, throttle and brake over the race time, with the lap changes; it saves the picture to a file on request.
- On request it animates the car, with the time that follows the clock (ADR-0011).
- It does not depend on the broker nor on the collector: it can be built right after phase 1, with the processed dataset.
- Check: the whole race shows 36,453 samples and 52 lap changes; laps 14–16 are 1,916 samples; lap 14 at speed 10 lasts about 9 s; the whole race at speed 10 runs at the same pace although its frames are slower. The CSV of lap 14 saved with `curl` (phase 5) gives the same picture as lap 14 of the processed dataset. A missing file, a file with other columns, lap 60, and the processed dataset given as type `lap` each give a message and the exit code 1.

**Folders:** `ui`, `process` · **Requirements:** FR-21 – FR-27, QR-06, CON-08

### 2.7 Whole System: Robustness, Restarts And Capacity

- The programs can be started in any order; a stopped and restarted broker is reached again by itself.
- A collector started during a race shows the race from the first message it receives.
- A device restarted during a race starts a new race in the collector.
- A full replay at speed 20 gives the same laps and lap times as at speed 1.
- A full replay at speed 20: 4,873 telemetry messages, one aggregate for each.

**Folders:** all · **Requirements:** QR-02, QR-03, QR-05

---

[← 07 - Software Design](07-software-design.md) · [↑ F1 Telemetry](../README.md)
