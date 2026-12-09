""" The MQTT input of the collector: subscriptions and dispatch of the messages (ADR-0008, C-01, C-02) """

import logging
from typing import Any

import paho.mqtt.client as mqtt
from paho.mqtt.reasoncodes import ReasonCode

from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.mqtt.mqtt_topics import MqttTopics

logger: logging.Logger = logging.getLogger(__name__)


class MqttCollectorListener:
    """
    Subscribes to the telemetry and the events of every driver at every (re)connection, so that a restarted broker is
    followed by itself (QR-03), and gives every message to the DataCollector with the driver read from the topic.
    Paho calls these methods in its own network thread.
    """

    def __init__(self, collector: DataCollector, topics: MqttTopics) -> None:
        self.collector: DataCollector = collector
        self.topics: MqttTopics = topics

    def attach(self, client: mqtt.Client) -> None:
        client.on_connect = self.on_connect
        client.on_message = self.on_message

    def on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: ReasonCode,
                   properties: Any) -> None:
        if reason_code.is_failure:
            logger.error("connection to the broker refused: %s", reason_code)
            return
        client.subscribe([(self.topics.all_telemetry(), 0), (self.topics.all_events(), 1)])
        logger.info("connected to the broker, subscribed to %s and %s", self.topics.all_telemetry(),
                    self.topics.all_events())

    def on_message(self, client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
        parsed: tuple[str, str] | None = self.topics.parse(message.topic)
        if parsed is None:
            logger.warning("message on an unexpected topic %s discarded", message.topic)
            return
        driver_id, channel = parsed
        if channel == MqttTopics.TELEMETRY:
            self.collector.handle_telemetry(driver_id, message.payload)
        else:
            self.collector.handle_event(driver_id, message.payload)
