"""Persist application DNS records independently of CWM metadata."""

from ipaddress import IPv4Address
import re

from bmdynip.entity.DnsRecord import DnsRecord
from bmdynip.interface.DbMgr import DbMgr


class InvalidHostname(ValueError):
    """The supplied label cannot be managed in this zone."""


class DnsRecordDb:
    def __init__(self, db: DbMgr):
        self.db = db

    def find(self, identity: int) -> DnsRecord | None:
        rows = self.db.query('SELECT id, domain, name, address FROM DnsRecord WHERE id=%s', (identity,))
        return self._record(rows[0]) if rows else None

    @staticmethod
    def _record(row) -> DnsRecord:
        return DnsRecord(row['domain'], row['name'],
                         IPv4Address(row['address']) if row['address'] else None, id=row['id'])

    def list_records(self) -> tuple[DnsRecord, ...]:
        return tuple(self._record(row) for row in self.db.query(
            'SELECT id, domain, name, address FROM DnsRecord ORDER BY domain, name'))

    def add(self, domain: str, name: str) -> int:
        name = name.strip().lower()
        if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', name):
            raise InvalidHostname('Enter one hostname label, up to 63 characters.')
        if len(name + '.' + domain) > 253:
            raise InvalidHostname('Hostname exceeds the DNS name length limit.')
        with self.db.transaction():
            return self.db.insert('INSERT INTO DnsRecord (domain, name) VALUES (%s, %s)', (domain, name))

    def remove(self, identity: int) -> bool:
        with self.db.transaction():
            return bool(self.db.execute('DELETE FROM DnsRecord WHERE id=%s AND NOT EXISTS '
                                        '(SELECT 1 FROM DnsAllocation WHERE recordId=DnsRecord.id)', (identity,)))
