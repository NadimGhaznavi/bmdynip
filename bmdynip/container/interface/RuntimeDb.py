"""Persist the pod's schedule and last completed DNS submission across moves."""

from contextlib import closing
from datetime import datetime
import json

from crontab import CronSlices

from bmdynip.interface.IpState import IpState
from bmdynip.interface.RunnerSchedule import RunnerSchedule


class SubmissionDb:
    def __init__(self, db):
        self.db = db

    def is_current(self, address, records):
        rows = self.db.query("SELECT snapshot FROM RunnerState WHERE id=1")
        if not rows:
            raise ValueError("Missing runner state. Initialize the container schema.")
        saved = rows[0]["snapshot"]
        return saved is not None and json.loads(saved) == IpState._snapshot(address, records)

    def save(self, address, records):
        snapshot = json.dumps(IpState._snapshot(address, records))
        self.db.execute("UPDATE RunnerState SET snapshot=%s WHERE id=1", (snapshot,))


class ScheduleDb:
    def __init__(self, db_factory):
        self.db_factory = db_factory

    @staticmethod
    def _read(db):
        rows = db.query("SELECT enabled, expression FROM RunnerState WHERE id=1")
        if not rows:
            raise ValueError("Missing runner schedule. Initialize the container schema.")
        return RunnerSchedule.validate(bool(rows[0]["enabled"]), rows[0]["expression"])

    def read(self):
        with closing(self.db_factory()) as db:
            return self._read(db)

    def update(self, enabled, expression):
        values = RunnerSchedule.validate(enabled, expression)
        with closing(self.db_factory()) as db, db.transaction():
            db.execute("UPDATE RunnerState SET enabled=%s, expression=%s WHERE id=1",
                       (enabled, values["expression"]))
            # An unchanged row and a missing row can both report zero updates.
            return self._read(db)

    @staticmethod
    def matches(expression: str, now: datetime) -> bool:
        minute, hour, day, month, weekday = CronSlices(expression)
        if now.minute not in list(minute) or now.hour not in list(hour) or now.month not in list(month):
            return False
        dom = now.day in list(day)
        dow = now.isoweekday() % 7 in list(weekday)
        fields = expression.split()
        # Cron uses OR only if both day fields are restricted.
        if fields[2].startswith("*") or fields[4].startswith("*"):
            return dom and dow
        return dom or dow

    def claim(self, now: datetime) -> bool:
        """Claim a due minute once, including across a pod replacement."""
        with closing(self.db_factory()) as db:
            values = self._read(db)
            if not values["enabled"] or not self.matches(values["expression"], now):
                return False
            minute = int(now.timestamp()) // 60
            return db.execute("UPDATE RunnerState SET lastMinute=%s WHERE id=1 AND enabled=1 "
                              "AND expression=%s AND lastMinute < %s",
                              (minute, values["expression"], minute)) == 1
