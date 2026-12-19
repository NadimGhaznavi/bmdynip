"""Serve BMDynIP controls backed by MariaDB."""

import argparse
from contextlib import closing
from datetime import datetime
import json
import logging
import re
import signal
from urllib.parse import urlsplit

from pymysql import MySQLError, IntegrityError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path

from bmdynip.constants.DBMDynIP import DBMDynIP
from bmdynip.app.database import open_database
from bmdynip.container.interface.RuntimeDb import ScheduleDb
from bmdynip.interface.Credentials import Credentials
from bmdynip.interface.Configuration import Configuration
from bmdynip.interface.Network import Network
from bmdynip.interface.DnsRecordDb import DnsRecordDb
from bmdynip.interface.IpState import IpState
from bmdynip.interface.UiDb import UiDb
from bmdynip.interface.RunnerSchedule import RunnerSchedule
from bmdynip.interface.RunnerProcess import RunnerProcess
from bmdynip.interface.StatusMessages import StatusMessages
from bmdynip.interface.DnsLookup import DnsLookup


SERVER_DIR = files("bmdynip.server")
LOGO = SERVER_DIR / "static/bmdynip-logo.png"
if not LOGO.is_file():
    LOGO = Path(__file__).resolve().parents[2] / "pages/images/bmdynip-logo.png"
ASSETS = {
    "/": (SERVER_DIR / "static/index.html", "text/html; charset=utf-8"),
    "/static/style.css": (SERVER_DIR / "static/style.css", "text/css; charset=utf-8"),
    "/static/ui.js": (SERVER_DIR / "static/ui.js", "text/javascript; charset=utf-8"),
    "/static/api.js": (SERVER_DIR / "static/api.js", "text/javascript; charset=utf-8"),
    "/static/schedule.js": (SERVER_DIR / "static/schedule.js", "text/javascript; charset=utf-8"),
    "/pages/images/bmdynip-logo.png": (
        LOGO, "image/png"),
}


class ControlHandler(BaseHTTPRequestHandler):
    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(DBMDynIP.WEB_REQUEST_TIMEOUT)

    def do_GET(self) -> None:
        match = re.fullmatch(r'/api/records/([1-9][0-9]*)/dns', self.path)
        if match:
            self.api('dns', int(match[1]))
        elif self.path == '/api/runner-schedule':
            self.schedule()
        elif self.path == '/api/snapshot':
            self.api('snapshot')
        elif self.path == DBMDynIP.WEB_READY_PATH:
            self.api('ready')
        else:
            self.serve()

    def do_HEAD(self) -> None:
        if self.path == DBMDynIP.WEB_READY_PATH:
            self.api('ready')
        else:
            self.serve()

    def do_POST(self) -> None:
        if self.path == '/api/runner-schedule':
            self.schedule(mutating=True)
            return
        if self.path != '/api/records':
            self.respond(404, {'error': 'Not found.'})
            return
        self.api('add')

    def do_DELETE(self) -> None:
        match = re.fullmatch(r'/api/records/([1-9][0-9]*)', self.path)
        if match is None:
            self.respond(404, {'error': 'Not found.'})
            return
        self.api('remove', int(match[1]))

    def respond(self, status, value):
        body = json.dumps(value).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def allow_write(self):
        # JSON-only, same-origin writes prevent cross-site browser submissions.
        origin = self.headers.get('Origin')
        if ((origin and urlsplit(origin).netloc != self.headers.get('Host'))
                or self.headers.get('Sec-Fetch-Site') == 'cross-site'):
            self.respond(403, {'error': 'Cross-origin writes are not allowed.'})
            return False
        if self.headers.get('Content-Type') != 'application/json':
            self.respond(415, {'error': 'Use application/json.'})
            return False
        return True

    def schedule(self, mutating=False):
        if mutating and not self.allow_write():
            return
        try:
            if mutating:
                length = int(self.headers.get('Content-Length', '0'))
                if not 1 <= length <= 1024:
                    raise ValueError('Invalid request size.')
                values = json.loads(self.rfile.read(length))
                if not isinstance(values, dict) or set(values) != {'enabled', 'expression'}:
                    raise ValueError('Provide an enabled flag and a five-field cron expression.')
                values = self.server.runner_schedule.update(**values)
            else:
                values = self.server.runner_schedule.read()
            self.respond(200, {'schedule': values})
        except (ValueError, UnicodeError) as error:
            self.respond(400 if mutating else 503, {'error': str(error)})
        except (OSError, MySQLError):
            logging.error('Could not access the runner schedule')
            self.respond(503, {'error': 'Could not access the runner schedule. Check the service log and retry.'})

    def api(self, operation, identity=None):
        if operation in ('add', 'remove') and not self.allow_write():
            return
        messages = StatusMessages(self.server.state_directory / DBMDynIP.STATUS_MESSAGES_FILE)
        try:
            name = None
            if operation == 'add':
                length = int(self.headers.get('Content-Length', '0'))
                if not 1 <= length <= 1024:
                    raise ValueError('Invalid request size.')
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict) or set(data) != {'name'} or not isinstance(data['name'], str):
                    raise ValueError('Supply a hostname string.')
                name = data['name']
            db = self.server.db_factory()
            try:
                if operation in ('ready', 'snapshot', 'dns'):
                    snapshot = UiDb(db).snapshot(self.server.domain)
                    if operation == 'snapshot':
                        snapshot['messages'] = sorted(snapshot['messages'] + messages.snapshot(),
                                                      key=lambda entry: entry['timestamp'],
                                                      reverse=True)[:StatusMessages.LIMIT]
                    value, status = ({'ready': True} if operation == 'ready' else snapshot), 200
                else:
                    with IpState(self.server.state_directory).lock() as acquired:
                        if not acquired:
                            self.respond(409, {'error': 'The updater is running. Try again shortly.'})
                            return
                        with db.transaction():
                            records = DnsRecordDb(db)
                            if operation == 'add':
                                value, status = {'id': records.add(self.server.domain, name)}, 201
                            else:
                                removed = records.remove(identity)
                                value, status = ({'removed': True}, 200) if removed else ({'error': 'Record not found.'}, 404)
            finally:
                db.close()
            if operation == 'dns':
                record = next((row for row in snapshot['records'] if row['id'] == identity), None)
                if record is None:
                    self.respond(404, {'error': 'Record not found.'})
                    return
                value = DnsLookup().check(record['hostname'], snapshot['publicIp'] or record['address'])
            if operation == 'add':
                messages.append(f'Added {name.strip().lower()}.{self.server.domain}; starting the runner.')
                try:
                    self.server.start_runner()
                    value['runnerStarted'] = True
                except OSError:
                    logging.exception('Hostname saved but the immediate runner could not start')
                    messages.append('Hostname saved, but the runner could not start. Check the service log; '
                                    'the next scheduled run will retry.')
                    value['runnerStarted'] = False
            self.respond(status, value)
        except IntegrityError as error:
            if error.args[0] == 1062:
                self.respond(409, {'error': 'That hostname already exists.'})
            else:
                self.respond(503, {'error': 'Database operation failed.'})
        except MySQLError:
            self.respond(503, {'error': 'Database unavailable.'})
        except (ValueError, UnicodeError):
            if operation in ('ready', 'snapshot', 'dns'):
                self.respond(503, {'error': 'Server configuration unavailable.'})
            else:
                self.respond(400, {'error': 'Invalid hostname or request.'})
        except OSError:
            self.respond(503, {'error': 'Server configuration unavailable.'})

    def serve(self) -> None:
        asset = ASSETS.get(self.path.split("?", 1)[0])
        if asset is None:
            status, body, content_type = 404, b"Not found.\n", "text/plain; charset=utf-8"
        else:
            path, content_type = asset
            body = path.read_bytes()
            if path.name == "index.html":
                body = body.replace(b"{{ version }}", DBMDynIP.VERSION.encode("ascii"))
            status = 200
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class DrainingHTTPServer(ThreadingHTTPServer):
    """Stop accepting connections on SIGTERM, then join accepted requests on close."""

    daemon_threads = False

    def serve_forever(self, poll_interval=0.5):
        stopping = False

        def stop(signum, frame):
            nonlocal stopping
            stopping = True

        previous = signal.signal(signal.SIGTERM, stop)
        self.timeout = poll_interval
        try:
            last_minute = None
            while not stopping:
                if isinstance(self.runner_schedule, ScheduleDb):
                    now = datetime.now().astimezone()
                    minute = int(now.timestamp()) // 60
                    if minute != last_minute:
                        last_minute = minute
                        try:
                            if self.runner_schedule.claim(now) and not stopping:
                                self.start_runner()
                        except (OSError, ValueError, MySQLError):
                            logging.error("Scheduled runner unavailable. Retrying next minute.")
                if not stopping:
                    self.handle_request()
        finally:
            signal.signal(signal.SIGTERM, previous)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=DBMDynIP.VERSION)
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    parser.add_argument("--drain-on-term", action="store_true")
    args = parser.parse_args()
    try:
        host, port = Network().binding("http")
        host = host if args.host is None else args.host
        port = port if args.port is None else args.port
        Network.validate(host, port, "command line")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    state_directory = Configuration.component("Saved state")
    messages = StatusMessages(state_directory / DBMDynIP.STATUS_MESSAGES_FILE)
    schedule = RunnerSchedule()
    if Configuration.container():
        Credentials.mounted(DBMDynIP.CLUSTER_PAT, r"gd_pat_\S+")
        schedule = ScheduleDb(open_database)
        schedule.read()
    listener = DrainingHTTPServer if args.drain_on_term or Configuration.container() else ThreadingHTTPServer
    with closing(RunnerProcess(messages)) as runner, listener((host, port), ControlHandler) as server:
        server.db_factory = open_database
        server.domain = Configuration.domain(Configuration.path())
        server.state_directory = state_directory
        server.runner_schedule = schedule
        server.start_runner = runner.start
        print(f"BMDynIP Web UI: http://{host}:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
