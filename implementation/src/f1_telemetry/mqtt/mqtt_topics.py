""" The MQTT topics of the system (ADR-0008, CTR.2.1) """


class MqttTopics:
    """
    {prefix}/drivers/{driverId}/telemetry      telemetry of one driver (C-01)
    {prefix}/drivers/{driverId}/events         events of one driver (C-02)
    The collector subscribes with the single-level wildcard + in place of the driver (ADR-0008).
    """

    TELEMETRY: str = "telemetry"
    EVENTS: str = "events"

    def __init__(self, prefix: str) -> None:
        self.prefix: str = prefix

    def telemetry(self, driver_id: str) -> str:
        return f"{self.prefix}/drivers/{driver_id}/{self.TELEMETRY}"

    def events(self, driver_id: str) -> str:
        return f"{self.prefix}/drivers/{driver_id}/{self.EVENTS}"

    def all_telemetry(self) -> str:
        return self.telemetry("+")

    def all_events(self) -> str:
        return self.events("+")

    def parse(self, topic: str) -> tuple[str, str] | None:
        """ (driver, channel) of a topic of the system, or None if the topic is not one of them """
        parts: list[str] = topic.split("/")
        expected_head: list[str] = self.prefix.split("/") + ["drivers"]
        if len(parts) != len(expected_head) + 2 or parts[:len(expected_head)] != expected_head:
            return None
        driver_id, channel = parts[-2], parts[-1]
        if not driver_id or channel not in (self.TELEMETRY, self.EVENTS):
            return None
        return driver_id, channel
