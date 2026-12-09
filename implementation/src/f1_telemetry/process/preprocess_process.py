"""
The preprocessing of the raw dataset (DS.5, FR-01): writes the processed dataset and checks it (DS.5.5).

    uv run python -m f1_telemetry.process.preprocess_process [--input RAW.csv] [--output PROCESSED.csv]
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Any

from f1_telemetry.dataset.acceptance_checker import AcceptanceChecker
from f1_telemetry.dataset.telemetry_preprocessor import TelemetryPreprocessor

DEFAULT_INPUT: Path = Path("../dataset/2026_antonelli_italian_gp_telemetry.csv")
DEFAULT_OUTPUT: Path = Path("../dataset/telemetry_processed.csv")


class PreprocessProcess:
    """ Raw file -> processed rows -> acceptance checks -> processed file; exit code 1 if a check fails """

    def __init__(self, input_path: Path, output_path: Path) -> None:
        self.input_path: Path = input_path
        self.output_path: Path = output_path

    def run(self) -> int:
        preprocessor: TelemetryPreprocessor = TelemetryPreprocessor()
        try:
            raw_rows: list[dict[str, str]] = preprocessor.read_raw(self.input_path)
            rows: list[dict[str, Any]] = preprocessor.process(raw_rows)
        except (OSError, KeyError, ValueError) as error:
            logging.error("cannot preprocess %s: %s", self.input_path, error)
            return 1
        failures: list[str] = AcceptanceChecker().check(len(raw_rows), rows)
        preprocessor.write(self.output_path, rows)
        laps: set[int] = {row["LapNumber"] for row in rows}
        logging.info("read %d rows from %s", len(raw_rows), self.input_path)
        logging.info("wrote %d rows (%d laps) to %s", len(rows), len(laps), self.output_path)
        logging.info("RaceTime from %s to %s; lap 2 starts at %s, lap %d at %s", rows[0]["RaceTime"],
                     rows[-1]["RaceTime"], self._lap_start(rows, 2), max(laps), self._lap_start(rows, max(laps)))
        for failure in failures:
            logging.error("acceptance check failed: %s", failure)
        if failures:
            return 1
        logging.info("all the acceptance checks passed (DS.5.5)")
        return 0

    @staticmethod
    def _lap_start(rows: list[dict[str, Any]], lap: int) -> Any:
        return next((row["LapStartTime"] for row in rows if row["LapNumber"] == lap), None)


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Preprocess the raw F1 telemetry CSV (DS.5)")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="raw CSV file")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="processed CSV file")
    arguments: argparse.Namespace = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sys.exit(PreprocessProcess(arguments.input, arguments.output).run())
