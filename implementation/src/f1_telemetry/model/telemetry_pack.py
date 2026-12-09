""" The content of one telemetry message (CTR.1.2) """

from dataclasses import dataclass

from f1_telemetry.model.telemetry_sample import TelemetrySample


@dataclass(frozen=True)
class TelemetryPack:
    """ The samples of one window of one driver, with the race start time that identifies the race (ADR-0005) """

    driver_id: str
    race_start_time: float          # Unix time (SenML: bt - raceTime of every block)
    samples: list[TelemetrySample]  # in order of race time; never empty
