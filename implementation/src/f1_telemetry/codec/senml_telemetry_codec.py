"""
SenML JSON (RFC 8428) encoding of the telemetry of one window (ADR-0009, CTR.1.1, CTR.1.2, C-01).

Every sample is a block of 11 consecutive records. The first record of the block carries the base time, the absolute
time of the sample (race start + race time), and the race time itself; no record has `t`, so all the records of the
block hold at the base time. The first record of the pack also carries the base name (the driver):

    [{"bn": "ANT:", "bt": 1796653549.819, "n": "raceTime", "u": "s", "v": 1549.819},
     {"n": "speed", "u": "m/s", "v": 61.389}, ..., {"n": "z", "u": "m", "v": 195.0},
     {"bt": 1796653550.18, "n": "raceTime", "u": "s", "v": 1550.18}, ...]

The race start, which identifies the race (ADR-0005), is `bt - raceTime` of any block.
"""

import json
from typing import Any

from f1_telemetry.model.telemetry_pack import TelemetryPack
from f1_telemetry.model.telemetry_sample import TelemetrySample

MIN_ABSOLUTE_TIME: float = 2 ** 28   # SenML: smaller times are relative to now (RFC 8428, ADR-0009)


class SenmlTelemetryCodec:
    """ Encodes and decodes the telemetry packs of ONE driver """

    MEDIA_TYPE: str = "application/senml+json"
    # (name, unit or None, value field), in the order of CTR.1.1
    RECORDS: list[tuple[str, str | None, str]] = [
        ("raceTime", "s", "v"),
        ("speed", "m/s", "v"), ("rpm", "1/min", "v"), ("gear", None, "v"), ("throttle", "/", "v"),
        ("brake", None, "vb"), ("lap", None, "v"), ("relDistance", "/", "v"),
        ("x", "m", "v"), ("y", "m", "v"), ("z", "m", "v"),
    ]

    @staticmethod
    def base_name(driver_id: str) -> str:
        return f"{driver_id}:"

    @staticmethod
    def block_base_time(race_start_time: float, race_time: float) -> float:
        """ Base time of a block: the absolute time of the sample or aggregate, rounded to the millisecond (CTR.1.1) """
        return round(race_start_time + race_time, 3)

    @staticmethod
    def block_race_start(base_time: float, race_time: float) -> float:
        """ The race start carried by a block: bt - raceTime, rounded to the millisecond (CTR.1.1, ADR-0005) """
        return round(base_time - race_time, 3)

    def encode(self, pack: TelemetryPack) -> str:
        if not pack.samples:
            raise ValueError("a telemetry pack needs at least one sample")
        records: list[dict[str, Any]] = []
        for sample in pack.samples:
            values: list[Any] = [sample.race_time, sample.speed, sample.rpm, sample.gear, sample.throttle,
                                 sample.brake, sample.lap, sample.rel_distance, sample.x, sample.y, sample.z]
            for index, ((name, unit, field), value) in enumerate(zip(self.RECORDS, values)):
                record: dict[str, Any] = {}
                if not records:   # the base name only in the first record of the pack
                    record["bn"] = self.base_name(pack.driver_id)
                if index == 0:    # the base time in the first record of every block
                    record["bt"] = self.block_base_time(pack.race_start_time, sample.race_time)
                record["n"] = name
                if unit is not None:
                    record["u"] = unit
                record[field] = value
                records.append(record)
        return json.dumps(records)

    def decode(self, text: str | bytes | bytearray) -> TelemetryPack:
        """ Decodes and checks a pack (CTR.1.2); raises ValueError with the reason if it is not valid """
        try:
            pack: Any = json.loads(text)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError(f"not JSON: {error}") from error
        if not isinstance(pack, list) or not pack or not all(isinstance(record, dict) for record in pack):
            raise ValueError("a SenML pack (a non-empty JSON array of objects) is expected")
        size: int = len(self.RECORDS)
        if len(pack) % size != 0:
            raise ValueError(f"{len(pack)} records: not a multiple of {size} (CTR.1.2)")
        base_name: Any = pack[0].get("bn")
        if not isinstance(base_name, str) or not base_name.endswith(":") or len(base_name) < 2:
            raise ValueError(f"invalid base name in the first record: {base_name!r}")
        if any("bn" in record for record in pack[1:]):
            raise ValueError("the base name is allowed only in the first record")
        if any("t" in record for record in pack):
            raise ValueError("no record may have a time t: the time of a block is its base time (CTR.1.2)")
        for index, record in enumerate(pack):
            if index % size != 0 and "bt" in record:
                raise ValueError(f"the base time is allowed only in the first record of a block: {record}")

        samples: list[TelemetrySample] = []
        race_start_time: float | None = None
        for start in range(0, len(pack), size):
            base_time, sample = self._sample(pack[start:start + size])
            block_start: float = self.block_race_start(base_time, sample.race_time)
            if race_start_time is None:
                race_start_time = block_start
            elif block_start != race_start_time:
                raise ValueError(f"blocks of two races in one pack: {race_start_time} and {block_start}")
            samples.append(sample)
        assert race_start_time is not None
        return TelemetryPack(base_name[:-1], race_start_time, samples)

    def _sample(self, records: list[dict[str, Any]]) -> tuple[float, TelemetrySample]:
        """ The 11 records of one block, checked one by one: its base time and its sample """
        base_time: Any = records[0].get("bt")
        if not self._is_number(base_time) or base_time < MIN_ABSOLUTE_TIME:
            raise ValueError(f"invalid base time at the start of a block: {records[0]}")
        values: list[Any] = []
        for record, (name, unit, field) in zip(records, self.RECORDS):
            if record.get("n") != name or record.get("u") != unit:
                raise ValueError(f"expected n={name!r}, u={unit!r}: {record}")
            value: Any = record.get(field)
            valid: bool = isinstance(value, bool) if field == "vb" else self._is_number(value)
            if not valid:
                raise ValueError(f"invalid value field {field!r}: {record}")
            values.append(value)
        race_time, speed, rpm, gear, throttle, brake, lap, rel_distance, x, y, z = values
        if race_time < 0:
            raise ValueError(f"invalid race time: {records[0]}")
        return float(base_time), TelemetrySample(float(race_time), int(lap), float(speed), int(rpm), int(gear),
                                                 float(throttle), brake, float(rel_distance), float(x), float(y),
                                                 float(z))

    @staticmethod
    def _is_number(value: Any) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
