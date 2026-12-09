""" The telemetry of one lap: /drivers/<driver_id>/laps/<lap_number>/telemetry (C-06, ADR-0010) """

from typing import Any

from flask import Response, request
from flask_restful import Resource

from f1_telemetry.codec.csv_lap_codec import CsvLapCodec
from f1_telemetry.codec.senml_telemetry_codec import SenmlTelemetryCodec
from f1_telemetry.collector.data_collector import DataCollector
from f1_telemetry.collector.not_found_error import NotFoundError
from f1_telemetry.http.representations import Representations


class LapTelemetryResource(Resource):
    """
    GET  200 the samples of the lap, in SenML or CSV as asked by the Accept header (ADR-0010); 404 if the driver or the
    lap is not found; 406 if the client accepts neither format (C-06).
    """

    # in order of preference: SenML when the client accepts both, or sends no Accept header
    MEDIA_TYPES: list[str] = [SenmlTelemetryCodec.MEDIA_TYPE, CsvLapCodec.MEDIA_TYPE]

    def __init__(self, **kwargs: Any) -> None:
        self.collector: DataCollector = kwargs["collector"]

    def get(self, driver_id: str, lap_number: int) -> Response | tuple[dict[str, Any], int]:
        media_type: str | None = self._media_type()
        if media_type is None:
            return Representations.error(
                f"the telemetry of a lap is available only as {' or '.join(self.MEDIA_TYPES)}", 406)
        try:
            race_start_time, lap, samples = self.collector.lap_telemetry(driver_id, lap_number)
        except NotFoundError as reason:
            return Representations.error(str(reason), 404)
        if media_type == CsvLapCodec.MEDIA_TYPE:
            return Representations.lap_csv_response(lap, samples)
        return Representations.lap_senml_response(driver_id, race_start_time, samples)

    def _media_type(self) -> str | None:
        """ The format asked by the client; SenML without an Accept header; None if it accepts neither format """
        if not request.accept_mimetypes:
            return self.MEDIA_TYPES[0]
        return request.accept_mimetypes.best_match(self.MEDIA_TYPES)
