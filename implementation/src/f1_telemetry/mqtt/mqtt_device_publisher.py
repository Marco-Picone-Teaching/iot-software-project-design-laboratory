""" The MQTT side of the device: telemetry with QoS 0, events with QoS 1, never retained (C-01, C-02) """

import logging

import paho.mqtt.client as mqtt

from f1_telemetry.codec.event_json_codec import EventJsonCodec
from f1_telemetry.codec.senml_telemetry_codec import SenmlTelemetryCodec
from f1_telemetry.device.device_publisher import DevicePublisher
from f1_telemetry.model.race_event import RaceEvent
from f1_telemetry.model.telemetry_pack import TelemetryPack
from f1_telemetry.mqtt.mqtt_topics import MqttTopics

logger: logging.Logger = logging.getLogger(__name__)


class MqttDevicePublisher(DevicePublisher):
    """
    Publishes on the topics of its driver. QoS 0 for the telemetry: losing one window is acceptable, the next one
    follows; QoS 1 for the events: a lost LAP_COMPLETED would leave a hole in the laps (FS.2, ADR-0008). With QoS 1 Paho
    keeps the message and sends it again until the broker confirms it, also after a reconnection.
    """

    TELEMETRY_QOS: int = 0
    EVENTS_QOS: int = 1

    def __init__(self, client: mqtt.Client, topics: MqttTopics) -> None:
        self.client: mqtt.Client = client
        self.topics: MqttTopics = topics
        self.telemetry_codec: SenmlTelemetryCodec = SenmlTelemetryCodec()
        self.event_codec: EventJsonCodec = EventJsonCodec()
        self._last_event: mqtt.MQTTMessageInfo | None = None
        self._lost_telemetry: int = 0   # telemetry messages lost since the connection was lost

    def publish_telemetry(self, pack: TelemetryPack) -> None:
        info: mqtt.MQTTMessageInfo = self.client.publish(
            self.topics.telemetry(pack.driver_id), self.telemetry_codec.encode(pack), qos=self.TELEMETRY_QOS,
            retain=False)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:   # QoS 0: not kept, lost (one log line per interruption)
            if self._lost_telemetry == 0:
                logger.warning("telemetry not published from race time %.3f: %s", pack.samples[-1].race_time,
                               mqtt.error_string(info.rc))
            self._lost_telemetry += 1
        elif self._lost_telemetry > 0:
            logger.info("telemetry published again: %d messages lost", self._lost_telemetry)
            self._lost_telemetry = 0

    def publish_event(self, event: RaceEvent) -> None:
        info: mqtt.MQTTMessageInfo = self.client.publish(
            self.topics.events(event.driver_id), self.event_codec.encode(event), qos=self.EVENTS_QOS, retain=False)
        self._last_event = info
        if info.rc not in (mqtt.MQTT_ERR_SUCCESS, mqtt.MQTT_ERR_NO_CONN):   # NO_CONN: queued, sent on reconnection
            logger.warning("event %s not published: %s", event.type.value, mqtt.error_string(info.rc))

    def wait_for_events(self, timeout_s: float) -> bool:
        """ Before disconnecting: waits until the broker has confirmed the last event (QoS 1); False on timeout """
        if self._last_event is None:
            return True
        try:
            self._last_event.wait_for_publish(timeout_s)
            return self._last_event.is_published()
        except RuntimeError:   # the message can no longer be sent (e.g. the client is disconnected)
            return False
