"""
JSON encoding of the events of the device (FS.4, CTR.1.4, C-02):

    {"type": "LAP_COMPLETED", "driverId": "ANT", "raceTime": 1511.671, "data": {"lapNumber": 14, "lapTime": 85.828}}
"""

import json
from typing import Any

from f1_telemetry.model.event_type import EventType
from f1_telemetry.model.race_event import RaceEvent

MIN_ABSOLUTE_TIME: float = 2 ** 28


class EventJsonCodec:
    """ Encodes and decodes the events; the decoding checks every field of CTR.1.4 """

    def encode(self, event: RaceEvent) -> str:
        data: dict[str, Any]
        if event.type is EventType.SESSION_STARTED:
            data = {"raceStartTime": event.race_start_time, "carNumber": event.car_number}
        elif event.type is EventType.LAP_COMPLETED:
            data = {"lapNumber": event.lap_number, "lapTime": event.lap_time}
        else:
            data = {"completedLaps": event.completed_laps}
        return json.dumps({"type": event.type.value, "driverId": event.driver_id, "raceTime": event.race_time,
                           "data": data})

    def decode(self, text: str | bytes | bytearray) -> RaceEvent:
        """ Raises ValueError with the reason if the event is not valid """
        try:
            message: Any = json.loads(text)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError(f"not JSON: {error}") from error
        if not isinstance(message, dict):
            raise ValueError("an event must be a JSON object")
        try:
            event_type: EventType = EventType(message.get("type"))
        except ValueError as error:
            raise ValueError(f"unknown event type: {message.get('type')!r}") from error
        driver_id: Any = message.get("driverId")
        race_time: Any = message.get("raceTime")
        data: Any = message.get("data")
        if not isinstance(driver_id, str) or not driver_id:
            raise ValueError(f"invalid driverId: {driver_id!r}")
        if not self._is_number(race_time) or race_time < 0:
            raise ValueError(f"invalid raceTime: {race_time!r}")
        if not isinstance(data, dict):
            raise ValueError("the event has no data object")
        if event_type is EventType.SESSION_STARTED:
            race_start_time: Any = data.get("raceStartTime")
            car_number: Any = data.get("carNumber")
            if not self._is_number(race_start_time) or race_start_time < MIN_ABSOLUTE_TIME:
                raise ValueError(f"invalid raceStartTime: {race_start_time!r}")
            if not self._is_integer(car_number):
                raise ValueError(f"invalid carNumber: {car_number!r}")
            return RaceEvent(event_type, driver_id, float(race_time), race_start_time=float(race_start_time),
                             car_number=car_number)
        if event_type is EventType.LAP_COMPLETED:
            lap_number: Any = data.get("lapNumber")
            lap_time: Any = data.get("lapTime")
            if not self._is_integer(lap_number) or lap_number < 1:
                raise ValueError(f"invalid lapNumber: {lap_number!r}")
            if not self._is_number(lap_time) or lap_time <= 0:
                raise ValueError(f"invalid lapTime: {lap_time!r}")
            return RaceEvent(event_type, driver_id, float(race_time), lap_number=lap_number, lap_time=float(lap_time))
        completed_laps: Any = data.get("completedLaps")
        if not self._is_integer(completed_laps) or completed_laps < 0:
            raise ValueError(f"invalid completedLaps: {completed_laps!r}")
        return RaceEvent(event_type, driver_id, float(race_time), completed_laps=completed_laps)

    @staticmethod
    def _is_number(value: Any) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @staticmethod
    def _is_integer(value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)
