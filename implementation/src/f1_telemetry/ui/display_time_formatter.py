""" Times for the label of the animation (ADR-0011) """


class DisplayTimeFormatter:
    """
    Times with one decimal, readable while they change 25 times a second. They are only shown: the times of the HTTP
    API, with the millisecond, are written by codec.TimeFormatter (CTR.1.5).
    """

    @staticmethod
    def lap_time(seconds: float) -> str:
        """ 83.456 -> '1:23.5' """
        minutes, rest = divmod(seconds, 60)
        return f"{int(minutes)}:{rest:04.1f}"

    @staticmethod
    def race_time(seconds: float) -> str:
        """ 1549.819 -> '0:25:49.8' """
        minutes, rest = divmod(seconds, 60)
        hours, minutes = divmod(int(minutes), 60)
        return f"{hours}:{minutes:02d}:{rest:04.1f}"
