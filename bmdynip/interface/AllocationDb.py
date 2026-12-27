"""Durable allocation lifetimes and per-attempt evidence, independent of UI history."""

from datetime import timezone
from uuid import uuid4

from bmdynip.constants.DDbMgr import DDbMgr
from bmdynip.interface.TaggedValueDb import TaggedValueDb


def stamp(value):
    return value.replace(tzinfo=timezone.utc).isoformat() if value else None


class AllocationDb:
    def __init__(self, db):
        self.db = db

    def find(self, caller, request):
        rows = self.db.query(
            'SELECT * FROM DnsAllocation WHERE allocation=%s AND principal=%s '
            'AND application=%s AND environment=%s',
            (request['allocation'], caller, request['application'], request['environment']))
        return rows[0] if rows else None

    def create(self, caller, request, domain):
        record = self.db.insert('INSERT INTO DnsRecord (domain,name) VALUES (%s,%s)',
                                (domain, request['hostname'].split('.')[0]))
        self.db.execute(
            'INSERT INTO DnsAllocation (allocation,membership,principal,application,environment,'
            'hostname,recordId,createdAt) VALUES (%s,%s,%s,%s,%s,%s,%s,UTC_TIMESTAMP(6))',
            (request['allocation'], uuid4().hex, caller, request['application'], request['environment'],
             request['hostname'], record))
        return self.find(caller, request)

    def launch(self, row, outcome):
        self.db.execute('UPDATE DnsAllocation SET launch=%s WHERE membership=%s',
                        (outcome, row['membership']))
        row['launch'] = outcome

    def retire(self, row):
        self.db.execute('UPDATE DnsAllocation SET recordId=NULL, retiredAt=UTC_TIMESTAMP(6) '
                        'WHERE membership=%s', (row['membership'],))
        self.db.execute('DELETE FROM DnsRecord WHERE id=%s', (row['recordId'],))

    def evidence(self, row):
        tags = TaggedValueDb(self.db)
        wan = tags.role('wan')
        address = tags.get(wan, 'publicIpAddress') if wan else None
        checked = tags.get(wan, 'lastCheckedOn') if wan else None
        history = self.db.query(
            'SELECT address,outcome,startedAt,finishedAt FROM DnsAttempt '
            'WHERE membership=%s ORDER BY id DESC LIMIT 100', (row['membership'],))
        successes = self.db.query(
            "SELECT address,finishedAt FROM DnsAttempt WHERE membership=%s AND outcome='submitted' "
            'ORDER BY id DESC LIMIT 1', (row['membership'],))
        submitted = successes[0] if successes else None
        pending = bool(row['recordId'] and (
            not submitted or address != submitted['address'] or
            (wan and tags.get(wan, DDbMgr.DNS_BATCH_PENDING) is not None)))
        return dict(observed=address, observedAt=checked, pending=pending,
                    submitted=submitted['address'] if submitted else None,
                    submittedAt=stamp(submitted['finishedAt']) if submitted else None,
                    history=[dict(address=h['address'], outcome=h['outcome'],
                                  startedAt=stamp(h['startedAt']), finishedAt=stamp(h['finishedAt']))
                             for h in history])
