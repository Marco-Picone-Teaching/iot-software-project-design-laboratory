# 01 - Open Questions And Answers

[↑ F1 Telemetry](../README.md) · [02 - Requirements →](02-requirements.md)

The questions that the team wrote while reading the specifications of the laboratory, [01 – Dataset](../docs/01-dataset.md) (**DS**) and [02 – Functional Specifications](../docs/02-functional-specifications.md) (**FS**), and the answers given by the teacher, who plays the role of the customer. A statement of the specifications becomes a question when it cannot be checked as it is written, or when it does not say what happens in a particular case. Some answers leave the choice to the team: they are marked **Left to the team**.

| Section | Question | From | Importance |
|---|---|---|---|
| [OQ.1](#1-replay-speed) | Must the race always be replayed in real time? | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [FS.8](../docs/02-functional-specifications.md#8-left-to-the-design) | Medium |
| [OQ.2](#2-boundaries-of-a-time-window) | Which samples belong to a time window, and what if a window has no samples? | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [DS.4](../docs/01-dataset.md#4-things-to-know) | High |
| [OQ.3](#3-a-window-across-a-lap-change) | To which lap does a window that contains a lap change belong? | [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager), [FS.6](../docs/02-functional-specifications.md#6-http-api) | Medium |
| [OQ.4](#4-duplicated-lap-boundary-samples) | Are the two samples of a lap change both sent, and both used? | [DS.5.3](../docs/01-dataset.md#53-rebuilding-the-race-time), [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager) | Medium |
| [OQ.5](#5-computation-of-the-aggregates) | How exactly are the aggregates computed, and which time do they report? | [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager), [FS.6](../docs/02-functional-specifications.md#6-http-api) | High |
| [OQ.6](#6-start-order-and-restart-of-the-collector) | What if the collector starts after the device, or restarts during the race? | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt), [FS.5](../docs/02-functional-specifications.md#5-data-collector--manager) | High |
| [OQ.7](#7-a-new-race) | What happens when the device is started again? | [FS.4](../docs/02-functional-specifications.md#4-events) | Medium |
| [OQ.8](#8-duplicated-events) | What if an event arrives twice? | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt) | High |
| [OQ.9](#9-end-of-the-race) | What do the device and the collector do when the race is over? | [FS.4](../docs/02-functional-specifications.md#4-events) | Medium |
| [OQ.10](#10-drivers-and-identifiers) | Which drivers does the collector know, and where are the settings? | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [FS.6](../docs/02-functional-specifications.md#6-http-api) | Medium |
| [OQ.11](#11-wrong-messages) | What is a *wrong* message, and what happens to it? | [FS.2](../docs/02-functional-specifications.md#2-communication-mqtt), [FS.3](../docs/02-functional-specifications.md#3-telemetry-format-senml), [FS.4](../docs/02-functional-specifications.md#4-events) | Medium |
| [OQ.12](#12-errors-of-the-http-api) | What does an error of the HTTP API contain? | [FS.6](../docs/02-functional-specifications.md#6-http-api) | Low |
| [OQ.13](#13-samples-in-a-telemetry-pack) | May the samples of a telemetry message be recognized by a convention of the team? | [FS.3.1](../docs/02-functional-specifications.md#31-content-of-the-telemetry), [DS.5.3](../docs/01-dataset.md#53-rebuilding-the-race-time) | High |
| [OQ.14](#14-how-soon-is-a-lap-notified) | How soon must a completed lap be notified? | [FS.1](../docs/02-functional-specifications.md#1-emulated-device), [FS.4](../docs/02-functional-specifications.md#4-events) | Medium |
| [OQ.15](#15-telemetry-of-a-lap-in-csv) | Where do the lap columns of the CSV come from, and what if a message was lost? | [FS.6](../docs/02-functional-specifications.md#6-http-api), [DS.5.2](../docs/01-dataset.md#52-expected-output) | High |
| [OQ.16](#16-input-of-the-user-interface) | What does the User Interface do with a wrong file, with a gap in the samples, and with which time axis? | [FS.7](../docs/02-functional-specifications.md#7-user-interface) | Medium |

**Importance**: *High* when a wrong guess would change the interfaces or the results returned to the clients, and would be expensive to fix later; *Medium* when it changes a behavior that can be corrected locally; *Low* when it only changes a detail of a message.

## 1. Replay Speed

**Question.** FS.1 says that the race is replayed in real time, and FS.8 leaves the replay speed to the design. Must a replay always last 81 minutes?

**Why it matters.** Running the whole race in real time to check that every lap is reported takes more than an hour. If the speed can change, it must be clear what changes with it: the messages, or only how fast they arrive.

**Answer.**
> The replay speed is a **setting**: 1 is real time (the default), 10 replays the race ten times faster. The speed must not change **what** is sent, only **how fast**: the second of the telemetry is a second of race time, so at any speed the device sends the same messages, with the same content, in the same order.

## 2. Boundaries Of A Time Window

**Question.** Which samples does a window of 1 s contain exactly? What about a sample exactly on the border of two windows, and a window with no samples?

**Why it matters.** FS.1 asks that every sample is sent once: without a precise rule a sample on the border can be sent twice, or never. DS.4 says that two consecutive samples can be up to 1.24 s apart, so a 1 s window can be empty.

**Answer.**
> The windows follow one another from the start of the race: `[0, 1)`, `[1, 2)`, `[2, 3)`, …, with the start included and the end excluded. The window that ends at `end` is sent when the replay reaches the race time `end`. A sample exactly on the end of a window belongs to the next one, so every sample is sent exactly once. If a window has **no samples**, nothing is sent.

## 3. A Window Across A Lap Change

**Question.** FS.6 returns the stats of a lap (F5), and shows the current lap and the latest telemetry aggregate (F1). A window can contain the end of a lap and the start of the next one: to which lap does its aggregate belong?

**Why it matters.** Once per lap, a window crosses the lap change, about one aggregate out of 86: the choice decides which stats each lap shows, and which lap the API shows as current when that aggregate arrives.

**Answer.**
> **Left to the team.** Every aggregate must belong to exactly one lap, and the rule must be written in the design.

## 4. Duplicated Lap Boundary Samples

**Question.** DS.5.3 keeps both samples of every lap change, with the same `RaceTime`. Does the device send both? Does the collector use both in the means?

**Why it matters.** If both are used, the instant of the finish line weighs twice in the means of its window.

**Answer.**
> The device sends **every** sample of the processed file: no data is lost on the way. How the collector treats the two samples is **left to the team**, but an instant must not be counted twice in a mean.

## 5. Computation Of The Aggregates

**Question.** FS.5 lists the aggregates (mean speed, RPM and throttle, fraction of time under braking, most frequent gear). Are the means of the samples, or weighted by the time between them? What if two gears are equally frequent? Which time does an aggregate report?

**Why it matters.** The samples are irregular (DS.4): a mean of the samples and a mean weighted by time give different results, and two teams would return different values for the same window.

**Answer.**
> The kind of mean is **left to the team**, and it must be written in the design. If two or more gears are equally frequent, the aggregate reports the **highest** one. An aggregate reports, as its time, the race time of the **latest sample** of its window.

## 6. Start Order And Restart Of The Collector

**Question.** What must the collector show if it is started while the race is already running? What must survive a restart of the collector?

**Why it matters.** With MQTT the device does not know whether anyone is listening: a collector started late misses the start of the race and the laps already completed.

**Answer.**
> The order of the start must not matter. A collector started late shows the race **from the moment it starts**: the current state as soon as the first telemetry arrives, and the laps completed from then on. It is acceptable that the laps completed before are missing. The data are kept in memory (FS.5): after a restart of the collector they are lost, and this is accepted for the laboratory.

## 7. A New Race

**Question.** What happens when the device is stopped and started again, or a second replay of the same race is started?

**Why it matters.** Without a rule the collector would mix the laps of two replays: lap 3 of the first replay and lap 3 of the second one.

**Answer.**
> Every start of the device is a **new race** for that driver, and it **replaces** the previous one in the collector. How the collector recognizes a new race is **left to the team**.

## 8. Duplicated Events

**Question.** FS.2 says that a notification of a completed lap must never be lost. MQTT can guarantee it only with a delivery *at least once* (QoS 1), which may deliver a message twice. What must the collector do with a duplicated event?

**Why it matters.** A lap completed counted twice would add a lap that does not exist, or change the number of completed laps.

**Answer.**
> A duplicated event must change **nothing**: the result must be the same as if it had arrived once. How is **left to the team**.

## 9. End Of The Race

**Question.** What does the device do after the last sample? What does the collector show afterwards?

**Why it matters.** FS.4 asks to notify the end of the race, but not what happens next.

**Answer.**
> After the last sample the device notifies the last lap as completed, then the end of the race, and it stops. The collector keeps showing the race, with status `finished`, until it is restarted or a new race of the same driver starts.

## 10. Drivers And Identifiers

**Question.** For FS.6 a driver that does not exist gives an error. Which drivers exist for the collector: only the ones whose messages have arrived? Is `ant` the same as `ANT`? Where are the settings of the programs written?

**Why it matters.** FS.6 lists the status *not started*, which can be returned only for a driver known before any message arrives.

**Answer.**
> The drivers of the race are **known in advance**: they are a setting, with their car number and their dataset. A known driver whose race has not started yet has status *not started*; any other identifier gives an error, and the messages of unknown drivers are discarded. Identifiers are written exactly as in the dataset, in capital letters: `ant` is not `ANT`. Where and how the settings are written is **left to the team**; changing a setting must not require changing the code.

## 11. Wrong Messages

**Question.** What is a *wrong* message, and what happens to it?

**Why it matters.** The collector receives everything that is published for the telemetry and the events: a wrong message must not stop it, nor change the data shown.

**Answer.**
> A message is wrong when it is not valid JSON, when it does not follow the format of the messages fixed in the design (missing fields, unknown names, units or event types), when the driver in the content contradicts the driver it is published for, or when the driver is unknown. A wrong message is **discarded and logged**, and the collector goes on.

## 12. Errors Of The HTTP API

**Question.** FS.6 says that a client must tell a missing driver from a missing lap, and from a lap that is not completed yet. In which form is an error returned?

**Why it matters.** A client must recognize an error without reading a page written for people.

**Answer.**
> With the status code of HTTP for a resource that does not exist, also for the telemetry and the stats of a lap in progress, which do not exist until the lap ends; and a JSON object with a message that says what was not found (the driver, the lap, or the data of a lap in progress). The exact form is **left to the team**.

## 13. Samples In A Telemetry Pack

**Question.** FS.3.1 asks that a receiver rebuilds every sample of a telemetry message, with its `RaceTime`. A message contains all the samples of a window, each made of several SenML records. May the records of a sample be recognized by a convention of the team, for example "every sample is made of 10 consecutive records"? At every lap change two samples have the same `RaceTime` (DS.5.3), so their records cannot be told apart by their time alone.

**Why it matters.** It decides the structure of every telemetry message, and of the telemetry returned by the HTTP API. A convention of the team is invisible to a receiver that knows only SenML: the messages would be SenML in their syntax, but readable only by the programs of the laboratory.

**Answer.**
> The rules of SenML must be enough: a receiver that knows only RFC 8428 must find the time of every measurement from the base fields and the fields of the record, as SenML defines them, and the race time of every sample must be readable in the message. A sample must not need the position of its records to be understood, where SenML has a field to say it. How the samples are written is **left to the team**.

## 14. How Soon Is A Lap Notified

**Question.** FS.4 asks that a completed lap is notified *as soon as* it occurs. The samples are replayed one by one, but they are 7–8 per second and irregular (DS.4): must the lap be notified at the exact race time of its end, or is a small delay accepted? How large?

**Why it matters.** A notification at the exact instant needs a wait for every lap change; a tolerance lets the device check the laps at a regular rhythm, for example with the telemetry. Without a number, "as soon as" cannot be checked.

**Answer.**
> A completed lap must be notified at most **1 s of race time** after its end (`LapStartTime + LapDuration`), at any replay speed. The notification still reports the exact end of the lap as its `RaceTime`.

## 15. Telemetry Of A Lap In CSV

**Question.** FS.6 asks the samples of a completed lap also in CSV, with the structure of the processed dataset (DS.5.2). The telemetry does not carry `LapStartTime`, `LapElapsedTime` and `LapDuration` (FS.3.1): where do they come from? And if a telemetry message was lost?

**Why it matters.** A CSV with the structure of the dataset is expected to be comparable with it: a guessed value would look like a real one.

**Answer.**
> The lap columns describe the lap **as the collector knows it** (F3): `LapStartTime` is its start, `LapDuration` its lap time, `LapElapsedTime` is `RaceTime − LapStartTime`. The lap is completed, so the notification of its end gives both its lap time and its start: no value is ever missing. The CSV contains the samples that the collector received: a lost message leaves a gap, as FS.2 accepts. The two samples of a lap change are both there, each in its own lap, as in the dataset. For a completed lap whose messages all arrived, the CSV must be **identical** to the rows of that lap in the processed dataset, with the same header.

## 16. Input Of The User Interface

**Question.** FS.7 says that the User Interface reads one CSV file with the structure of DS.5.2, the whole race or a single lap. What if the file given is not such a file? A lap saved from the HTTP API can have a gap, where a telemetry message was lost (OQ.15): how is it shown? And is the time axis the race time or the time in the lap?

**Why it matters.** The person who opens a wrong file must understand why nothing is shown, rather than read a Python error. A gap drawn as if the data were there can be mistaken for real data.

**Answer.**
> A file that cannot be read, or that does not have the columns of DS.5.2, stops the program with a message that says which file and why; nothing is drawn. How a gap is shown (joined, broken, marked) and which time axis is used are **left to the team**: a gap is rare, at most one message of about 1 s, and the data of the dataset have none.

---

[↑ F1 Telemetry](../README.md) · [02 - Requirements →](02-requirements.md)
