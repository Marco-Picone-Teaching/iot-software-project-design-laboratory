# 02 - Requirements

[← 01 - Open Questions And Answers](01-open-questions-and-answers.md) · [↑ F1 Telemetry](../README.md) · [03 - ADR Definition →](03-adr-definition.md)

## 1. Overview

### 1.1 Context And Goals

The system monitors the telemetry of a Formula 1 car during a race ([README](../README.md)). The car is **emulated** by a device that replays a real race dataset ([DS](../docs/01-dataset.md)), after it has been preprocessed ([DS.5](../docs/01-dataset.md#5-preprocessing)). The device publishes over MQTT the telemetry of the last time window and the events of the race; a **Data Collector & Manager** receives them, computes the mean values of each window, follows the race and its laps, and offers everything through an HTTP API ([FS](../docs/02-functional-specifications.md)). A **User Interface** shows the data of a race from a CSV file: the whole processed dataset, or a lap saved from the HTTP API.

### 1.2 Users And External Systems

| Who or what | Role | Source |
|---|---|---|
| Operator | Prepares the dataset, starts the programs, sets the settings | [DS.5](../docs/01-dataset.md#5-preprocessing), [OQ.10](01-open-questions-and-answers.md#10-drivers-and-identifiers) |
| Viewer | Looks at the data of a race with the User Interface, and chooses the file and the laps to show | [FS.7](../docs/02-functional-specifications.md#7-user-interface) |
| HTTP client | Reads the state of the race, the laps and their telemetry (e.g. `curl`, a browser) | [FS.6](../docs/02-functional-specifications.md#6-http-api) |
| MQTT broker | External system that delivers the messages of the device to the collector (e.g. Eclipse Mosquitto) | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt) |

### 1.3 Scope

In scope: the preprocessing of the dataset; one emulated device for each driver of the race (the dataset has one driver, `ANT`); one Data Collector & Manager; the HTTP API; the User Interface. What is excluded is listed in [REQ.6](#6-exclusions).

### 1.4 How To Read The Requirements

| Item | Meaning |
|---|---|
| ID | `FR-xx` functional, `QR-xx` quality, `CON-xx` constraint, `ASM-xx` assumption, `OUT-xx` exclusion. An ID is never reused nor renumbered |
| Source | Where the requirement comes from: a section of the specifications (e.g. `FS.4`), an answer of the teacher (e.g. `OQ.3`), or **Team** when the team raised it |
| Document references | `DS` [01 – Dataset](../docs/01-dataset.md), `FS` [02 – Functional Specifications](../docs/02-functional-specifications.md), `OQ` [Open Questions And Answers](01-open-questions-and-answers.md), `REQ` this document; the number after the dot is the section (e.g. `FS.3.1`) |
| Acceptance criterion | An observation that tells whether the requirement is met, without saying how it is built |

The requirements say **what** the system must do. **How** it does it is decided later, in the design: what the requirements leave open is listed in [REQ.7](#7-open-points-for-the-design).

## 2. Functional Requirements

### 2.1 Dataset Preprocessing

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-01 | A program turns the raw dataset into the processed CSV file with exactly the columns, rules and order of DS.5, and checks the result against the acceptance checks of DS.5.5, reporting each check that fails. | [DS.5](../docs/01-dataset.md#5-preprocessing) | The processed file has 36,453 rows, `RaceTime` from `0.0` to `4874.978`, and every acceptance check of DS.5.5 passes. |

### 2.2 Emulated Device

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-02 | The device emulates one driver, chosen when it starts, and replays the samples of that driver's processed dataset in order of `RaceTime`, at a replay speed set in the settings (1 = real time). | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [OQ.1](01-open-questions-and-answers.md#1-replay-speed), [OQ.10](01-open-questions-and-answers.md#10-drivers-and-identifiers) | At speed 1 a sample with `RaceTime` = 120.5 is replayed 120.5 s ± 1 s after the start; at speed 10, 12.05 s ± 1 s after the start. |
| FR-03 | Every second of race time the device publishes the telemetry of the window that has just ended, from `end - 1` included to `end` excluded. The windows do not overlap. An empty window is not published. | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt), [OQ.2](01-open-questions-and-answers.md#2-boundaries-of-a-time-window) | Every sample of the dataset is published exactly once; the messages cover `[0, 1)`, `[1, 2)`, … and a full replay publishes 4,873 messages (two windows have no samples). |
| FR-04 | The telemetry is a SenML pack with the units suggested by FS.3.2, from which every sample of the window can be rebuilt, with its `RaceTime` and its driver, using only the rules of SenML. Every sample of the window is sent, including both samples of a lap change. | [FS.3](../docs/02-functional-specifications.md#3-telemetry-format-senml), [OQ.4](01-open-questions-and-answers.md#4-duplicated-lap-boundary-samples), [OQ.13](01-open-questions-and-answers.md#13-samples-in-a-telemetry-pack) | A sample with `Speed` = 221.0 km/h is sent with a speed of 61.389 `m/s`; the window that contains the end of lap 14 contains both samples of `RaceTime` 1511.671, of lap 14 and of lap 15. |
| FR-05 | When the replay starts, the device notifies the start of the race, before any telemetry of the race. | [FS.4](../docs/02-functional-specifications.md#4-events) | The first message published by a replay is the notification of the start of the race. |
| FR-06 | For every completed lap, including the last one, the device notifies the lap number, its lap time (`LapDuration`) and the race time at which it ended, at most 1 s of race time after the end of the lap. | [FS.4](../docs/02-functional-specifications.md#4-events), [OQ.14](01-open-questions-and-answers.md#14-how-soon-is-a-lap-notified) | A full replay notifies 53 completed laps; lap 14 has a lap time of 85.828 s and ends at race time 1511.671. |
| FR-07 | After the last sample the device notifies the end of the race with the number of completed laps, and stops. | [FS.4](../docs/02-functional-specifications.md#4-events), [OQ.9](01-open-questions-and-answers.md#9-end-of-the-race) | The last notifications of a full replay are the completion of lap 53 and the end of the race with 53 completed laps; then the program ends. |

### 2.3 Data Collector & Manager

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-08 | The collector receives the telemetry and the events of every known driver through the broker, and knows the driver of every message. The known drivers are set in the settings. | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt), [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager), [OQ.10](01-open-questions-and-answers.md#10-drivers-and-identifiers) | With the device of `ANT` running, the race of `ANT` advances in the HTTP API. |
| FR-09 | For every telemetry message the collector computes one aggregate of its window: mean speed, mean RPM, mean throttle, fraction of the window with the brake applied, most frequent gear (the highest one in case of a tie). An instant is counted once, also when it appears in two samples. The aggregate reports the race time of the latest sample and the window duration of the system. | [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager), [OQ.4](01-open-questions-and-answers.md#4-duplicated-lap-boundary-samples), [OQ.5](01-open-questions-and-answers.md#5-computation-of-the-aggregates) | A window with samples at 100, 200 and 300 km/h gives a mean speed of 55.556 m/s; a window with gears 7, 7, 8, 8 gives gear 8. |
| FR-10 | The collector follows the race of each driver from its events and its telemetry: status, race time, current lap, completed laps with their lap times. It keeps the samples it receives, by lap. Every aggregate belongs to exactly one lap. | [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager), [OQ.3](01-open-questions-and-answers.md#3-a-window-across-a-lap-change), [OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector) | After a full replay the collector shows 53 completed laps, with the same lap times as the dataset. |
| FR-11 | A duplicated event changes nothing. | [OQ.8](01-open-questions-and-answers.md#8-duplicated-events) | Publishing twice the same notification of a completed lap leaves the number of completed laps unchanged. |
| FR-12 | A new race of a driver replaces the previous one: its laps, samples and aggregates are discarded. | [OQ.7](01-open-questions-and-answers.md#7-a-new-race) | After restarting the device, the list of the laps of the driver starts again from lap 1. |
| FR-13 | The collector discards and logs every wrong message: not JSON, not in the format of the messages, with a driver in the content that contradicts the driver it is published for, or of an unknown driver. | [OQ.11](01-open-questions-and-answers.md#11-wrong-messages) | A telemetry message published by hand for the driver `HAM` produces a log line and changes nothing. |

### 2.4 HTTP API

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-14 | The HTTP API returns the state of the race of a driver: driver, car number, status (not started, running, finished), race time, current lap, number of completed laps, last lap, best lap, latest aggregate as a SenML pack. | [FS.6](../docs/02-functional-specifications.md#6-http-api), [OQ.10](01-open-questions-and-answers.md#10-drivers-and-identifiers) | Before the device starts, the status of `ANT` is *not started*; after the end of the race it is *finished*. |
| FR-15 | The HTTP API returns the laps of a driver: the completed laps and the lap in progress, in lap order, each with its status, start time and lap time. | [FS.6](../docs/02-functional-specifications.md#6-http-api) | During lap 15 the list ends with lap 15, in progress and without a lap time. |
| FR-16 | The HTTP API returns one lap of the list, given its number. | [FS.6](../docs/02-functional-specifications.md#6-http-api) | Lap 14 has a lap time of 85.828 s. |
| FR-17 | The HTTP API returns all the samples of a completed lap received by the collector, in order of race time, in the format chosen by the client: one SenML pack, readable as the telemetry of FR-04, or CSV with the columns, order, units and decimals of the processed dataset (DS.5.2). | [FS.3](../docs/02-functional-specifications.md#3-telemetry-format-senml), [FS.6](../docs/02-functional-specifications.md#6-http-api), [OQ.13](01-open-questions-and-answers.md#13-samples-in-a-telemetry-pack), [OQ.15](01-open-questions-and-answers.md#15-telemetry-of-a-lap-in-csv) | After a full replay, the CSV of lap 14 is identical to the 641 rows of lap 14 of the processed dataset, with its header; the SenML pack of lap 14 has 641 samples. |
| FR-18 | Every lap time and race time outside the telemetry is returned both in seconds and formatted for people: `m:ss.sss` for a lap time, `h:mm:ss.sss` for a race time. | [FS.6](../docs/02-functional-specifications.md#6-http-api), Team | A lap time of 85.828 s is also returned as `1:25.828`; a race time of 1550.0 s as `0:25:50.000`. |
| FR-19 | A request for an unknown driver, for a lap that is not in the list of the laps, or for the telemetry or the stats of the lap in progress, gives the error of a resource that does not exist, with a JSON body that says what was not found. | [FS.6](../docs/02-functional-specifications.md#6-http-api), [OQ.12](01-open-questions-and-answers.md#12-errors-of-the-http-api) | The driver `HAM`, the driver `ant` and lap 60 of `ANT` give an error that names the driver or the lap; during lap 15, its telemetry and its stats give an error that says the lap is in progress. |
| FR-20 | The HTTP API returns the stats of a completed lap: its aggregates, oldest first, as one SenML pack, readable with the rules of SenML as the telemetry of FR-04. | [FS.3](../docs/02-functional-specifications.md#3-telemetry-format-senml), [FS.6](../docs/02-functional-specifications.md#6-http-api), [OQ.3](01-open-questions-and-answers.md#3-a-window-across-a-lap-change) | After a full replay, lap 14 (85.828 s) has 86 aggregates; the first one of lap 15 has `raceTime` 1511.979, the window `[1511, 1512)` that also contains the end of lap 14. |

### 2.5 User Interface

| ID | Requirement | Source | Acceptance criterion |
|---|---|---|---|
| FR-21 | The User Interface reads one CSV file with the structure of the processed dataset (DS.5.2): the whole race, or a completed lap returned by the HTTP API (FR-17). The file, and whether it is the whole race or a single lap, are given when the program is started, without changing the code. | [FS.7](../docs/02-functional-specifications.md#7-user-interface) | The same program shows the processed dataset and the CSV of lap 14 returned by the HTTP API; lap 14 looks the same from the two files. |
| FR-22 | The User Interface shows at least the position of the car from `X` and `Y`, and the speed, the throttle and the brake over time, in the units of the dataset: km/h, %, on/off. | [FS.7](../docs/02-functional-specifications.md#7-user-interface), [FS.3.2](../docs/02-functional-specifications.md#32-suggested-units) | On lap 14 the trajectory has the shape of the track; the speed goes over 300 km/h on the straights, and the brake is on before the corners. |
| FR-23 | A file that cannot be read, that does not have the columns of DS.5.2, or that is given as a single lap and contains more than one, stops the User Interface with a message that names the file and the reason; nothing is drawn. | [OQ.16](01-open-questions-and-answers.md#16-input-of-the-user-interface) | A missing file, a CSV with other columns, and the processed dataset given as a single lap each give a message and the exit code 1. |
| FR-24 | In a file of the whole race, the viewer chooses the laps to show: one lap, a range of laps, or all the laps. A file of a single lap is shown whole. | Team | Laps 14–16 of the processed dataset are 1,916 samples; lap 60 gives a message that there are no samples. |
| FR-25 | The position is shown in 3D, with the height `Z`, coloured by the race time; the charts over time mark every lap change. | Team | On the whole race, 52 lap changes are marked; the height can be told apart although it changes much less than `X` and `Y`. |
| FR-26 | On request, an animation moves the car along the trajectory at a chosen speed, with the lap, the time in the lap, the race time, the speed, the throttle and the brake of that moment. | Team | Lap 14 at speed 10 lasts about 9 s, and its label ends with lap time `1:25.8`. |
| FR-27 | On request, the picture is saved to a file (PNG, PDF, …) instead of being shown. | Team | The whole race saved as PNG gives a picture with the trajectory and the three charts. |

## 3. Quality Requirements

The characteristic is the one of ISO/IEC 25010; the verification says how the criterion is checked: **Demonstration** (by running the system), **Inspection** (by reading the code or the documents), **Analysis** (by measuring).

| ID | Characteristic | Requirement | Source | Verification | Acceptance criterion |
|---|---|---|---|---|---|
| QR-01 | Performance efficiency (time behavior) | At speed 1 the device publishes a telemetry message every second, without drifting; a lap is notified at most 1 s of race time after it ends. | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [FS.4](../docs/02-functional-specifications.md#4-events), [OQ.14](01-open-questions-and-answers.md#14-how-soon-is-a-lap-notified) | Analysis | After 10 minutes at speed 1, the latest telemetry message covers the race time of 600 s ± 1 s; the end of lap 14 (1511.671) is notified before the race time 1512.671. |
| QR-02 | Functional suitability (correctness) | The replay speed changes only how fast the messages are published, not their content. | [OQ.1](01-open-questions-and-answers.md#1-replay-speed) | Demonstration | The laps and lap times shown after a replay at speed 20 are the same as at speed 1. |
| QR-03 | Reliability (fault tolerance) | The order in which the programs are started does not matter, and a restarted broker is reached again by itself: a collector started late shows the race from the first message it receives. | [OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector) | Demonstration | With the collector started 2 minutes after the device, the current lap and the race time are shown within 2 s. |
| QR-04 | Maintainability (modifiability) | Broker address, replay speed, HTTP port and the drivers of the race are settings: changing them requires no change of the code. A missing or wrong setting stops the program at start-up, with the reason. | [OQ.10](01-open-questions-and-answers.md#10-drivers-and-identifiers) | Inspection, Demonstration | A negative replay speed in the settings stops the device at once with a message that names the setting. |
| QR-05 | Performance efficiency (capacity) | At speed 20 (20 messages per second), the collector computes an aggregate for every message. | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [FS.3](../docs/02-functional-specifications.md#3-telemetry-format-senml) | Demonstration | After a full replay, the number of aggregates of the driver is equal to the number of telemetry messages published. |
| QR-06 | Performance efficiency (time behavior) | The race time of the animation follows the clock: after t s of real time it is t × speed s after the first sample shown, also when a frame takes longer to draw than the time between two samples. | Team | Analysis | With the whole race at speed 10, where a frame takes about 180 ms, after 10 s of real time the label shows about 100 s after the start. |

## 4. Constraints

Imposed by the specifications, or by the laboratory: the team has no choice on them.

| ID | Constraint | Source |
|---|---|---|
| CON-01 | Python 3.12, one [uv](https://docs.astral.sh/uv/) project, `src/` layout, type hints, plain classes; the same stack as the IoT Software Project Design Playground. | [FS](../docs/02-functional-specifications.md), Team |
| CON-02 | MQTT with Paho and an MQTT broker (Mosquitto); HTTP with Flask and Flask-RESTful. | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt), Team |
| CON-03 | The device and the collector communicate only through an MQTT broker, with publish/subscribe; telemetry and events are two separate flows. | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt) |
| CON-04 | Telemetry in SenML JSON (RFC 8428), both in the messages and in the HTTP API, where the samples of a lap are also in CSV (DS.5.2); events, laps and races in JSON. | [FS.3](../docs/02-functional-specifications.md#3-telemetry-format-senml), [FS.4](../docs/02-functional-specifications.md#4-events) |
| CON-05 | The HTTP API is RESTful and read-only, with the functionalities F1–F5 of FS.6. | [FS.6](../docs/02-functional-specifications.md#6-http-api) |
| CON-06 | The collector keeps its data in memory. | [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager) |
| CON-07 | The device replays the processed CSV of DS.5; the raw dataset is never read by the device. | [DS.5](../docs/01-dataset.md#5-preprocessing), [FS.1](../docs/02-functional-specifications.md#1-emulated-device) |
| CON-08 | The User Interface is based on matplotlib and reads only files: it does not talk to the MQTT broker or to the HTTP API. | [FS.7](../docs/02-functional-specifications.md#7-user-interface) |

## 5. Assumptions

Facts taken as true without checking them; each one says what changes if it turns out to be false.

| ID | Assumption | Source | If it is false |
|---|---|---|---|
| ASM-01 | All the programs run on one computer or on an isolated network, and their clocks are synchronized. | Team | The absolute times of the telemetry of different computers cannot be compared; without isolation, authentication (OUT-03) becomes necessary. |
| ASM-02 | The broker is reachable without authentication at an address known to the programs. | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt) | The programs cannot connect; with authentication, the credentials become a setting. |
| ASM-03 | At most one device runs for each driver at the same time. | Team | Two replays of the same driver would continuously replace each other in the collector (FR-12). |
| ASM-04 | The processed dataset passes all the acceptance checks of DS.5.5. | [DS.5.5](../docs/01-dataset.md#55-acceptance-checks) | Laps and lap times shown by the collector are wrong; FR-01 reports the failed checks before the dataset is used. |
| ASM-05 | The Data Collector & Manager is started before the device, and keeps running for the whole race: it receives every message of the race, from the start. | Team | The collector still works ([OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector), QR-03), but the laps completed before it started are missing (OUT-04), and the first lap it completes has only the samples received after it started. |

## 6. Exclusions

| ID | Excluded from the laboratory | Source |
|---|---|---|
| OUT-01 | Saving the data across a restart of the collector | [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager), [OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector) |
| OUT-02 | A user interface that follows the race live, from the HTTP API or from MQTT: the User Interface reads files (CON-08) | [FS.7](../docs/02-functional-specifications.md#7-user-interface) |
| OUT-03 | Authentication and encryption (valid only under ASM-01) | Team |
| OUT-04 | The laps completed before the collector started (valid under OQ.6) | [OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector) |
| OUT-05 | The MQTT *Last Will* of the device (optional extension of FS.8) | [FS.8](../docs/02-functional-specifications.md#8-left-to-the-design) |

## 7. Open Points For The Design

The requirements fix **what** must happen; in several places they can be met in more than one way. These are the questions of **how** that the design must answer, with the requirements they come from. Some were explicitly left to the team by the teacher.

| # | How? | From |
|---|---|---|
| 7.1 | How does the device keep the rhythm of the replay, at any speed, with samples that arrive at irregular intervals? | FR-02, FR-03, FR-06, QR-01, QR-02 |
| 7.2 | To which lap does an aggregate belong, when its window contains a lap change? | FR-10, FR-14, FR-20 ([OQ.3](01-open-questions-and-answers.md#3-a-window-across-a-lap-change): left to the team) |
| 7.3 | How is an instant counted once, when the two samples of a lap change are both sent? | FR-04, FR-09 ([OQ.4](01-open-questions-and-answers.md#4-duplicated-lap-boundary-samples): left to the team) |
| 7.4 | Which mean of the samples: a plain mean, or a mean weighted by time? | FR-09 ([OQ.5](01-open-questions-and-answers.md#5-computation-of-the-aggregates): left to the team) |
| 7.5 | How does the collector recognize a race, a new race, and the start of a race that it did not see? | FR-10, FR-12, QR-03 ([OQ.7](01-open-questions-and-answers.md#7-a-new-race): left to the team) |
| 7.6 | How does a duplicated event change nothing? | FR-11 ([OQ.8](01-open-questions-and-answers.md#8-duplicated-events): left to the team) |
| 7.7 | Where and in which form are the settings written, and how is the identity of each device given? | FR-02, FR-08, QR-04 ([OQ.10](01-open-questions-and-answers.md#10-drivers-and-identifiers): left to the team) |
| 7.8 | What is the body of an error of the HTTP API? | FR-19 ([OQ.12](01-open-questions-and-answers.md#12-errors-of-the-http-api): left to the team) |
| 7.9 | On which topics, with which QoS and with which client identifiers are the telemetry and the events published? | FR-03, FR-05 – FR-08, QR-01, CON-03 ([FS.8](../docs/02-functional-specifications.md#8-left-to-the-design): left to the team) |
| 7.10 | How is a sample written in a SenML pack, so that it can be read with the rules of SenML only? | FR-04, FR-17, FR-20 ([OQ.13](01-open-questions-and-answers.md#13-samples-in-a-telemetry-pack): left to the team) |
| 7.11 | Which structure do the events have? | FR-05 – FR-07, CON-04 ([FS.8](../docs/02-functional-specifications.md#8-left-to-the-design): left to the team) |
| 7.12 | Which resources, URIs and representations does the HTTP API have? | FR-14 – FR-20, CON-05 ([FS.8](../docs/02-functional-specifications.md#8-left-to-the-design): left to the team) |
| 7.13 | How does the client of the HTTP API choose between SenML and CSV? | FR-17 ([FS.8](../docs/02-functional-specifications.md#8-left-to-the-design): left to the team) |
| 7.14 | How does the animation keep the chosen speed, when a frame takes longer to draw than the time between two samples? | FR-26, QR-06 (Team) |
| 7.15 | In which units does the User Interface keep the samples: those of the dataset, or those of the telemetry? | FR-21, FR-22 ([FS.3.2](../docs/02-functional-specifications.md#32-suggested-units)) |

---

[← 01 - Open Questions And Answers](01-open-questions-and-answers.md) · [↑ F1 Telemetry](../README.md) · [03 - ADR Definition →](03-adr-definition.md)
