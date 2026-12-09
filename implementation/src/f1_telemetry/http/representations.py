""" The representations of the HTTP API (CTR.1.5 - CTR.1.9): built from the model, never from the internal state """

import json
from typing import Any

from flask import Response

from f1_telemetry.codec.csv_lap_codec import CsvLapCodec
from f1_telemetry.codec.senml_aggregate_codec import SenmlAggregateCodec
from f1_telemetry.codec.senml_telemetry_codec import SenmlTelemetryCodec
from f1_telemetry.codec.time_formatter import TimeFormatter
from f1_telemetry.model.lap import Lap
from f1_telemetry.model.race_snapshot import RaceSnapshot
from f1_telemetry.model.telemetry_pack import TelemetryPack
from f1_telemetry.model.telemetry_sample import TelemetrySample
from f1_telemetry.model.window_aggregate import WindowAggregate


class Representations:
    """
    Turns the objects of the model into the bodies of the HTTP API: JSON dictionaries, that Flask-RESTful sends as
    application/json, or complete Responses for the media types of SenML and CSV. No state: every method is static.
    """

    @staticmethod
    def error(message: str, status: int) -> tuple[dict[str, Any], int]:
        """ An error of CTR.1.8: {"error": "..."} """
        return {"error": message}, status

    @staticmethod
    def lap_to_json(lap: Lap) -> dict[str, Any]:
        """ A lap of CTR.1.6 """
        return {
            "lapNumber": lap.lap_number,
            "status": lap.status.value,
            "startTime": lap.start_time,
            "lapTime": lap.lap_time,
            "lapTimeFormatted": TimeFormatter.lap_time(lap.lap_time) if lap.lap_time is not None else None,
        }

    @staticmethod
    def lap_summary_to_json(lap: Lap | None) -> dict[str, Any] | None:
        """ The lap summary of CTR.1.6, used for the last and the best lap """
        if lap is None or lap.lap_time is None:
            return None
        return {"lapNumber": lap.lap_number, "lapTime": lap.lap_time,
                "lapTimeFormatted": TimeFormatter.lap_time(lap.lap_time)}

    @staticmethod
    def race_to_json(race: RaceSnapshot) -> dict[str, Any]:
        """ The race of CTR.1.7; the latest aggregate is a SenML pack of one aggregate """
        latest: list[dict[str, Any]] | None = None
        if race.latest_aggregate is not None and race.race_start_time is not None:
            latest = SenmlAggregateCodec().records(race.driver_id, race.race_start_time, [race.latest_aggregate])
        return {
            "driver": race.driver_id,
            "carNumber": race.car_number,
            "status": race.status.value,
            "raceTime": race.race_time,
            "raceTimeFormatted": TimeFormatter.race_time(race.race_time),
            "currentLap": race.current_lap,
            "completedLaps": race.completed_laps,
            "lastLap": Representations.lap_summary_to_json(race.last_lap),
            "bestLap": Representations.lap_summary_to_json(race.best_lap),
            "latestTelemetry": latest,
        }

    @staticmethod
    def lap_senml_response(driver_id: str, race_start_time: float | None, samples: list[TelemetrySample]) -> Response:
        """
        The samples of a lap as one telemetry pack (CTR.1.2), `[]` if there are none: Flask-RESTful would send a list as
        application/json, so the Response is built here with the media type of SenML.
        """
        text: str = "[]"
        if samples and race_start_time is not None:
            text = SenmlTelemetryCodec().encode(TelemetryPack(driver_id, race_start_time, samples))
        return Response(text, status=200, mimetype=SenmlTelemetryCodec.MEDIA_TYPE)

    @staticmethod
    def lap_csv_response(lap: Lap, samples: list[TelemetrySample]) -> Response:
        """ The samples of a lap as CSV, with the columns of the processed dataset (CTR.1.9) """
        return Response(CsvLapCodec().encode(lap, samples), status=200, mimetype=CsvLapCodec.MEDIA_TYPE)

    @staticmethod
    def stats_senml_response(driver_id: str, race_start_time: float | None,
                             aggregates: list[WindowAggregate]) -> Response:
        """ The aggregates of a lap as one pack of aggregates (CTR.1.3), `[]` if there are none (C-07) """
        records: list[dict[str, Any]] = []
        if race_start_time is not None:
            records = SenmlAggregateCodec().records(driver_id, race_start_time, aggregates)
        return Response(json.dumps(records), status=200, mimetype=SenmlAggregateCodec.MEDIA_TYPE)
