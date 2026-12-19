"""Cron entry point for BMDynIP."""

import argparse
import os
import subprocess
import sys

from bmdynip.activity.UpdatePublicIp import UpdatePublicIp
from bmdynip.activity.DiscoveryCoordinator import DiscoveryCoordinator
from bmdynip.app.database import open_database
from bmdynip.container.interface.RuntimeDb import SubmissionDb
from bmdynip.constants.DBMDynIP import DBMDynIP
from bmdynip.interface.Configuration import Configuration
from bmdynip.interface.GoDaddyCli import GoDaddyCli
from bmdynip.interface.IpState import IpState
from bmdynip.interface.PublicIpService import PublicIpService
from bmdynip.interface.DnsRecordDb import DnsRecordDb
from bmdynip.interface.PublicIpDb import PublicIpDb
from bmdynip.interface.StatusMessages import StatusMessages
from pymysql import MySQLError


def main() -> int:
    parser = argparse.ArgumentParser(description="Update configured GoDaddy A records to this host's public IPv4.")
    parser.add_argument("--version", action="version", version=DBMDynIP.VERSION)
    parser.parse_args()
    return run_update()


def run_update() -> int:
    if not Configuration.container() and os.geteuid() != 0:
        print("BMDynIP must run as root.", file=sys.stderr)
        return 1
    os.umask(0o077)
    state = IpState(Configuration.component("Saved state"))
    messages = StatusMessages(Configuration.component("Saved state") / DBMDynIP.STATUS_MESSAGES_FILE)
    try:
        with state.lock() as acquired:
            if not acquired:
                messages.append('Runner skipped: another updater is running.')
                return 0
            messages.append('Runner started; opening the database.')
            db = open_database()
            try:
                messages.append('Discovering local host and network configuration.')
                connection = DiscoveryCoordinator().run(db)
                records = DnsRecordDb(db).list_records()
                messages.append(f'Discovery complete; loaded {len(records)} hostname(s).')
                audit = PublicIpDb(db, connection)
                public_ip = PublicIpService()
                if not records:
                    audit.observe(public_ip.current_address())
                    messages.append('Public IPv4 observed; no hostnames to update.')
                    return 0
                messages.append('Using configured gddy authentication.')
                submitted = SubmissionDb(db) if Configuration.container() else state
                UpdatePublicIp(public_ip, GoDaddyCli(), submitted, audit, messages).run(records)
                messages.append('Runner complete.')
            finally:
                db.close()
    except MySQLError:
        messages.append('Runner failed: database unavailable. Check database availability and credentials.')
        print("BMDynIP: Database operation failed; check database availability and credentials.", file=sys.stderr)
        return 1
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        messages.append(f'Runner failed: {error}. The next run will retry.')
        print(f"BMDynIP: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
