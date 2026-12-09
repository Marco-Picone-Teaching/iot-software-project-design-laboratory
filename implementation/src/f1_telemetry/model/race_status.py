""" The status of the race of a driver in the collector (DM.2.2) """

from enum import Enum


class RaceStatus(Enum):
    NOT_STARTED = "not_started"
    RUNNING = "running"
    FINISHED = "finished"
