""" The HTTP API of the collector (FS.6, CTR.3): the Flask application with its RESTful resources (SWD.5.4) """

from flask import Flask, Response, request
from flask_restful import Api, Resource
from werkzeug.exceptions import MethodNotAllowed, NotFound

from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.http.resources.lap_list_resource import LapListResource
from f1_telemetry.http.resources.lap_resource import LapResource
from f1_telemetry.http.resources.lap_stats_resource import LapStatsResource
from f1_telemetry.http.resources.lap_telemetry_resource import LapTelemetryResource
from f1_telemetry.http.resources.race_resource import RaceResource


class CollectorHttpApi(Api):
    """
    Builds the Flask application and registers every resource on its path, giving it the DataCollector. The errors
    raised by the framework itself (404 for an unknown path, e.g. a lap number that is not an integer; 405 for a method
    other than GET) are written as every other error (CTR.1.8).
    """

    DRIVER: str = "/drivers/<string:driver_id>"
    LAP: str = DRIVER + "/laps/<int:lap_number>"

    def __init__(self, collector: DataCollector) -> None:
        self.app: Flask = Flask(__name__)
        super().__init__(self.app, catch_all_404s=True)
        resources: list[tuple[type[Resource], str]] = [
            (RaceResource, self.DRIVER + "/race"),
            (LapListResource, self.DRIVER + "/laps"),
            (LapResource, self.LAP),
            (LapTelemetryResource, self.LAP + "/telemetry"),
            (LapStatsResource, self.LAP + "/stats"),
        ]
        for resource, path in resources:
            self.add_resource(resource, path, resource_class_kwargs={"collector": collector})

    def handle_error(self, e: Exception) -> Response:
        if isinstance(e, MethodNotAllowed):
            response: Response = self.make_response(
                {"error": f"method {request.method} not allowed on {request.path}"}, 405)
            response.headers["Allow"] = ", ".join(e.valid_methods or [])
            return response
        if isinstance(e, NotFound):
            return self.make_response({"error": f"resource {request.path} not found"}, 404)
        return self.make_response({"error": "internal error"}, 500)
