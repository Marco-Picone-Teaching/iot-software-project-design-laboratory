""" The laps to show, chosen on the command line (FR-24) """

from dataclasses import dataclass


@dataclass(frozen=True)
class LapRange:
    """ The laps first..last, both included; by default all the laps of the file """

    first: int = 1
    last: int = 10_000

    @classmethod
    def parse(cls, text: str | None) -> "LapRange":
        """ None -> all the laps; '14' -> 14..14; '14-16' -> 14..16; raises ValueError for anything else """
        if text is None:
            return cls()
        first, _, last = text.partition("-")
        try:
            lap_range: LapRange = cls(int(first), int(last or first))
        except ValueError:
            raise ValueError(f"laps must be a lap (14) or a range of laps (14-16), not {text!r}") from None
        if lap_range.first < 1 or lap_range.last < lap_range.first:
            raise ValueError(f"laps must be a lap (14) or a range of laps (14-16), not {text!r}")
        return lap_range

    def text(self) -> str:
        """ 'lap 14' or 'laps 14-16', for the messages """
        return f"lap {self.first}" if self.first == self.last else f"laps {self.first}-{self.last}"

    def contains(self, lap: int) -> bool:
        return self.first <= lap <= self.last
