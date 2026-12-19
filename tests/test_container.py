"""Exercise release inputs, scheduling and persistent submission state."""

from datetime import datetime, timezone
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
from uuid import uuid4

from bmdynip.app.database import open_database
from bmdynip.constants.DBMDynIP import DBMDynIP
from bmdynip.container.interface.DbMgr import DbMgr
from bmdynip.container.interface.RuntimeDb import ScheduleDb, SubmissionDb
from bmdynip.entity.DnsRecord import DnsRecord
from bmdynip.interface.GoDaddyCli import GoDaddyCli

ROOT = Path(__file__).resolve().parents[1]


class ContainerTests(unittest.TestCase):
    def test_pins(self):
        skills = ROOT / ".agents/skills"
        for source in (skills / "bmforge-containerization/assets/scripts").iterdir():
            self.assertEqual(source.read_bytes(), (ROOT / "scripts" / source.name).read_bytes())
        self.assertEqual((skills / "bmforge-db-server/assets/DbMgr.py").read_bytes(),
                         (ROOT / "bmdynip/container/interface/DbMgr.py").read_bytes())
        cfg = json.loads((ROOT / "container.json").read_text())
        credentials = json.loads((ROOT / "credentials.json").read_text())["credentials"]
        for key, value in cfg["database"].items():
            self.assertEqual(value, credentials["database"][key])
        self.assertEqual(cfg["database"]["host"], DBMDynIP.CLUSTER_HOST)

    def test_calendar(self):
        sunday = datetime(2026, 12, 20, 17, 5, tzinfo=timezone.utc)
        for expression in ("*/5 * * * *", "5 17 * DEC 7", "5 17 18 12 SUN", "5 17 20 * MON"):
            self.assertTrue(ScheduleDb.matches(expression, sunday), expression)
        for expression in ("*/10 * * * *", "5 17 * * MON", "5 17 18 * *", "5 17 19 12 SAT"):
            self.assertFalse(ScheduleDb.matches(expression, sunday), expression)

    @patch.dict(os.environ, BMDYNIP_CONTAINER="1")
    def test_missing_mounts_fail_before_dns_or_database(self):
        with patch.object(DBMDynIP, "CLUSTER_PASSWORD", "/nonexistent/database"), \
                patch.object(DBMDynIP, "CLUSTER_PAT", "/nonexistent/godaddy"), \
                patch("subprocess.run") as command:
            with self.assertRaises(FileNotFoundError):
                open_database()
            with self.assertRaises(FileNotFoundError):
                GoDaddyCli().replace(DnsRecord("example.com", "home", IPv4Address("192.0.2.1")))
            command.assert_not_called()

    @unittest.skipUnless(os.getenv("BMDYNIP_TEST_DB_SOCKET"), "requires disposable MariaDB")
    def test_shared_state_survives_replacement(self):
        socket = os.environ["BMDYNIP_TEST_DB_SOCKET"]
        name = "bmdynip_container_" + uuid4().hex
        client = ["mariadb", "--no-defaults", "--socket=" + socket, "--user=root"]

        def sql(statement):
            subprocess.run(client, input=statement, text=True, check=True, timeout=30)

        sql(f"CREATE DATABASE {name};")
        self.addCleanup(sql, f"DROP DATABASE {name};")
        ddl = subprocess.check_output([str(ROOT / "deploy/container/schema.sh")], text=True, timeout=10)
        sql(f"USE {name};\n" + ddl)

        def connection():
            return DbMgr(host="localhost", port=3306, database=name, unix_socket=socket, user="root", password="")

        schedule = ScheduleDb(connection)
        now = datetime(2026, 12, 20, 17, 5, tzinfo=timezone.utc)
        self.assertFalse(schedule.claim(now))
        schedule.update(True, "*/5 * * * *")
        self.assertTrue(schedule.claim(now))
        self.assertFalse(ScheduleDb(connection).claim(now))
        address = IPv4Address("192.0.2.1")
        records = (DnsRecord("example.com", "home", address),)
        with connection() as db:
            self.assertFalse(SubmissionDb(db).is_current(address, records))
            SubmissionDb(db).save(address, records)
        sql(f"USE {name};\n" + ddl)
        self.assertTrue(schedule.read()["enabled"])
        with connection() as db:
            self.assertTrue(SubmissionDb(db).is_current(address, records))
            self.assertFalse(SubmissionDb(db).is_current(address, ()))
            self.assertEqual(db.query("SELECT table_name FROM information_schema.tables WHERE "
                                      "table_schema=database() AND table_collation <> 'utf8mb4_unicode_ci'"), [])
