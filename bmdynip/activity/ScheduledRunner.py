"""Coordinate scheduled launches in the shared deployment."""

from collections.abc import Callable
from datetime import datetime
import logging

from pymysql import MySQLError


class ScheduledRunner:
    """Poll once per observed minute. The persistent claim survives replacement."""

    def __init__(self, claim: Callable[[datetime], bool], start: Callable[[], None]):
        self.claim = claim
        self.start = start
        self.last_minute = None

    def tick(self, now: datetime, stopping: Callable[[], bool]) -> None:
        minute = int(now.timestamp()) // 60
        if minute == self.last_minute:
            return
        # A failed claim or launch must not spin on every HTTP poll.
        self.last_minute = minute
        try:
            if self.claim(now) and not stopping():
                self.start()
        except (OSError, ValueError, MySQLError):
            logging.error("Scheduled runner unavailable. Retrying next minute.")
