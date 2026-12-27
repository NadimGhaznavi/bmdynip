"""UC-02 and UC-03. Bind each management lifetime to one authorized request."""

from contextlib import closing

from pymysql import IntegrityError

from bmdynip.interface.AllocationDb import AllocationDb, stamp
from bmdynip.interface.PublicIpDb import utc_now


class Refused(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


def result(row):
    return dict(allocation=row['allocation'], membership=row['membership'], hostname=row['hostname'],
                state='active' if row['recordId'] else 'retired', launch=row['launch'],
                createdAt=stamp(row['createdAt']), retiredAt=stamp(row['retiredAt']))


class Allocations:
    def __init__(self, db_factory, domain, state, start, resolver):
        self.db_factory, self.domain, self.state = db_factory, domain, state
        self.start, self.resolver = start, resolver

    def execute(self, caller, operation, request):
        if operation == 'observe':
            return self.observe(caller, request)
        with closing(self.db_factory()) as db:
            store = AllocationDb(db)
            with self.state.lock() as acquired:
                if not acquired:
                    raise Refused(409, 'busy')
                try:
                    with db.transaction():
                        row = store.find(caller, request)
                        if row:
                            self.check(row, request)
                            if operation == 'retire' and row['recordId']:
                                store.retire(row)
                                row = store.find(caller, request)
                            return result(row)
                        if operation != 'start':
                            raise Refused(404, 'missing')
                        row = store.create(caller, request, self.domain)
                except IntegrityError as error:
                    if error.args[0] == 1062:
                        raise Refused(409, 'conflict') from None
                    raise
            # A crash after commit leaves launch unknown. Replay never launches twice.
            try:
                self.start()
            except OSError:
                store.launch(row, 'failed')
            else:
                store.launch(row, 'started')
            return result(row)

    def check(self, row, request):
        if row['hostname'] != request['hostname']:
            raise Refused(409, 'conflict')
        if 'membership' in request and row['membership'] != request['membership']:
            raise Refused(404, 'missing')

    def observe(self, caller, request):
        with closing(self.db_factory()) as db, db.transaction(read_only=True):
            store = AllocationDb(db)
            row = store.find(caller, request)
            if not row:
                raise Refused(404, 'missing')
            self.check(row, request)
            evidence = store.evidence(row)
        dns = None
        if row['recordId']:
            dns = self.resolver.check(row['hostname'], evidence['observed'])
            dns['checkedAt'] = utc_now()
        return dict(result(row), **evidence, dns=dns)
