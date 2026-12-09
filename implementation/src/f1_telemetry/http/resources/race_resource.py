""" The race of one driver: /drivers/<driver_id>/race (C-03) """

from typing import Any

from flask_restful import Resource

from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.collector.not_found_error import NotFoundError
from f1_telemetry.http.representations import Representations


class RaceResource(Resource):
    """ GET  200 the state of the race; 404 if the driver is unknown (C-03) """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]

    def get(self, driver_id: str) -> tuple[dict[str, Any], int]:
        try:
            return Representations.race_to_json(self.collector.race(driver_id)), 200
        except NotFoundError as reason:
            return Representations.error(str(reason), 404)
