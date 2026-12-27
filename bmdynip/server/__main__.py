"""Serve BMDynIP controls backed by MariaDB."""

import argparse
from contextlib import closing
from datetime import datetime
import json
import logging
import os
import re
import signal
from urllib.parse import urlsplit

from pymysql import MySQLError, IntegrityError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path

from bmdynip.activity.Allocations import Allocations, Refused
from bmdynip.interface.AllocationRequest import authorize
from bmdynip.interface.ServiceAccess import ServiceAccess, unique_fields
from bmdynip.activity.ManageHostnames import ManageHostnames, UpdaterBusy
from bmdynip.activity.ScheduledRunner import ScheduledRunner
from bmdynip.activity.ViewDnsStatus import ViewDnsStatus
from bmdynip.constants.DBMDynIP import DBMDynIP
from bmdynip.app.database import open_database
from bmdynip.container.interface.RuntimeDb import ScheduleDb
from bmdynip.interface.Credentials import Credentials
from bmdynip.interface.Configuration import Configuration
from bmdynip.interface.Network import Network
from bmdynip.interface.DnsRecordDb import InvalidHostname
from bmdynip.interface.IpState import IpState
from bmdynip.interface.UiDb import UiDb
from bmdynip.interface.RunnerSchedule import InvalidSchedule, RunnerSchedule
from bmdynip.interface.RunnerProcess import RunnerProcess
from bmdynip.interface.StatusMessages import StatusMessages
from bmdynip.interface.DnsLookup import DnsLookup


SERVER_DIR = files("bmdynip.server")
LOGO = SERVER_DIR / "static/bmdynip-logo.png"
if not LOGO.is_file():
    LOGO = Path(__file__).resolve().parents[2] / "pages/images/bmdynip-logo.png"
ASSETS = {
    "/": (SERVER_DIR / "static/index.html", "text/html; charset=utf-8"),
    "/static/ridge.png": (SERVER_DIR / "static/ridge.png", "image/png"),
    "/static/style.css": (SERVER_DIR / "static/style.css", "text/css; charset=utf-8"),
    "/static/ui.js": (SERVER_DIR / "static/ui.js", "text/javascript; charset=utf-8"),
    "/static/api.js": (SERVER_DIR / "static/api.js", "text/javascript; charset=utf-8"),
    "/static/schedule.js": (SERVER_DIR / "static/schedule.js", "text/javascript; charset=utf-8"),
    "/pages/images/bmdynip-logo.png": (
        LOGO, "image/png"),
}


class ControlHandler(BaseHTTPRequestHandler):
    def setup(self) -> None:
        self.request.settimeout(DBMDynIP.WEB_REQUEST_TIMEOUT)
        access = self.server.access
        if access and access.tls:
            self.request = access.tls.wrap_socket(self.request, server_side=True)
        super().setup()

    def parse_request(self):
        if not super().parse_request():
            return False
        if self.path == DBMDynIP.WEB_READY_PATH and self.command in ('GET', 'HEAD'):
            return True
        access = self.server.access
        if not access:
            self.respond(503, {'error': 'protected_service_unconfigured'})
            return False
        self.caller, self.reply_token = access.accept(self.headers.get('Authorization', ''))
        if not self.caller:
            self.respond(401, {'error': 'authentication_required'})
            return False
        if self.path.startswith('/api/v1/allocations/') and self.command == 'POST':
            return True
        if self.caller not in access.operators:
            self.respond(403, {'error': 'denied'})
            return False
        return True

    def end_headers(self):
        if hasattr(self, 'reply_token'):
            if self.reply_token:
                self.send_header('WWW-Authenticate', 'Negotiate ' + self.reply_token)
            elif not self.caller:
                self.send_header('WWW-Authenticate', 'Negotiate')
        super().end_headers()

    def allocation(self, operation):
        if not self.allow_write():
            return
        try:
            data = self.request_fields(None)
            server = self.server
            authorize(server.access, self.caller, operation, data, server.domain)
        except Refused as error:
            self.respond(error.status, {'error': error.code})
            return
        except (ValueError, RecursionError):
            self.respond(400, {'error': 'invalid'})
            return
        activity = Allocations(server.db_factory, server.domain, IpState(server.state_directory),
                               server.start_runner, DnsLookup())
        try:
            value = activity.execute(self.caller, operation, data)
        except Refused as error:
            self.respond(error.status, {'error': error.code})
        except (MySQLError, OSError, ValueError):
            self.respond(503, {'error': 'unavailable'})
        else:
            self.respond(200, value)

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
        machine = re.fullmatch('/api/v1/allocations/(start|observe|retire)', self.path)
        if machine:
            self.allocation(machine[1])
            return
        if self.path.startswith('/api/v1/'):
            self.respond(404, {'error': 'unknown_operation'})
            return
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

    def request_fields(self, fields):
        length = int(self.headers.get('Content-Length', '0'))
        if not 1 <= length <= DBMDynIP.WEB_BODY_LIMIT:
            raise ValueError('Invalid request size.')
        data = json.loads(self.rfile.read(length), object_pairs_hook=unique_fields)
        if not isinstance(data, dict) or (fields is not None and set(data) != fields):
            raise ValueError('Invalid request fields.')
        return data

    def schedule(self, mutating=False):
        if mutating:
            if not self.allow_write():
                return
            try:
                fields = self.request_fields({'enabled', 'expression'})
            except ValueError:
                self.respond(400, {'error': 'Provide an enabled flag and a five-field cron expression.'})
                return
        schedule = self.server.runner_schedule
        try:
            values = schedule.update(**fields) if mutating else schedule.read()
        except InvalidSchedule as error:
            if mutating:
                self.respond(400, {'error': str(error)})
            else:
                self.respond(503, {'error': 'Stored runner schedule is invalid.'})
            return
        except (ValueError, OSError, MySQLError):
            logging.error('Could not access the runner schedule')
            self.respond(503, {'error': 'Could not access the runner schedule. Check the service log and retry.'})
            return
        self.respond(200, {'schedule': values})

    def api(self, operation, identity=None):
        if operation in ('add', 'remove') and not self.allow_write():
            return
        if operation == 'add':
            try:
                name = self.request_fields({'name'})['name']
                if not isinstance(name, str):
                    raise ValueError('Supply a hostname string.')
            except ValueError:
                self.respond(400, {'error': 'Invalid hostname or request.'})
                return
        server = self.server
        messages = StatusMessages(server.state_directory / DBMDynIP.STATUS_MESSAGES_FILE)
        try:
            if operation == 'ready':
                with closing(server.db_factory()) as db:
                    UiDb(db).snapshot(server.domain)
                status, value = 200, {'ready': True}
            elif operation in ('snapshot', 'dns'):
                view = ViewDnsStatus(server.db_factory, messages, DnsLookup())
                value = view.snapshot(server.domain) if operation == 'snapshot' else view.lookup(identity)
                status = 200
            else:
                hosts = ManageHostnames(server.db_factory, IpState(server.state_directory),
                                        messages, server.start_runner)
                if operation == 'add':
                    saved, started = hosts.add(server.domain, name)
                    status, value = 201, {'id': saved, 'runnerStarted': started}
                else:
                    status, value = 200, {'removed': True} if hosts.remove(identity) else None
        except UpdaterBusy:
            status, value = 409, {'error': 'The updater is running. Try again shortly.'}
        except InvalidHostname:
            status, value = 400, {'error': 'Invalid hostname or request.'}
        except IntegrityError as error:
            if error.args[0] == 1062:
                status, value = 409, {'error': 'That hostname already exists.'}
            else:
                status, value = 503, {'error': 'Database operation failed.'}
        except MySQLError:
            status, value = 503, {'error': 'Database unavailable.'}
        except (ValueError, OSError):
            status, value = 503, {'error': 'Server configuration unavailable.'}
        if value is None:
            status, value = 404, {'error': 'Record not found.'}
        self.respond(status, value)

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
    scheduled_runner: ScheduledRunner | None = None

    def serve_forever(self, poll_interval=0.5):
        stopping = False

        def stop(signum, frame):
            nonlocal stopping
            stopping = True

        previous = signal.signal(signal.SIGTERM, stop)
        self.timeout = poll_interval
        try:
            while not stopping:
                if self.scheduled_runner is not None:
                    self.scheduled_runner.tick(datetime.now().astimezone(), lambda: stopping)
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
    shared = Configuration.container()
    if shared:
        Credentials.mounted(DBMDynIP.CLUSTER_PAT, r"gd_pat_\S+")
        schedule = ScheduleDb(open_database)
        schedule.read()
    else:
        schedule = RunnerSchedule()
    listener = DrainingHTTPServer if args.drain_on_term or shared else ThreadingHTTPServer
    with closing(RunnerProcess(messages)) as runner, listener((host, port), ControlHandler) as server:
        server.db_factory = open_database
        server.domain = Configuration.domain(Configuration.path())
        directory = os.environ.get('BMDYNIP_ACCESS')
        server.access = ServiceAccess.load(directory, server.domain) if directory is not None else None
        if server.access:
            with closing(open_database()) as db:
                db.query('SELECT membership FROM DnsAllocation LIMIT 0')
                db.query('SELECT membership FROM DnsAttempt LIMIT 0')
        server.state_directory = state_directory
        server.runner_schedule = schedule
        server.start_runner = runner.start
        if shared:
            server.scheduled_runner = ScheduledRunner(schedule.claim, runner.start)
        scheme = 'https' if server.access else 'http'
        print(f"BMDynIP {scheme} listener on {host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
