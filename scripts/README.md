# Scripts

[↑ F1 Telemetry](../README.md)

A support tool of the laboratory, independent of the implementation.

| Script | What it does | Dependencies | Logic and algorithms |
|---|---|---|---|
| `preprocess_telemetry.py` | Turns the raw dataset into the processed dataset | Standard library only | [preprocess_telemetry.md](preprocess_telemetry.md) |

This README explains the basics: what the script does and how to run it. The linked document explains how it works inside, with flowcharts of its algorithms.

```mermaid
flowchart LR
    R[("Raw dataset<br/>2026_antonelli_italian_gp_telemetry.csv")] --> P["preprocess_telemetry.py"]
    P --> T[("Processed dataset<br/>telemetry_processed.csv")]
```

The script finds the dataset by itself in the folder `dataset` of the laboratory (`../dataset`), from whatever folder it is launched.

## 0. Why A Plain Python Script

The system of the laboratory is a [uv](https://docs.astral.sh/uv/) project ([02 – Functional Specifications](../docs/02-functional-specifications.md)): uv fixes the Python version and the versions of the dependencies, so that the same code runs in the same way on every machine. This script has **no dependency**: it uses only the Python standard library (`csv`, `argparse`, `pathlib`). There is nothing to install and nothing to fix, so a uv project, with its `pyproject.toml`, `uv.lock` and virtual environment, would add files without adding anything. A plain script is also easier to read and to run as an example: any Python 3.9 or later is enough.

If the script ever needs an external package, it becomes a uv project, like the implementation.

## 1. Preprocessing: `preprocess_telemetry.py`

An example of the preprocessing of [docs/01-dataset.md, Section 5](../docs/01-dataset.md#5-preprocessing) (step P3 of the laboratory). In the raw file the time restarts from zero at every lap: the script rebuilds the time since the race start (`RaceTime`), cleans the values and keeps the 14 columns of the processed dataset. No row is removed.

| | File |
|---|---|
| Input | `dataset/2026_antonelli_italian_gp_telemetry.csv` (36,453 rows, 21 columns) |
| Output | `dataset/telemetry_processed.csv` (36,453 rows, 14 columns) |

```bash
cd scripts
python3 preprocess_telemetry.py
python3 preprocess_telemetry.py --input <raw.csv> --output <processed.csv>   # other files
```

Expected result:

```
Read 36453 rows from .../dataset/2026_antonelli_italian_gp_telemetry.csv
Wrote 36453 rows (53 laps) to .../dataset/telemetry_processed.csv
Race time: 0.0 s -> 4874.978 s
```

The values can be compared with the acceptance checks of [docs/01-dataset.md, Section 5.5](../docs/01-dataset.md#55-acceptance-checks).

How it works: [preprocess_telemetry.md](preprocess_telemetry.md).

---

[↑ F1 Telemetry](../README.md)
