"""Inspect or transfer a stopped, dedicated BMDynIP volume on this node."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile

from bmdynip.activity.sources.NetworkSource import NetworkSource
from bmdynip.constants.DBMDynIP import DBMDynIP
from bmdynip.interface.Configuration import Configuration
from bmdynip.interface.PublicIpService import PublicIpService

ROOT = Path('/slots')


def slot_path(name):
    if name != 'initial' and not re.fullmatch('[0-9a-f]{32}', name):
        raise ValueError('Invalid volume generation.')
    return ROOT / name


def check_web_port(port):
    with socket.socket() as listener:
        # Match HTTPServer: a recently drained peer can have TIME_WAIT sockets.
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(('0.0.0.0', port))
        listener.listen()


def preflight(domain, destination=False):
    NetworkSource().collect()
    if destination:
        check_web_port(DBMDynIP.CMDB_NETWORK[0][2])
    auth = os.environ.copy()
    auth['GDDY_PAT'] = Path('/run/godaddy/GDDY_PAT').read_text().strip()
    subprocess.run([DBMDynIP.GODADDY_CLI, 'dns', 'list', domain, '--type', 'A',
                    '--env', 'prod', '--output', 'json', '--timeout', '20s'],
                   env=auth, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=True, timeout=25)
    print(json.dumps({'ip': str(PublicIpService().current_address()),
                      'free': shutil.disk_usage(ROOT).free}))


def export(path, stream):
    with (path / '.owner.lock').open('a') as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not (path / '.clean').is_file():
            raise ValueError('Source has no clean shutdown receipt; refusing to copy.')
        subprocess.run(['tar', '--numeric-owner', '--exclude=./.owner.lock',
                        '-C', str(path), '-cf', '-', '.'], stdout=stream, check=True, timeout=1800)


def receive(path, checksum, stream):
    if not re.fullmatch('[0-9a-f]{64}', checksum):
        raise ValueError('Invalid transfer checksum.')
    with tempfile.TemporaryFile(dir=ROOT) as archive:
        shutil.copyfileobj(stream, archive)
        archive.seek(0)
        if hashlib.file_digest(archive, 'sha256').hexdigest() != checksum:
            raise ValueError('Volume transfer checksum mismatch.')
        archive.seek(0)
        with tarfile.open(fileobj=archive) as contents:
            for member in contents:
                parts = Path(member.name)
                if parts.is_absolute() or '..' in parts.parts or not (member.isdir() or member.isfile()):
                    raise ValueError('Unexpected file in dedicated volume.')
        with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
            staging = Path(temporary) / 'slot'
            staging.mkdir()
            candidate = path if path.exists() else staging
            if candidate == staging:
                archive.seek(0)
                subprocess.run(['tar', '--numeric-owner', '-xpf', '-', '-C', str(staging)],
                               stdin=archive, check=True, timeout=1800)
            archive.seek(0)
            subprocess.run(['tar', '--numeric-owner', '-df', '-', '-C', str(candidate)],
                           stdin=archive, check=True, timeout=1800)
            Configuration.domain(candidate / 'conf/bmdynip.json')
            if not (candidate / '.clean').is_file() or not (candidate / 'mysql/mysql').is_dir():
                raise ValueError('Incomplete cold volume.')
            if candidate == staging:
                staging.rename(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['describe', 'preflight', 'destination', 'export', 'receive'])
    parser.add_argument('value')
    parser.add_argument('checksum', nargs='?')
    args = parser.parse_args()
    os.umask(0o077)
    if args.operation in ('preflight', 'destination'):
        preflight(args.value, destination=args.operation == 'destination')
        return
    path = slot_path(args.value)
    if args.operation == 'describe':
        size = subprocess.check_output(['du', '-sb', str(path)], timeout=60).split()[0]
        print(json.dumps({'size': int(size), 'domain': Configuration.domain(path / 'conf/bmdynip.json')}))
    elif args.operation == 'export':
        export(path, sys.stdout.buffer)
    else:
        receive(path, args.checksum or '', sys.stdin.buffer)


if __name__ == '__main__':
    main()
