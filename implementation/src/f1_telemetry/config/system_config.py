""" The configuration shared by all the programs of the system, read from a JSON file (QR-04, ADR-0007) """

import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DriverConfig:
    """ One driver of the race: known by the collector, emulated by a device (OQ.10) """

    driver_id: str
    car_number: int
    dataset: Path   # processed dataset of the driver (DS.5.2)


class SystemConfig:
    """
    The values shared by the whole system, read at start-up from `config.json` (ADR-0007, SWD.2.3). The programs never
    write the file. A missing file, a missing key, a value of the wrong type or out of range raises ValueError: a program
    does not start with a partial configuration.

    The driver emulated by a device is not here: it is given on the command line of the device (ADR-0007).
    """

    DEFAULT_PATH: Path = Path("config.json")

    def __init__(self, broker_host: str, broker_port: int, topic_prefix: str, replay_speed: float,
                 http_host: str, http_port: int, drivers: dict[str, DriverConfig]) -> None:
        # MQTT broker (device and collector)
        self.broker_host: str = broker_host
        self.broker_port: int = broker_port
        self.topic_prefix: str = topic_prefix
        # replay (device)
        self.replay_speed: float = replay_speed     # 1 = real time (OQ.1)
        # HTTP API (collector)
        self.http_host: str = http_host
        self.http_port: int = http_port
        # the drivers of the race, by identifier
        self.drivers: dict[str, DriverConfig] = drivers

    def driver(self, driver_id: str) -> DriverConfig:
        """ The driver with this identifier; raises ValueError if it is not in the configuration """
        if driver_id not in self.drivers:
            raise ValueError(f"driver {driver_id!r} is not in the configuration (known: {', '.join(self.drivers)})")
        return self.drivers[driver_id]

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> "SystemConfig":
        """ Reads and checks the configuration file; raises ValueError naming the first wrong setting """
        try:
            data: Any = json.loads(path.read_text(encoding="utf-8"))
        except OSError as error:
            raise ValueError(f"cannot read the configuration file {path}: {error}") from error
        except json.JSONDecodeError as error:
            raise ValueError(f"the configuration file {path} is not valid JSON: {error}") from error
        if not isinstance(data, dict):
            raise ValueError(f"the configuration file {path} must contain a JSON object")
        mqtt: dict[str, Any] = cls._section(data, "mqtt")
        replay: dict[str, Any] = cls._section(data, "replay")
        collector: dict[str, Any] = cls._section(data, "collector")
        drivers_section: dict[str, Any] = cls._section(data, "drivers")

        drivers: dict[str, DriverConfig] = {}
        for driver_id, entry in drivers_section.items():
            if not isinstance(entry, dict):
                raise ValueError(f"drivers.{driver_id} must be a JSON object")
            drivers[driver_id] = DriverConfig(
                driver_id=driver_id,
                car_number=cls._value(entry, f"drivers.{driver_id}.car_number", int),
                dataset=Path(cls._value(entry, f"drivers.{driver_id}.dataset", str)))
        if not drivers:
            raise ValueError("the configuration must contain at least one driver in 'drivers'")
        return cls(
            broker_host=cls._value(mqtt, "mqtt.host", str),
            broker_port=cls._value(mqtt, "mqtt.port", int),
            topic_prefix=cls._value(mqtt, "mqtt.topic_prefix", str),
            replay_speed=cls._positive(cls._value(replay, "replay.speed", float), "replay.speed"),
            http_host=cls._value(collector, "collector.http_host", str),
            http_port=cls._value(collector, "collector.http_port", int),
            drivers=drivers)

    @classmethod
    def load_or_exit(cls, path: Path = DEFAULT_PATH) -> "SystemConfig":
        """ For the programs: a wrong configuration stops the program at once, with the reason (QR-04) """
        try:
            return cls.load(path)
        except ValueError as error:
            logging.error("configuration error: %s", error)
            sys.exit(1)

    @staticmethod
    def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
        section: Any = data.get(name)
        if not isinstance(section, dict):
            raise ValueError(f"missing section {name!r} in the configuration")
        return section

    @staticmethod
    def _value(section: dict[str, Any], key: str, kind: type) -> Any:
        name: str = key.rsplit(".", 1)[-1]
        if name not in section:
            raise ValueError(f"missing setting {key}")
        value: Any = section[name]
        # a JSON number can be an int where a float is expected (e.g. "speed": 1); a bool is never a number
        if kind is float and isinstance(value, int) and not isinstance(value, bool):
            return float(value)
        if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
            raise ValueError(f"setting {key} must be of type {kind.__name__}, not {type(value).__name__}")
        return value

    @staticmethod
    def _positive(value: float, key: str) -> float:
        if value <= 0:
            raise ValueError(f"setting {key} must be greater than 0, not {value}")
        return value
