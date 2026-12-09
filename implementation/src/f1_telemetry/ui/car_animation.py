""" The car moving along the trajectory, at a chosen speed (FR-26, QR-06, ADR-0011) """

import bisect
import itertools
import time

from matplotlib.animation import FuncAnimation
from matplotlib.artist import Artist

from f1_telemetry.ui.car_samples import CarSamples
from f1_telemetry.ui.display_time_formatter import DisplayTimeFormatter
from f1_telemetry.ui.telemetry_figure import TelemetryFigure


class CarAnimation:
    """
    A red point moves along the trajectory, at `speed` times the real time; a red line marks the same time on the
    charts on the right, and a label gives lap, lap time, race time, speed, throttle and brake.

    The time of the animation follows the clock, not the frames (ADR-0011): at every frame the sample shown is the
    last one not after (clock time since the first frame) x speed, found with a binary search on the race times. When a
    frame takes long to draw, some samples are skipped, but the time stays right. Only the moving parts are drawn again
    at every frame (blit). The animation stops at the last sample.
    """

    FRAME_INTERVAL_MS: int = 40   # about 25 frames per second, if the drawing keeps up

    def __init__(self, figure: TelemetryFigure, speed: float) -> None:
        self.figure: TelemetryFigure = figure
        self.samples: CarSamples = figure.samples
        self.speed: float = speed
        self._clock_start: float | None = None   # set at the first frame: the time spent opening the window is not counted
        self.point, = figure.axes_3d.plot([], [], [], "o", color="red", markersize=8, animated=True)
        self.label = figure.axes_3d.text2D(0.02, 0.95, "", transform=figure.axes_3d.transAxes,
                                           verticalalignment="top", animated=True)
        self.cursors = [axes.axvline(self.samples.race_time[0], color="red", linewidth=1, animated=True)
                        for axes in figure.axes_time]
        # kept by the object: matplotlib stops an animation that nobody refers to
        self.animation: FuncAnimation = FuncAnimation(
            figure.figure, self._update, frames=itertools.count(), interval=self.FRAME_INTERVAL_MS, blit=True,
            cache_frame_data=False)

    def index_at(self, race_time: float) -> int:
        """ The last sample whose race time is not after `race_time` (the first one before the start) """
        return max(min(bisect.bisect_right(self.samples.race_time, race_time) - 1, len(self.samples) - 1), 0)

    def _update(self, _frame: int) -> list[Artist]:
        if self._clock_start is None:
            self._clock_start = time.perf_counter()
        race_time: float = self.samples.race_time[0] + (time.perf_counter() - self._clock_start) * self.speed
        index: int = self.index_at(race_time)
        samples: CarSamples = self.samples
        self.point.set_data_3d([samples.x[index]], [samples.y[index]], [samples.z[index]])
        self.label.set_text(
            f"lap {samples.lap[index]}  ·  lap time {DisplayTimeFormatter.lap_time(samples.lap_time[index])}  ·  "
            f"race time {DisplayTimeFormatter.race_time(samples.race_time[index])}\n"
            f"{samples.speed[index]:.0f} km/h  ·  throttle {samples.throttle[index]:.0f}%"
            f"{'  ·  BRAKE' if samples.brake[index] else ''}")
        for cursor in self.cursors:
            cursor.set_xdata([samples.race_time[index]])
        if index == len(samples) - 1 and self.animation.event_source is not None:
            self.animation.event_source.stop()   # the end of the data
        return [self.point, self.label, *self.cursors]
