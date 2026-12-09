""" The laps of the race of one driver: /drivers/<driver_id>/laps (C-04) """

from typing import Any

from flask_restful import Resource

from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.collector.not_found_error import NotFoundError
from f1_telemetry.http.representations import Representations


class LapListResource(Resource):
    """ GET  200 the completed laps and the lap in progress, in order; 404 if the driver is unknown (C-04) """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]

    def get(self, driver_id: str) -> tuple[list[dict[str, Any]] | dict[str, Any], int]:
        try:
            return [Representations.lap_to_json(lap) for lap in self.collector.laps(driver_id)], 200
        except NotFoundError as reason:
            return Representations.error(str(reason), 404)
