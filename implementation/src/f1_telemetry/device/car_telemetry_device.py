""" The emulated car: the replay of the processed dataset of one driver (FR-02 - FR-07, ADR-0001) """

import logging
import time

from f1_telemetry.config.system_config import DriverConfig
from f1_telemetry.dataset.processed_dataset import ProcessedDataset
from f1_telemetry.device.device_publisher import DevicePublisher
from f1_telemetry.device.replay_clock import ReplayClock
from f1_telemetry.device.window_selector import WindowSelector
from f1_telemetry.model.race_event import RaceEvent
from f1_telemetry.model.telemetry_pack import TelemetryPack
from f1_telemetry.model.telemetry_sample import TelemetrySample

logger: logging.Logger = logging.getLogger(__name__)


class CarTelemetryDevice:
    """
    Replays the race on a fixed grid of 1 s of race time (ADR-0001). At every send k, with end = k s:

        1. wait until the wall time of send k (ReplayClock);
        2. the samples of the window [end - 1, end), the samples that entered the replay since the previous send:
           a change of lap -> LAP_COMPLETED (FR-06);
        3. the window is published if it is not empty (FR-03). The windows touch and never overlap: every sample is
           sent once.

    The first send whose end is past the last sample publishes the LAP_COMPLETED of the last lap and SESSION_ENDED,
    then the last window, and ends the replay (FR-07).
    """

    def __init__(self, driver: DriverConfig, dataset: ProcessedDataset, publisher: DevicePublisher,
                 clock: ReplayClock) -> None:
        self.driver: DriverConfig = driver
        self.dataset: ProcessedDataset = dataset
        self.publisher: DevicePublisher = publisher
        self.clock: ReplayClock = clock
        self.selector: WindowSelector = WindowSelector(dataset)
        self.race_start_time: float = 0.0
        self.completed_laps: int = 0

    def run(self) -> None:
        """ The whole replay, from SESSION_STARTED to SESSION_ENDED """
        # the race start time identifies the race (ADR-0005): chosen once, used in every message of the replay
        self.race_start_time = round(time.time(), 3)
        self.clock.start()
        self.publisher.publish_event(
            RaceEvent.session_started(self.driver.driver_id, self.race_start_time, self.driver.car_number))
        logger.info("%s: race started (race start time %.3f, %d samples, %d laps)", self.driver.driver_id,
                    self.race_start_time, len(self.dataset.samples), len(self.dataset.laps))
        current_lap: int = self.dataset.samples[0].lap
        previous_end: int = 0
        send: int = 1
        while True:
            self.clock.wait_for(send)
            end: int = self.clock.window_end(send)
            window: list[TelemetrySample] = self.selector.between(previous_end, end)
            for sample in window:
                if sample.lap != current_lap:
                    self._lap_completed(current_lap)
                    current_lap = sample.lap
            finished: bool = end > self.dataset.last_race_time
            if finished:   # the events come before the telemetry of the same send, in order of race time
                self._lap_completed(current_lap)
                self.publisher.publish_event(
                    RaceEvent.session_ended(self.driver.driver_id, self.dataset.last_race_time, self.completed_laps))
            if window:
                self.publisher.publish_telemetry(TelemetryPack(self.driver.driver_id, self.race_start_time, window))
            else:
                logger.info("%s: window [%d, %d) has no samples: nothing published", self.driver.driver_id,
                            previous_end, end)
            if finished:
                logger.info("%s: race ended after %d laps", self.driver.driver_id, self.completed_laps)
                return
            previous_end = end
            send += 1

    def _lap_completed(self, lap_number: int) -> None:
        """ LAP_COMPLETED with the lap time and the end of the lap from the dataset (DS.5.3) """
        lap = self.dataset.laps[lap_number]
        self.publisher.publish_event(
            RaceEvent.lap_completed(self.driver.driver_id, lap.end_time, lap_number, lap.duration))
        self.completed_laps += 1
        logger.info("%s: lap %d completed in %.3f s", self.driver.driver_id, lap_number, lap.duration)
