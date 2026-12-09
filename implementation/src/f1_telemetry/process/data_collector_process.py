"""
The Data Collector & Manager (needs the broker of config.json): receives the telemetry and the events of the drivers of
the configuration and offers the HTTP API, on port 7070 by default.

    uv run python -m f1_telemetry.process.data_collector_process [--config config.json]
"""

import argparse
import logging
from pathlib import Path

import paho.mqtt.client as mqtt

from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.collector.window_aggregator import WindowAggregator
from f1_telemetry.config.system_config import SystemConfig
from f1_telemetry.http.collector_http_api import CollectorHttpApi
from f1_telemetry.mqtt.mqtt_collector_listener import MqttCollectorListener
from f1_telemetry.mqtt.mqtt_topics import MqttTopics

logger: logging.Logger = logging.getLogger(__name__)


class DataCollectorProcess:
    """ MQTT in the network thread of Paho, HTTP in the main thread (Flask), one DataCollector shared by both """

    def __init__(self, config: SystemConfig) -> None:
        self.config: SystemConfig = config

    def run(self) -> None:
        collector: DataCollector = DataCollector(self.config.drivers, WindowAggregator())
        client: mqtt.Client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="f1-data-collector")
        MqttCollectorListener(collector, MqttTopics(self.config.topic_prefix)).attach(client)
        client.connect_async(self.config.broker_host, self.config.broker_port)
        client.loop_start()
        logger.info("drivers of the race: %s", ", ".join(self.config.drivers))
        try:
            CollectorHttpApi(collector).app.run(host=self.config.http_host, port=self.config.http_port, threaded=True)
        finally:
            client.disconnect()
            client.loop_stop()


if __name__ == "__main__":
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="The Data Collector & Manager")
    parser.add_argument("--config", type=Path, default=SystemConfig.DEFAULT_PATH, help="configuration file")
    arguments: argparse.Namespace = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    DataCollectorProcess(SystemConfig.load_or_exit(arguments.config)).run()
