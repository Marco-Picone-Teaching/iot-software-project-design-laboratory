""" The core of the Data Collector & Manager: the races of the known drivers (FR-08 - FR-13) """

import logging
import threading

from f1_telemetry.codec.event_json_codec import EventJsonCodec
from f1_telemetry.codec.senml_telemetry_codec import SenmlTelemetryCodec
from f1_telemetry.collector.driver_race import DriverRace
from f1_telemetry.collector.not_found_error import NotFoundError
from f1_telemetry.collector.window_aggregator import WindowAggregator
from f1_telemetry.config.system_config import DriverConfig
from f1_telemetry.model.lap import Lap, LapStatus
from f1_telemetry.model.race_event import RaceEvent
from f1_telemetry.model.race_snapshot import RaceSnapshot
from f1_telemetry.model.telemetry_pack import TelemetryPack
from f1_telemetry.model.telemetry_sample import TelemetrySample
from f1_telemetry.model.window_aggregate import WindowAggregate

logger: logging.Logger = logging.getLogger(__name__)


class DataCollector:
    """
    One DriverRace for every driver of the configuration (OQ.10). The messages arrive in the network thread of Paho,
    the requests in the threads of Flask: every access to the races is done under one lock, and the HTTP API receives
    copies, never the objects that change.

    A wrong message (FR-13) is logged and discarded: the methods that receive the messages never raise.
    """

    def __init__(self, drivers: dict[str, DriverConfig], aggregator: WindowAggregator) -> None:
        self.races: dict[str, DriverRace] = {driver_id: DriverRace(driver_id, driver.car_number)
                                             for driver_id, driver in drivers.items()}
        self.aggregator: WindowAggregator = aggregator
        self.telemetry_codec: SenmlTelemetryCodec = SenmlTelemetryCodec()
        self.event_codec: EventJsonCodec = EventJsonCodec()
        self.lock: threading.Lock = threading.Lock()

    # ---- input (MQTT) --------------------------------------------------------------------------------------------

    def handle_telemetry(self, topic_driver: str, payload: bytes | bytearray) -> None:
        """ C-01: check, aggregate, apply to the race of the driver """
        if topic_driver not in self.races:
            logger.warning("telemetry of unknown driver %s discarded", topic_driver)
            return
        try:
            pack: TelemetryPack = self.telemetry_codec.decode(payload)
        except ValueError as reason:
            logger.warning("wrong telemetry of %s discarded: %s", topic_driver, reason)
            return
        if pack.driver_id != topic_driver:
            logger.warning("telemetry of %s published on the topic of %s discarded", pack.driver_id, topic_driver)
            return
        aggregate: WindowAggregate = self.aggregator.aggregate(pack.samples)
        with self.lock:
            self.races[topic_driver].apply_telemetry(pack.race_start_time, pack.samples, aggregate)

    def handle_event(self, topic_driver: str, payload: bytes | bytearray) -> None:
        """ C-02: check, apply to the race of the driver as a fact (ADR-0006) """
        if topic_driver not in self.races:
            logger.warning("event of unknown driver %s discarded", topic_driver)
            return
        try:
            event: RaceEvent = self.event_codec.decode(payload)
        except ValueError as reason:
            logger.warning("wrong event of %s discarded: %s", topic_driver, reason)
            return
        if event.driver_id != topic_driver:
            logger.warning("event of %s published on the topic of %s discarded", event.driver_id, topic_driver)
            return
        with self.lock:
            applied: bool = self.races[topic_driver].apply_event(event)
        if applied:
            logger.info("%s: %s at race time %.3f", topic_driver, event.type.value, event.race_time)

    # ---- output (HTTP API) ---------------------------------------------------------------------------------------

    def race(self, driver_id: str) -> RaceSnapshot:
        with self.lock:
            return self._race(driver_id).snapshot()

    def laps(self, driver_id: str) -> list[Lap]:
        with self.lock:
            return self._race(driver_id).laps()

    def lap(self, driver_id: str, lap_number: int) -> Lap:
        with self.lock:
            lap: Lap | None = self._race(driver_id).lap(lap_number)
        if lap is None:
            raise NotFoundError(f"lap {lap_number} not found for driver {driver_id}")
        return lap

    def lap_telemetry(self, driver_id: str, lap_number: int) -> tuple[float | None, Lap, list[TelemetrySample]]:
        """ The race start time (for SenML), the lap (for CSV) and the samples of a completed lap (C-06) """
        with self.lock:
            race: DriverRace = self._race(driver_id)
            lap: Lap = self._completed_lap(race, lap_number, "telemetry")
            return race.race_start_time, lap, race.lap_samples(lap_number)

    def lap_stats(self, driver_id: str, lap_number: int) -> tuple[float | None, list[WindowAggregate]]:
        """ The race start time (base time of the pack) and the aggregates of a completed lap (C-07) """
        with self.lock:
            race: DriverRace = self._race(driver_id)
            self._completed_lap(race, lap_number, "stats")
            return race.race_start_time, race.lap_aggregates(lap_number)

    @staticmethod
    def _completed_lap(race: DriverRace, lap_number: int, what: str) -> Lap:
        """ A lap of the list that is completed: the data of the lap in progress do not exist yet (FR-19) """
        lap: Lap | None = race.lap(lap_number)
        if lap is None:
            raise NotFoundError(f"lap {lap_number} not found for driver {race.driver_id}")
        if lap.status is LapStatus.IN_PROGRESS:
            raise NotFoundError(f"{what} of lap {lap_number} not available for driver {race.driver_id}: "
                                "the lap is in progress")
        return lap

    def _race(self, driver_id: str) -> DriverRace:
        race: DriverRace | None = self.races.get(driver_id)
        if race is None:
            raise NotFoundError(f"unknown driver: {driver_id}")
        return race
