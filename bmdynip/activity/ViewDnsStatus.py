"""Report submission history and independent resolver observations."""

from contextlib import closing

from bmdynip.interface.UiDb import UiDb


class ViewDnsStatus:
    def __init__(self, db_factory, messages, resolver):
        self.db_factory = db_factory
        self.messages = messages
        self.resolver = resolver

    def snapshot(self, domain: str) -> dict:
        with closing(self.db_factory()) as db:
            data = UiDb(db).snapshot(domain)
        # Each source has its own retention limit. Process chatter must not
        # evict the last DNS change from the operator's view.
        data['messages'] = sorted(data['messages'] + self.messages.snapshot(),
                                  key=lambda entry: entry['timestamp'], reverse=True)
        return data

    def lookup(self, identity: int) -> dict | None:
        with closing(self.db_factory()) as db:
            target = UiDb(db).dns_target(identity)
        if target is None:
            return None
        return self.resolver.check(*target)
