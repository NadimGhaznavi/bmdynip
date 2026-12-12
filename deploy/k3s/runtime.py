"""Run the dedicated, socket-only MariaDB, web UI and cron in the active slot."""

import fcntl
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

from bmdynip.app.main import main as update
from bmdynip.app.database import open_database
from bmdynip.interface.Configuration import Configuration
from bmdynip.interface.DatabaseProvisioning import DatabaseProvisioning
from bmdynip.interface.RunnerSchedule import RunnerSchedule
from bmdynip.interface.UiDb import UiDb

VOLUME = Path('/volume')
DRAINING = Path('/run/bmdynip-draining')
SOCKET = '/run/mysqld/mysqld.sock'


def runner():
    with Path('/run/bmdynip-admission').open('a') as gate:
        fcntl.flock(gate, fcntl.LOCK_SH)
        return 0 if DRAINING.exists() else update()


def stop(process, timeout):
    if process.poll() is None:
        process.terminate()
    return process.wait(timeout=timeout)


def submission_digest(domain):
    with closing(open_database()) as db:
        snapshot = UiDb(db).snapshot(domain)
    saved = VOLUME / 'data/state.json'
    values = [snapshot, RunnerSchedule().read(), saved.read_text() if saved.exists() else None]
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def serve():
    os.umask(0o077)
    domain = Configuration.domain(Configuration.path())
    # mysqld drops to the mysql user; only its datadir needs to be accessible.
    VOLUME.chmod(0o711)
    for directory in ('data', 'credentials', 'cron'):
        (VOLUME / directory).mkdir(mode=0o700, exist_ok=True)
    Path('/run/bmdynip-node').write_text(os.environ['BMDYNIP_NODE_NAME'])
    if (VOLUME / 'localtime').is_file():
        zone = Path('/etc/localtime.bmdynip')
        shutil.copyfile(VOLUME / 'localtime', zone)
        zone.replace('/etc/localtime')
        time.tzset()
    runtime_socket = Path(SOCKET).parent
    runtime_socket.mkdir(exist_ok=True)
    shutil.chown(runtime_socket, 'mysql', 'mysql')
    dbdir = VOLUME / 'mysql'
    if not dbdir.exists():
        # Never publish a partially initialized datadir.
        staging = VOLUME / 'mysql.initializing'
        if staging.exists():
            shutil.rmtree(staging)
        subprocess.run(['mariadb-install-db', '--no-defaults', '--user=mysql',
                        '--skip-test-db', '--datadir=' + str(staging)], check=True, timeout=180)
        staging.rename(dbdir)
    database = subprocess.Popen(['mariadbd', '--no-defaults', '--user=mysql', '--skip-networking',
                                 '--socket=' + SOCKET, '--pid-file=/run/mysqld/bmdynip.pid',
                                 '--datadir=' + str(dbdir)])
    stopping = False

    def drain(signum, frame):
        nonlocal stopping
        stopping = True
        DRAINING.touch()

    signal.signal(signal.SIGTERM, drain)
    cron = web = None
    receipt = VOLUME / '.submission-digest'
    try:
        for _ in range(120):
            if database.poll() is not None:
                raise RuntimeError('MariaDB stopped during startup.')
            if subprocess.run(['mariadb-admin', '--no-defaults', '--socket=' + SOCKET, 'ping'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5).returncode == 0:
                break
            time.sleep(0.5)
        else:
            raise RuntimeError('MariaDB socket did not become ready.')
        DatabaseProvisioning(Path('/app/schema/bmdynip-schema-v1.sql'),
                             VOLUME / 'credentials/database.env', SOCKET).provision()
        # Optional logical import from the legacy host. Never import a shared server datadir.
        seed = VOLUME / 'initial.sql'
        if seed.exists():
            with seed.open('rb') as stream:
                subprocess.run(['mariadb', '--no-defaults', '--socket=' + SOCKET, 'bmdynip'],
                               stdin=stream, check=True, timeout=900)
            seed.unlink()
        RunnerSchedule().install()
        digest = submission_digest(domain)
        if receipt.exists():
            if receipt.read_text() != digest:
                raise ValueError('Restored hostnames, history, saved state or schedule differ from the source.')
            receipt.unlink()
        if not stopping:
            DRAINING.unlink(missing_ok=True)
            web = subprocess.Popen([sys.executable, '-m', 'bmdynip.server',
                                    '--drain-on-term', '--host', '0.0.0.0', '--port', '49700'])
            cron = subprocess.Popen(['/usr/sbin/cron', '-f'])
        while not stopping:
            if any(p.poll() is not None for p in (database, web, cron)):
                raise RuntimeError('A required application process stopped.')
            time.sleep(0.25)
    finally:
        DRAINING.touch()
        if cron:
            stop(cron, 10)
        if web:
            stop(web, 660)
        # Wait for cron children as well as UI-launched updaters. Late arrivals skip.
        with Path('/run/bmdynip-admission').open('a') as gate:
            fcntl.flock(gate, fcntl.LOCK_EX)
            try:
                if web is not None and stopping:
                    receipt.write_text(submission_digest(domain))
            finally:
                if stop(database, 120) != 0:
                    raise RuntimeError('MariaDB did not shut down cleanly.')


if __name__ == '__main__':
    if sys.argv[1:] == ['update']:
        sys.exit(runner())
    with (VOLUME / '.owner.lock').open('a') as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        clean = VOLUME / '.clean'
        clean.unlink(missing_ok=True)
        serve()
        clean.touch(mode=0o600)
