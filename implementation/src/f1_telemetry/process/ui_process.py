"""
The User Interface (FS.7, FR-21 - FR-27): shows the data of a race from one CSV file, the whole processed dataset
(-t race) or the CSV of a completed lap returned by the HTTP API (-t lap) (C-08). --laps only with -t race.

    uv run python -m f1_telemetry.process.ui_process -f ../dataset/telemetry_processed.csv -t race
    uv run python -m f1_telemetry.process.ui_process -f ../dataset/telemetry_processed.csv -t race --laps 14-16
    uv run python -m f1_telemetry.process.ui_process -f ../dataset/lap_14.csv -t lap --animate
    uv run python -m f1_telemetry.process.ui_process -f ../dataset/lap_14.csv -t lap --output lap14.png
"""

import argparse
import logging
import sys
from pathlib import Path

from f1_telemetry.ui.car_animation import CarAnimation
from f1_telemetry.ui.car_samples import CarSamples
from f1_telemetry.ui.file_type import FileType
from f1_telemetry.ui.lap_range import LapRange
from f1_telemetry.ui.race_csv_reader import RaceCsvReader
from f1_telemetry.ui.telemetry_figure import TelemetryFigure


class UiProcess:
    """ File -> samples of the chosen laps -> figure -> shown (animated or not) or saved; exit code 1 on an error """

    def __init__(self, file: Path, file_type: FileType, laps: LapRange, z_scale: float, animate: bool, speed: float,
                 output: Path | None) -> None:
        self.file: Path = file
        self.file_type: FileType = file_type
        self.laps: LapRange = laps
        self.z_scale: float = z_scale
        self.animate: bool = animate
        self.speed: float = speed
        self.output: Path | None = output

    def run(self) -> int:
        try:
            samples: CarSamples = RaceCsvReader().read(self.file, self.laps)
        except ValueError as error:
            logging.error("%s", error)
            return 1
        if not len(samples):
            logging.error("%s has no samples of %s", self.file, self.laps.text())
            return 1
        if self.file_type is FileType.LAP and samples.lap[0] != samples.lap[-1]:
            logging.error("%s has %s: a file of type lap must contain one lap; use -t race", self.file,
                          samples.laps_text())
            return 1
        logging.info("%s: %d samples, %s", self.file, len(samples), samples.laps_text())
        figure: TelemetryFigure = TelemetryFigure(samples, self.z_scale)
        if self.output is not None:
            figure.save(self.output)
            logging.info("saved to %s", self.output)
            return 0
        animation: CarAnimation | None = CarAnimation(figure, self.speed) if self.animate else None
        figure.show()
        del animation   # kept alive until the window is closed
        return 0


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description="Trajectory, speed, throttle and brake of the car, from a CSV file of DS.5.2 (FS.7)")
    parser.add_argument("-f", "--file", type=Path, required=True,
                        help="CSV file with the structure of the processed dataset (DS.5.2)")
    parser.add_argument("-t", "--type", required=True, choices=[kind.value for kind in FileType],
                        help="race: the whole race (the processed dataset); lap: a single lap (e.g. from the HTTP API)")
    parser.add_argument("--laps", help="only with -t race: one lap (14) or a range of laps (14-16); default: all")
    parser.add_argument("--z-scale", type=float, default=30.0, help="how much Z is stretched in the 3D view")
    parser.add_argument("--animate", action="store_true", help="show the car moving along the trajectory")
    parser.add_argument("--speed", type=float, default=10.0, help="speed of the animation (1 = real time)")
    parser.add_argument("--output", type=Path, help="save the picture to this file (PNG, PDF, ...) instead of showing it")
    arguments: argparse.Namespace = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    file_type: FileType = FileType(arguments.type)
    if file_type is FileType.LAP and arguments.laps is not None:
        parser.error("--laps can be used only with -t race: a file of type lap has one lap")
    try:
        laps: LapRange = LapRange.parse(arguments.laps)
    except ValueError as error:
        parser.error(str(error))
    if arguments.speed <= 0 or arguments.z_scale <= 0:
        parser.error("--speed and --z-scale must be positive")
    sys.exit(UiProcess(arguments.file, file_type, laps, arguments.z_scale, arguments.animate, arguments.speed,
                       arguments.output).run())
