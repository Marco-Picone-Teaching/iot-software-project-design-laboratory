""" The two kinds of file that the User Interface reads (FR-21, C-08) """

from enum import Enum


class FileType(Enum):
    """ Given with -t: it tells the program what to expect, and which options make sense """

    RACE = "race"   # the whole race: the processed dataset; the laps to show can be chosen (FR-24)
    LAP = "lap"     # a single lap, e.g. saved from the HTTP API (C-06): it must contain exactly one lap
