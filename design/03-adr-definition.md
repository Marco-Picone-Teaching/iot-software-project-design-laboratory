# 03 - ADR Definition

[← 02 - Requirements](02-requirements.md) · [↑ F1 Telemetry](../README.md) · [ADR-0001 →](adr/ADR-0001.md) · [04 - Architecture →](04-architecture.md)

This document takes the open points of [REQ.7](02-requirements.md#7-open-points-for-the-design), the questions of **how** that the requirements leave open, and defines for each one the **decision** to take. For each open point it gives the question, the requirements it comes from, why it needs a decision, and the **ADR** (Architecture Decision Record) that answers it.

An open point needs an ADR when there are **several reasonable ways** to answer it, and the choice is **expensive to change later**: it affects more than one part of the system, an interface used by others, or the results returned to the clients. When there is only one reasonable way, or the choice can be changed in one place, a short note in the design is enough: [REQ.7.8](02-requirements.md#7-open-points-for-the-design), [REQ.7.11](02-requirements.md#7-open-points-for-the-design) and [REQ.7.12](02-requirements.md#7-open-points-for-the-design) are such cases.

## 1. Summary

| Open point | Question | ADR |
|---|---|---|
| [REQ.7.1](02-requirements.md#7-open-points-for-the-design) | How does the device keep the rhythm of the replay? | [ADR-0001](adr/ADR-0001.md) |
| [REQ.7.2](02-requirements.md#7-open-points-for-the-design) | To which lap does an aggregate belong? | [ADR-0002](adr/ADR-0002.md) |
| [REQ.7.3](02-requirements.md#7-open-points-for-the-design) | How is an instant counted once? | [ADR-0003](adr/ADR-0003.md) |
| [REQ.7.4](02-requirements.md#7-open-points-for-the-design) | Which mean of the samples? | [ADR-0004](adr/ADR-0004.md) |
| [REQ.7.5](02-requirements.md#7-open-points-for-the-design) | How does the collector recognize a race, and a new race? | [ADR-0005](adr/ADR-0005.md) |
| [REQ.7.6](02-requirements.md#7-open-points-for-the-design) | How does a duplicated event change nothing? | [ADR-0006](adr/ADR-0006.md) |
| [REQ.7.7](02-requirements.md#7-open-points-for-the-design) | Where are the settings, and how is the identity of each device given? | [ADR-0007](adr/ADR-0007.md) |
| [REQ.7.8](02-requirements.md#7-open-points-for-the-design) | What is the body of an error of the HTTP API? | No ADR |
| [REQ.7.9](02-requirements.md#7-open-points-for-the-design) | On which topics, with which QoS and client identifiers are telemetry and events published? | [ADR-0008](adr/ADR-0008.md) |
| [REQ.7.10](02-requirements.md#7-open-points-for-the-design) | How is a sample written in a SenML pack? | [ADR-0009](adr/ADR-0009.md) |
| [REQ.7.11](02-requirements.md#7-open-points-for-the-design) | Which structure do the events have? | No ADR |
| [REQ.7.12](02-requirements.md#7-open-points-for-the-design) | Which resources, URIs and representations does the HTTP API have? | No ADR |
| [REQ.7.13](02-requirements.md#7-open-points-for-the-design) | How does the client choose between SenML and CSV? | [ADR-0010](adr/ADR-0010.md) |
| [REQ.7.14](02-requirements.md#7-open-points-for-the-design) | How does the animation keep the chosen speed? | [ADR-0011](adr/ADR-0011.md) |
| [REQ.7.15](02-requirements.md#7-open-points-for-the-design) | In which units does the User Interface keep the samples? | [ADR-0012](adr/ADR-0012.md) |

## 2. How An ADR Is Written

Each ADR is a file in the folder [adr](adr/), and has the same four sections. It refers only to the documents written before it: DS, FS, OQ, REQ, this document, and the ADRs with a lower number.

| Section | Content |
|---|---|
| 1. Context | The open point, the requirements involved, and the facts that make the choice difficult |
| 2. Alternatives | Every reasonable way of answering, each with its advantages (+) and its disadvantages (-) |
| 3. Decision | The chosen alternative, and why it is better than the others **for this system** |
| 4. Consequences | What the decision makes easier (+) and what it makes harder (-): the price accepted |

At the top, each ADR gives its **status** (*Accepted* when the decision is in force), the open point it **answers** and the **requirements** involved. A decision is not deleted when it changes: a new ADR replaces it.

## 3. Rhythm Of The Replay

**Question.** How does the device publish a window every second of race time, and notice the completed laps in time, at any replay speed, when the samples of the dataset are 1 ms to 1.24 s apart?

**From.** FR-02, FR-03, FR-06, QR-01, QR-02; [OQ.14](01-open-questions-and-answers.md#14-how-soon-is-a-lap-notified) (a lap within 1 s).

**Why a decision.** The samples are 7–8 per second, at irregular intervals ([DS.4](../docs/01-dataset.md#4-things-to-know)). Waiting for each sample, or measuring the time at every send, gives windows that depend on how fast the computer is, and a rhythm that drifts. The choice shapes the whole device, and the content of every message.

**ADR.** [ADR-0001](adr/ADR-0001.md)

## 4. Lap Of An Aggregate

**Question.** To which lap does an aggregate belong, when its window contains the end of a lap and the start of the next one?

**From.** FR-10, FR-14, FR-20; [OQ.3](01-open-questions-and-answers.md#3-a-window-across-a-lap-change), left to the team.

**Why a decision.** The choice decides what `/laps/{lapNumber}/stats` returns for every lap, the current lap shown by the API, and whether an aggregate can be split: it changes the results seen by the clients.

**ADR.** [ADR-0002](adr/ADR-0002.md)

## 5. Duplicated Lap Boundary Samples

**Question.** The device sends both samples of a lap change, with the same `RaceTime` (FR-04). How is that instant counted once in the aggregates?

**From.** FR-04, FR-09; [OQ.4](01-open-questions-and-answers.md#4-duplicated-lap-boundary-samples), left to the team.

**Why a decision.** The two samples could be removed by the device, by the collector, or kept: the choice changes the messages or the aggregates.

**ADR.** [ADR-0003](adr/ADR-0003.md)

## 6. Kind Of Mean

**Question.** Is a mean of the window the plain mean of its samples, or a mean weighted by the time between them?

**From.** FR-09; [OQ.5](01-open-questions-and-answers.md#5-computation-of-the-aggregates), left to the team.

**Why a decision.** With irregular samples the two means differ, and every value returned by the API depends on the choice.

**ADR.** [ADR-0004](adr/ADR-0004.md)

## 7. Identity Of A Race

**Question.** How does the collector know which race a message belongs to, recognize a new race of the same driver, and learn the start of a race that it did not see?

**From.** FR-10, FR-12, QR-03; [OQ.6](01-open-questions-and-answers.md#6-start-order-and-restart-of-the-collector), [OQ.7](01-open-questions-and-answers.md#7-a-new-race), left to the team.

**Why a decision.** A collector started late never receives the start of the race; a restarted device publishes laps with the same numbers as before. Without an identity of the race, the collector mixes two replays or loses the current one.

**ADR.** [ADR-0005](adr/ADR-0005.md)

## 8. Duplicated Events

**Question.** How does the collector make a duplicated event change nothing?

**From.** FR-11; [OQ.8](01-open-questions-and-answers.md#8-duplicated-events), left to the team.

**Why a decision.** It can be solved in the protocol (QoS 2), in the messages (an identifier for each event) or in the collector: the first costs more messages for every event, the second changes the structure of every event, the third changes how the collector applies them.

**ADR.** [ADR-0006](adr/ADR-0006.md)

## 9. Settings And Identity Of The Devices

**Question.** Where and in which form are the settings written, and how is the identity of each device (its driver) given?

**From.** FR-02, FR-08, QR-04; [OQ.10](01-open-questions-and-answers.md#10-drivers-and-identifiers), left to the team.

**Why a decision.** The settings are read by every program; the known drivers must be the same for the device and the collector; a device of another driver must not need a new file.

**ADR.** [ADR-0007](adr/ADR-0007.md)

## 10. Body Of An HTTP Error

**Question.** What is the body of an error of the HTTP API?

**From.** FR-19; [OQ.12](01-open-questions-and-answers.md#12-errors-of-the-http-api), left to the team.

**No ADR.** There is one reasonable answer, and it lives in one place, the HTTP interface: a JSON object `{"error": "<message>"}`, whose message names the driver or the lap that was not found. It is fixed in the contracts.


## 11. Channels And Delivery On MQTT

**Question.** On which topics are the telemetry and the events published, with which QoS, retained or not, and with which client identifiers?

**From.** FR-03, FR-05 – FR-08, QR-01, CON-03; [FS.8](../docs/02-functional-specifications.md#8-left-to-the-design), left to the team.

**Why a decision.** The topics are the interface between the device, the collector and any future consumer: changing them later changes every program. The QoS decides which messages can be lost or duplicated, and therefore what the collector must tolerate.

**ADR.** [ADR-0008](adr/ADR-0008.md)

## 12. Samples In A SenML Pack

**Question.** How is a sample written in a SenML pack, so that every sample, with its `RaceTime` and its driver, can be read with the rules of SenML only? How are the aggregates of the HTTP API written?

**From.** FR-04, FR-17, FR-20, CON-04; [OQ.13](01-open-questions-and-answers.md#13-samples-in-a-telemetry-pack), left to the team.

**Why a decision.** SenML can carry the same data in several structures: base fields once or in every group, times in the base or in every record. The structure is read by every receiver, and the collector must recognize from it the race of every message (REQ.7.5).

**ADR.** [ADR-0009](adr/ADR-0009.md)

## 13. Structure Of The Events

**Question.** How is an event written?

**From.** FR-05 – FR-07, CON-04; [FS.8](../docs/02-functional-specifications.md#8-left-to-the-design), left to the team.

**No ADR.** FS.4 already lists what every event carries; a JSON object with the type of the event, the driver, the race time and the data of that type is the plain way of writing it. It is fixed in the contracts.

## 14. Resources Of The HTTP API

**Question.** Which resources, URIs, status codes and representations does the HTTP API have?

**From.** FR-14 – FR-20, CON-05; [FS.8](../docs/02-functional-specifications.md#8-left-to-the-design), left to the team.

**No ADR.** The functionalities of FS.6 map one by one onto resources: the race of a driver (F1), the collection of its laps (F2), one lap (F3), the telemetry of one lap (F4), the stats of one lap (F5); the laps belong to a driver, so their URIs are nested under it. The URIs, the representations and the errors are fixed in the contracts, and the classes that serve them in the software design.

## 15. Format Of The Telemetry Of A Lap

**Question.** How does the client of the HTTP API choose between the telemetry of a lap in SenML and in CSV?

**From.** FR-17, CON-05; [FS.8](../docs/02-functional-specifications.md#8-left-to-the-design), left to the team.

**Why a decision.** HTTP offers several ways: one URI for each format, a parameter in the URI, or a header of the request. The choice is part of the interface used by every client, and decides whether the two formats are one resource or two.

**ADR.** [ADR-0010](adr/ADR-0010.md)

## 16. Rhythm Of The Animation

**Question.** How does the animation of the User Interface keep the chosen speed, when a frame takes longer to draw than the time between two samples?

**From.** FR-26, QR-06; Team.

**Why a decision.** The samples are about 0.13 s apart, a frame of the whole race takes about 0.18 s to draw: an animation that shows the next sample at every frame is slower than the chosen speed, and the slower the more data it shows. The choice decides what the viewer sees, how the time of the animation is computed, and how the frames are drawn.

**ADR.** [ADR-0011](adr/ADR-0011.md)

## 17. Units Of The User Interface

**Question.** In which units does the User Interface keep the samples it shows: those of the dataset (km/h, %, 1/10 m), or those of the telemetry (m/s, ratio, m)?

**From.** FR-21, FR-22; [FS.3.2](../docs/02-functional-specifications.md#32-suggested-units).

**Why a decision.** The system already has a class for a sample, in the units of the telemetry; the User Interface reads files in the units of the dataset and shows values to people. Reusing the class shares the code, but every value would be converted twice; a model of its own adds a class. The choice decides which parts of the code the User Interface depends on.

**ADR.** [ADR-0012](adr/ADR-0012.md)

---

[← 02 - Requirements](02-requirements.md) · [↑ F1 Telemetry](../README.md) · [ADR-0001 →](adr/ADR-0001.md) · [04 - Architecture →](04-architecture.md)
