""" The window of the User Interface: trajectory, speed, throttle and brake (FR-22, FR-25) """

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d.axes3d import Axes3D

from f1_telemetry.ui.car_samples import CarSamples


class TelemetryFigure:
    """
    The window has two parts:
    - left, the trajectory X, Y, Z in 3D, coloured by the race time: the colour tells WHEN the car was in each point;
    - right, speed, throttle and brake over the race time, with a dotted line at every lap change: the straights
      (full throttle, high speed) and the braking points of every lap are easy to see, and they repeat at every lap.

    The height Z changes much less than X and Y (a few metres against hundreds), so in the 3D view it is stretched by
    `z_scale` to make it visible; X and Y keep the same scale, so the track keeps its shape.
    """

    SIZE: tuple[float, float] = (15, 8)   # inches
    DPI: int = 120                        # of a saved picture

    def __init__(self, samples: CarSamples, z_scale: float) -> None:
        self.samples: CarSamples = samples
        self.figure: Figure = plt.figure(figsize=self.SIZE)
        self.figure.suptitle(f"Car telemetry – {samples.laps_text()}, {len(samples)} samples")
        grid = self.figure.add_gridspec(3, 2, width_ratios=(1.3, 1), height_ratios=(2, 2, 1))
        self.axes_3d: Axes3D = self._trajectory(self.figure.add_subplot(grid[:, 0], projection="3d"), z_scale)
        self.axes_speed: Axes = self.figure.add_subplot(grid[0, 1])
        self.axes_throttle: Axes = self.figure.add_subplot(grid[1, 1], sharex=self.axes_speed)
        self.axes_brake: Axes = self.figure.add_subplot(grid[2, 1], sharex=self.axes_speed)
        self._driving()
        self.figure.tight_layout()

    @property
    def axes_time(self) -> list[Axes]:
        """ The three charts over the race time, which share the time axis """
        return [self.axes_speed, self.axes_throttle, self.axes_brake]

    def save(self, path: Path) -> None:
        self.figure.savefig(path, dpi=self.DPI)

    @staticmethod
    def show() -> None:
        """ Opens the window and waits until it is closed """
        plt.show()

    def _trajectory(self, axes: Axes3D, z_scale: float) -> Axes3D:
        samples: CarSamples = self.samples
        scatter = axes.scatter(samples.x, samples.y, samples.z, c=samples.race_time, cmap="viridis", s=2)
        axes.set_xlabel("X (m)")
        axes.set_ylabel("Y (m)")
        axes.set_zlabel("Z (m)")
        x_range: float = max(samples.x) - min(samples.x)
        y_range: float = max(samples.y) - min(samples.y)
        z_range: float = max(max(samples.z) - min(samples.z), 1.0)
        axes.set_box_aspect((x_range, y_range, z_range * z_scale))
        axes.zaxis.set_major_locator(MaxNLocator(4))   # few labels on the short Z axis
        axes.set_title(f"Trajectory (Z stretched × {z_scale:g})")
        self.figure.colorbar(scatter, ax=axes, shrink=0.6, label="Race time (s)")
        return axes

    def _driving(self) -> None:
        samples: CarSamples = self.samples
        self.axes_speed.plot(samples.race_time, samples.speed, color="tab:blue", linewidth=0.8)
        self.axes_speed.set_ylabel("Speed (km/h)")
        self.axes_throttle.plot(samples.race_time, samples.throttle, color="tab:green", linewidth=0.8)
        self.axes_throttle.set_ylabel("Throttle (%)")
        self.axes_throttle.set_ylim(-5, 105)
        # the brake is on or off: a filled step, red where the brake is applied
        self.axes_brake.fill_between(samples.race_time, samples.brake, step="post", color="tab:red", linewidth=0)
        self.axes_brake.set_ylabel("Brake")
        self.axes_brake.set_ylim(0, 1.1)
        self.axes_brake.set_yticks([0, 1], ["off", "on"])
        lap_starts: list[float] = samples.lap_starts()
        for axes in self.axes_time:
            for start in lap_starts:   # a dotted line at every lap change
                axes.axvline(start, color="grey", linewidth=0.5, linestyle=":")
            axes.grid(alpha=0.3)
        self.axes_brake.set_xlabel("Race time (s)")
        self.axes_speed.set_title("Driving over time (dotted lines: lap changes)")
