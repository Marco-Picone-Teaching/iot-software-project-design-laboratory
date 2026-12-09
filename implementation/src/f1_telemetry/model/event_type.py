""" The types of the events of the device (FS.4) """

from enum import Enum


class EventType(Enum):
    SESSION_STARTED = "SESSION_STARTED"
    LAP_COMPLETED = "LAP_COMPLETED"
    SESSION_ENDED = "SESSION_ENDED"
