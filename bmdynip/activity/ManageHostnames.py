"""Change managed membership without holding the writer lock during launch."""

from contextlib import closing, contextmanager
import logging

from bmdynip.interface.DnsRecordDb import DnsRecordDb


class UpdaterBusy(Exception):
    """The updater owns the managed set for an in-flight submission."""


class ManageHostnames:
    def __init__(self, db_factory, state, messages, start_runner):
        self.db_factory = db_factory
        self.state = state
        self.messages = messages
        self.start_runner = start_runner

    @contextmanager
    def _writer(self):
        with closing(self.db_factory()) as db, self.state.lock() as acquired:
            if not acquired:
                raise UpdaterBusy()
            yield DnsRecordDb(db)

    def add(self, domain: str, name: str) -> tuple[int, bool]:
        with self._writer() as records:
            identity = records.add(domain, name)
        self.messages.append(f'Added {name.strip().lower()}.{domain}; starting the runner.')
        try:
            self.start_runner()
        except OSError:
            logging.exception('Hostname saved but the immediate runner could not start')
            self.messages.append('Hostname saved, but the runner could not start. Check the service log; '
                                 'retry manually or wait for the next enabled run.')
            return identity, False
        return identity, True

    def remove(self, identity: int) -> bool:
        with self._writer() as records:
            return records.remove(identity)
