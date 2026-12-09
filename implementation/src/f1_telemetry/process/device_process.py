"""
The emulated car of one driver (needs the broker and the processed dataset of config.json). It replays the whole race
and stops after SESSION_ENDED.

    uv run python -m f1_telemetry.process.device_process --driver ANT [--config config.json]
"""

import argparse
import logging
import threading
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt
from paho.mqtt.reasoncodes import ReasonCode

from f1_telemetry.config.system_config import DriverConfig, SystemConfig
from f1_telemetry.dataset.processed_dataset import ProcessedDataset
from f1_telemetry.device.car_telemetry_device import CarTelemetryDevice
from f1_telemetry.device.replay_clock import ReplayClock
from f1_telemetry.mqtt.mqtt_device_publisher import MqttDevicePublisher
from f1_telemetry.mqtt.mqtt_topics import MqttTopics

logger: logging.Logger = logging.getLogger(__name__)


class DeviceProcess:
    """ Loads the dataset, connects to the broker, and starts the replay only once connected """

    CONNECTION_LOG_S: float = 5.0   # while waiting for the broker, a log line every 5 s
    FLUSH_TIMEOUT_S: float = 5.0    # at the end, how long to wait for the confirmation of the last event

    def __init__(self, config: SystemConfig, driver: DriverConfig) -> None:
        self.config: SystemConfig = config
        self.driver: DriverConfig = driver
        self.connected: threading.Event = threading.Event()

    def run(self) -> int:
        try:
            dataset: ProcessedDataset = ProcessedDataset.load(self.driver.dataset)
        except ValueError as error:
            logger.error("%s", error)
            return 1
        client: mqtt.Client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                          client_id=f"f1-device-{self.driver.driver_id}")
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        publisher: MqttDevicePublisher = MqttDevicePublisher(client, MqttTopics(self.config.topic_prefix))
        device: CarTelemetryDevice = CarTelemetryDevice(
            self.driver, dataset, publisher, ReplayClock(self.config.replay_speed))
        # connect_async + loop_start: Paho connects in its own thread and reconnects by itself (QR-03)
        client.connect_async(self.config.broker_host, self.config.broker_port)
        client.loop_start()
        try:
            while not self.connected.wait(self.CONNECTION_LOG_S):
                logger.info("waiting for the broker on %s:%d", self.config.broker_host, self.config.broker_port)
            logger.info("%s: replay at speed %g", self.driver.driver_id, self.config.replay_speed)
            device.run()
            if not publisher.wait_for_events(self.FLUSH_TIMEOUT_S):
                logger.warning("the last event was not confirmed by the broker")
        except KeyboardInterrupt:
            logger.info("replay interrupted")
        finally:
            client.disconnect()
            client.loop_stop()
        return 0

    def _on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: ReasonCode,
                    properties: Any) -> None:
        if reason_code.is_failure:
            logger.error("connection to the broker refused: %s", reason_code)
            return
        logger.info("connected to the broker %s:%d", self.config.broker_host, self.config.broker_port)
        self.connected.set()

    def _on_disconnect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: ReasonCode,
                       properties: Any) -> None:
        if reason_code.is_failure:
            logger.warning("disconnected from the broker (%s): Paho reconnects by itself", reason_code)


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="The emulated car of one driver")
    parser.add_argument("--driver", required=True, help="driver identifier, e.g. ANT (must be in the configuration)")
    parser.add_argument("--config", type=Path, default=SystemConfig.DEFAULT_PATH, help="configuration file")
    arguments: argparse.Namespace = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    system_config: SystemConfig = SystemConfig.load_or_exit(arguments.config)
    try:
        driver_config: DriverConfig = system_config.driver(arguments.driver)
    except ValueError as reason:
        logging.error("configuration error: %s", reason)
        raise SystemExit(1)
    raise SystemExit(DeviceProcess(system_config, driver_config).run())
