""" A driver or a lap that does not exist (FR-19) """


class NotFoundError(Exception):
    """ Raised by the DataCollector; the message names what was not found and becomes the error of CTR.1.8 """
