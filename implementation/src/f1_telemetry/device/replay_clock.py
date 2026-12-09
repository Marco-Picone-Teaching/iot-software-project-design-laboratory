""" The clock of the replay: race time on a fixed grid of 1 s, mapped to the wall time (ADR-0001) """

import time


class ReplayClock:
    """
    Send k covers the window [k - 1, k) s of race time and is done at the wall time `start + k / speed`. Every send
    time is computed from the start, never from the previous send: waiting a little too long once does not delay all
    the following sends (no drift, QR-01). When the program is late, the send is done at once.
    """

    WINDOW_S: int = 1   # s of race time: the window of a telemetry message and the period of the sends (FS.1)

    def __init__(self, speed: float) -> None:
        self.speed: float = speed
        self._start: float = 0.0

    def start(self) -> None:
        self._start = time.monotonic()   # monotonic: not affected by changes of the system clock

    def window_end(self, send: int) -> int:
        """ Race time at the end of the window of send `send` (from 1): a whole number of seconds """
        return send * self.WINDOW_S

    def wait_for(self, send: int) -> None:
        """ Sleeps until the wall time of send `send` """
        delay: float = self._start + self.window_end(send) / self.speed - time.monotonic()
        if delay > 0:
            time.sleep(delay)
