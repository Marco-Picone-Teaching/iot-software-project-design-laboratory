""" What the device needs to send its messages, whatever the protocol """

from abc import ABC, abstractmethod

from f1_telemetry.model.race_event import RaceEvent
from f1_telemetry.model.telemetry_pack import TelemetryPack


class DevicePublisher(ABC):
    """ The device decides WHAT to send and WHEN (ADR-0001); a publisher decides HOW (MQTT, C-01 and C-02) """

    @abstractmethod
    def publish_telemetry(self, pack: TelemetryPack) -> None:
        """ The samples of one window (C-01) """

    @abstractmethod
    def publish_event(self, event: RaceEvent) -> None:
        """ One event of the race (C-02) """
