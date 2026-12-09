""" Times written for people (FS.6, CTR.1.5) """


class TimeFormatter:
    """ Both formats round to the millisecond first, so that 59.9996 s becomes 1:00.000 and not 0:60.000 """

    @staticmethod
    def lap_time(seconds: float) -> str:
        """ m:ss.sss, e.g. 85.828 -> '1:25.828' """
        milliseconds: int = round(seconds * 1000)
        minutes, rest = divmod(milliseconds, 60_000)
        return f"{minutes}:{rest // 1000:02d}.{rest % 1000:03d}"

    @staticmethod
    def race_time(seconds: float) -> str:
        """ h:mm:ss.sss, e.g. 1549.819 -> '0:25:49.819' """
        milliseconds: int = round(seconds * 1000)
        hours, rest = divmod(milliseconds, 3_600_000)
        minutes, rest = divmod(rest, 60_000)
        return f"{hours}:{minutes:02d}:{rest // 1000:02d}.{rest % 1000:03d}"
