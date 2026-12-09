# F1 Telemetry – Implementation

[↑ F1 Telemetry](../README.md)

The reference implementation of the laboratory, to compare with the work of a team after the laboratory. It is **one** possible solution: the design documents explain every choice, and a different choice, well motivated, is equally valid.

## 1. What It Contains

This folder is a [uv](https://docs.astral.sh/uv/) project: `pyproject.toml`, `uv.lock`, `.python-version`, the settings `config.json` and the code in `src/`.

| Part | Where | Laboratory step |
|---|---|---|
| Preprocessing of the dataset | `src/f1_telemetry/dataset/`, `src/f1_telemetry/process/preprocess_process.py` | Preparation (P3) |
| Design documents | [design/](../design/) | Phase 1 – Design |
| Code of the system | `src/f1_telemetry/` | Phase 2 – Implementation |
| User Interface | `src/f1_telemetry/ui/`, `src/f1_telemetry/process/ui_process.py` | Phase 2 – Implementation (I5) |
| Settings | `config.json` | Phase 2 – Implementation |

### 1.1 Design Documents

| # | Document | Content |
|---|---|---|
| 01 | [Open Questions And Answers](../design/01-open-questions-and-answers.md) | What the specifications leave open, and the answers |
| 02 | [Requirements](../design/02-requirements.md) | Functional and quality requirements, constraints, assumptions, exclusions |
| 03 | [ADR Definition](../design/03-adr-definition.md) | The decisions to take, and where they are taken |
| – | [ADR-0001](../design/adr/ADR-0001.md) … [ADR-0012](../design/adr/ADR-0012.md) | Replay grid, lap of an aggregate, duplicated instants, means, race identity, events as facts, configuration, MQTT topics and QoS, SenML blocks, SenML or CSV, animation on the clock, units of the User Interface |
| 04 | [Architecture](../design/04-architecture.md) | Components and main scenarios, User Interface included |
| 05 | [Data Model](../design/05-data-model.md) | Entities, ownership, life of a race |
| 06 | [Contracts](../design/06-contracts.md) | Every MQTT and HTTP exchange, and the input of the User Interface, exactly |
| 07 | [Software Design](../design/07-software-design.md) | Packages, classes, interactions, REST resources |
| 08 | [Implementation Plan](../design/08-implementation-plan.md) | The phases of the implementation |

## 2. Prerequisites

- [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 and the dependencies by itself).
- An MQTT broker on `localhost:1883`, for example Mosquitto with Docker:

```bash
docker run --rm -p 1883:1883 eclipse-mosquitto:2 mosquitto -c /mosquitto-no-auth.conf
```

## 3. Running The System

The demo assumes that the dataset has **already been preprocessed**: the device and the User Interface read the processed dataset `../dataset/telemetry_processed.csv` (step P3 of the laboratory), and nothing in this section writes it. The device does not take the file on the command line: it reads the dataset of the driver given with `--driver` from `config.json` (`drivers.ANT.dataset`, [ADR-0007](../design/adr/ADR-0007.md)). To replay another file, change that path, or give another settings file with `--config`.

All the commands are run from this folder, `implementation`.

```bash
uv sync                                                              # once
uv run python -m f1_telemetry.process.data_collector_process         # terminal 1: HTTP API on port 7070
uv run python -m f1_telemetry.process.device_process --driver ANT    # terminal 2: replays the race and stops
```

The replay speed and the other settings are in `config.json`. At speed 1 a full race lasts about 81 minutes: to try the system, set `"speed": 20` (about 4 minutes). Another settings file can be given to both programs with `--config`.

## 4. Checking The Results

```bash
curl localhost:7070/drivers/ANT/race                  # state of the race (C-03)
curl localhost:7070/drivers/ANT/laps                  # completed laps and the lap in progress (C-04)
curl localhost:7070/drivers/ANT/laps/14               # one lap: 85.828 s, "1:25.828" (C-05)
curl localhost:7070/drivers/ANT/laps/15/telemetry     # samples of lap 15, SenML (C-06)
curl -H 'Accept: text/csv' localhost:7070/drivers/ANT/laps/15/telemetry   # the same samples, CSV as the processed dataset
curl -H 'Accept: application/json' localhost:7070/drivers/ANT/laps/15/telemetry   # 406: format not available
curl localhost:7070/drivers/ANT/laps/15/stats         # aggregates of lap 15, SenML (C-07)
curl localhost:7070/drivers/HAM/race                  # 404: unknown driver
curl localhost:7070/drivers/ANT/laps/60               # 404: lap not found
# during a replay, the telemetry and the stats of the lap in progress give 404: lap in progress
```

The messages on the broker can be followed with the Mosquitto clients:

```bash
mosquitto_sub -t 'f1/drivers/+/events' -v
mosquitto_sub -t 'f1/drivers/+/telemetry' -v
```

The values expected after a full replay:

| What | Value |
|---|---|
| Race | `finished`, 53 completed laps, race time `1:21:14.978` |
| Best lap | lap 53, `1:23.504` |
| Lap 14 | start `1425.843`, lap time `85.828` |
| Telemetry messages | 4,873: two windows of 1 s of the dataset have no samples and are not sent |
| Telemetry of lap 14 | 641 samples; in CSV, identical to the rows of lap 14 of the processed dataset, header included |
| Stats of lap 15 | 86 aggregates; the first one has `raceTime` = 1511.979, avgSpeed 86.208 m/s, avgRpm 10696, gear 8 |
| Latest aggregate (race state) | `raceTime` = 4874.978, avgSpeed 86.278 m/s, avgRpm 10698, gear 8 |

The type hints of the whole code can be checked with:

```bash
uv run mypy src
```

## 5. User Interface

A program that shows the data of a race from one CSV file with the structure of the processed dataset (FS.7): the processed dataset itself, or the CSV of a completed lap saved from the HTTP API. It needs neither the broker nor the collector. The window has two parts:

- **left**, the trajectory of the car in 3D, coloured by the race time: the colour tells when the car was in each point;
- **right**, the speed (km/h), the throttle (%) and the brake (on/off) over the race time, with a dotted line at every lap change.

X, Y and Z are shown in metres. The height Z changes much less than X and Y, so in the 3D view it is stretched 30 times to make it visible. The animation at the top of the [laboratory README](../README.md) shows lap 14 as this program animates it.

The file is given with `-f`, and its kind with `-t`: `race` for the whole race (the processed dataset), `lap` for a single lap. The laps to show can be chosen with `--laps` only in a file of the whole race; a file of type `lap` is shown whole, and must contain one lap.

```bash
uv run python -m f1_telemetry.process.ui_process -f ../dataset/telemetry_processed.csv -t race                   # the whole race
uv run python -m f1_telemetry.process.ui_process -f ../dataset/telemetry_processed.csv -t race --laps 14-16      # a range of laps
uv run python -m f1_telemetry.process.ui_process -f ../dataset/telemetry_processed.csv -t race --output race.png # saved to a file instead of shown
uv run python -m f1_telemetry.process.ui_process -f ../dataset/lap_14.csv -t lap                                 # a single lap
uv run python -m f1_telemetry.process.ui_process -f ../dataset/lap_14.csv -t lap --animate                       # the car moving along the lap
```

The file `../dataset/lap_14.csv` is the CSV of lap 14 saved from the HTTP API, kept to try the User Interface without running the system. It was downloaded, after the end of lap 14, with:

```bash
curl -H 'Accept: text/csv' localhost:7070/drivers/ANT/laps/14/telemetry -o ../dataset/lap_14.csv
```

| Option | Meaning | Default |
|---|---|---|
| `-f`, `--file` | CSV file to read, with the structure of the processed dataset | required |
| `-t`, `--type` | `race`: the whole race; `lap`: a single lap (a file with more than one lap is refused) | required |
| `--laps` | Only with `-t race`: one lap (`14`) or a range of laps (`14-16`) | all the laps of the file |
| `--animate` | A red point moves along the trajectory, with lap, lap time, race time, speed, throttle and brake; a red line marks the same time on the right | off |
| `--speed` | Speed of the animation: `1` is real time, `10` is 10 times faster (one lap in about 9 s) | `10` |
| `--z-scale` | How much Z is stretched in the 3D view | `30` |
| `--output` | Saves a static picture to a file (PNG, PDF, ...) instead of opening the window | – |

Things to look at: on one lap, the straights (full throttle, more than 300 km/h) and the braking points before every corner; on the whole race, the same pattern at every lap, while laps 3–5 (anomalous) and the pit stop of lap 29 (speed down to 0) stand out. How it works, with flowcharts: [SWD.6](../design/07-software-design.md#6-user-interface).

---

[↑ F1 Telemetry](../README.md)
