"""
CSV encoding of the samples of one lap, with the structure of the processed dataset (DS.5.2, CTR.1.9, C-06): the same
columns in the same order, the same units and the same decimals. The samples are converted back from the SenML units
(m/s -> km/h, ratio -> %, m -> 1/10 m). The three lap columns are not in the telemetry: they come from the lap as the
collector knows it (OQ.15). Only a completed lap is encoded, so its start and its lap time are always known.

    RaceTime,LapNumber,LapStartTime,LapElapsedTime,LapDuration,RPM,Speed,nGear,Throttle,Brake,RelativeDistance,X,Y,Z
    1425.843,14,1425.843,0.0,85.828,10891,315.7,8,100.0,0,0.0,-1376.4,-704.4,1871.2
"""

import csv
import io

from f1_telemetry.model.lap import Lap
from f1_telemetry.model.telemetry_sample import TelemetrySample


class CsvLapCodec:
    """ Builds the CSV text of one lap; the header is always written, also for a lap without samples """

    MEDIA_TYPE: str = "text/csv"
    COLUMNS: list[str] = ["RaceTime", "LapNumber", "LapStartTime", "LapElapsedTime", "LapDuration", "RPM", "Speed",
                          "nGear", "Throttle", "Brake", "RelativeDistance", "X", "Y", "Z"]

    def encode(self, lap: Lap, samples: list[TelemetrySample]) -> str:
        """ The CSV of a completed lap; raises ValueError for a lap whose start or lap time is not known """
        if lap.start_time is None or lap.lap_time is None:
            raise ValueError(f"lap {lap.lap_number} is not completed: its CSV cannot be written")
        text: io.StringIO = io.StringIO()
        writer = csv.writer(text, lineterminator="\r\n")   # CRLF, as RFC 4180 and the processed dataset
        writer.writerow(self.COLUMNS)
        for sample in samples:
            writer.writerow([
                sample.race_time, sample.lap, lap.start_time, round(sample.race_time - lap.start_time, 3),
                lap.lap_time, sample.rpm,
                round(sample.speed * 3.6, 1),          # m/s -> km/h
                sample.gear,
                round(sample.throttle * 100, 1),       # ratio -> %
                1 if sample.brake else 0,
                sample.rel_distance,
                round(sample.x * 10, 1), round(sample.y * 10, 1), round(sample.z * 10, 1)])   # m -> 1/10 m
        return text.getvalue()
