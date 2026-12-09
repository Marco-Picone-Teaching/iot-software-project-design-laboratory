"""
SenML JSON (RFC 8428) encoding of the aggregates of the collector (ADR-0009, CTR.1.3): one block of 6 records for every
aggregate. The first record of the block carries the base time (race start + race time of the aggregate) and the race
time; no record has `t`. The first record of the pack also carries the base name.

    [{"bn": "ANT:", "bt": 1796653549.819, "n": "raceTime", "u": "s", "v": 1549.819},
     {"n": "avgSpeed", "u": "m/s", "v": 60.454}, {"n": "avgRpm", "u": "1/min", "v": 10962}, ...]
"""

from typing import Any

from f1_telemetry.codec.senml_telemetry_codec import SenmlTelemetryCodec
from f1_telemetry.model.window_aggregate import WindowAggregate


class SenmlAggregateCodec:
    """ Builds the SenML records of the aggregates of ONE driver, as JSON-ready lists (the HTTP API serializes them) """

    MEDIA_TYPE: str = "application/senml+json"

    def records(self, driver_id: str, race_start_time: float, aggregates: list[WindowAggregate]) -> list[dict[str, Any]]:
        """ One pack with all the aggregates, oldest first; an empty list if there are none """
        records: list[dict[str, Any]] = []
        for aggregate in aggregates:
            fields: list[tuple[str, str | None, Any]] = [
                ("raceTime", "s", aggregate.race_time),
                ("avgSpeed", "m/s", aggregate.avg_speed),
                ("avgRpm", "1/min", aggregate.avg_rpm),
                ("avgThrottle", "/", aggregate.avg_throttle),
                ("brakeRatio", "/", aggregate.brake_ratio),
                ("gear", None, aggregate.gear),
            ]
            for index, (name, unit, value) in enumerate(fields):
                record: dict[str, Any] = {}
                if not records:   # the base name only in the first record of the pack
                    record["bn"] = f"{driver_id}:"
                if index == 0:    # the base time in the first record of every block
                    record["bt"] = SenmlTelemetryCodec.block_base_time(race_start_time, aggregate.race_time)
                record["n"] = name
                if unit is not None:
                    record["u"] = unit
                record["v"] = value
                records.append(record)
        return records
