""" One lap of the race of one driver: /drivers/<driver_id>/laps/<lap_number> (C-05) """

from typing import Any

from flask_restful import Resource

from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.collector.not_found_error import NotFoundError
from f1_telemetry.http.representations import Representations


class LapResource(Resource):
    """ GET  200 the lap; 404 if the driver is unknown or the lap is not in the list of the laps (C-05) """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]

    def get(self, driver_id: str, lap_number: int) -> tuple[dict[str, Any], int]:
        try:
            return Representations.lap_to_json(self.collector.lap(driver_id, lap_number)), 200
        except NotFoundError as reason:
            return Representations.error(str(reason), 404)
