""" The stats of one lap: /drivers/<driver_id>/laps/<lap_number>/stats (C-07) """

from typing import Any

from flask import Response
from flask_restful import Resource

from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.collector.not_found_error import NotFoundError
from f1_telemetry.http.representations import Representations


class LapStatsResource(Resource):
    """ GET  200 the aggregates of the lap as one SenML pack; 404 if the driver or the lap is not found (C-07) """

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]

    def get(self, driver_id: str, lap_number: int) -> Response | tuple[dict[str, Any], int]:
        try:
            race_start_time, aggregates = self.collector.lap_stats(driver_id, lap_number)
        except NotFoundError as reason:
            return Representations.error(str(reason), 404)
        return Representations.stats_senml_response(driver_id, race_start_time, aggregates)
