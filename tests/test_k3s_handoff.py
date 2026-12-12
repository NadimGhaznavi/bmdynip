"""Handoff boundary, replay and portable volume checks without a live cluster."""

import copy
import fcntl
import hashlib
import importlib.util
import io
import json
import socket
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

PILOT = Path(__file__).resolve().parents[1] / 'deploy/k3s'


def module(name):
    spec = importlib.util.spec_from_file_location(name, PILOT / (name + '.py'))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


manager = module('manager')
slot = module('slot')
runtime = module('runtime')


class RuntimeCommandTests(unittest.TestCase):
    def test_update_returns_updater_status_and_skips_it_during_drain(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(runtime, 'ADMISSION', Path(directory) / 'admission'),
            patch.object(runtime, 'DRAINING', Path(directory) / 'draining'),
            patch.object(sys, 'argv', ['runtime.py', 'update']),
            patch('os.geteuid', return_value=1000) as uid,
            patch('sys.stderr', new_callable=io.StringIO) as errors,
        ):
            self.assertEqual(runtime.main(), 1)
            self.assertIn('BMDynIP must run as root.', errors.getvalue())
            runtime.DRAINING.touch()
            self.assertEqual(runtime.main(), 0)
            uid.assert_called_once_with()


@unittest.skipUnless(sys.version_info >= (3, 11), 'Container runtime checks need Python 3.11+')
class VolumeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(slot, 'ROOT', self.root))
        self.source = self.root / 'initial'
        for directory in ['mysql/mysql', 'conf', 'data', 'credentials', 'cron']:
            (self.source / directory).mkdir(parents=True)
        (self.source / 'conf/bmdynip.json').write_text('{"domain":"example.com"}')
        (self.source / 'data/state.json').write_text('{"ip":"8.8.8.8","records":[]}')
        (self.source / 'cron/bmdynip').write_text('# disabled custom schedule')
        (self.source / 'credentials/database.env').write_text('test fixture')
        (self.source / 'credentials/database.env').chmod(0o600)
        (self.source / '.clean').touch()

    def transfer(self, source, target):
        with tempfile.TemporaryFile() as data:
            slot.export(source, data)
            data.seek(0)
            checksum = hashlib.file_digest(data, 'sha256').hexdigest()
            data.seek(0)
            slot.receive(target, checksum, data)
            data.seek(0)
            slot.receive(target, checksum, data)  # receipt lost; verify rather than overwrite

    def test_round_trip_and_stale_copy_is_not_reused(self):
        other = self.root / ('a' * 32)
        back = self.root / ('b' * 32)
        self.transfer(self.source, other)
        self.assertEqual((other / 'credentials/database.env').stat().st_mode & 0o777, 0o600)
        self.assertEqual((other / 'cron/bmdynip').read_text(), '# disabled custom schedule')
        (other / 'data/state.json').write_text('updated on second node')
        self.transfer(other, back)
        self.assertEqual((back / 'data/state.json').read_text(), 'updated on second node')
        self.assertNotEqual((self.source / 'data/state.json').read_bytes(), (back / 'data/state.json').read_bytes())

    def test_source_must_be_offline_and_clean(self):
        with (self.source / '.owner.lock').open('a') as lock, tempfile.TemporaryFile() as out:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                slot.export(self.source, out)
            fcntl.flock(lock, fcntl.LOCK_UN)
            (self.source / '.clean').unlink()
            with self.assertRaisesRegex(ValueError, 'clean shutdown'):
                slot.export(self.source, out)

    def test_restored_submission_check_includes_hostname_history_state_and_schedule(self):
        self.enterContext(patch.object(runtime, 'VOLUME', self.source))
        self.enterContext(patch.object(runtime, 'open_database', return_value=Mock()))
        ui = self.enterContext(patch.object(runtime, 'UiDb')).return_value
        schedule = self.enterContext(patch.object(runtime, 'RunnerSchedule')).return_value
        ui.snapshot.return_value = {'records': ['home'], 'messages': []}
        schedule.read.return_value = {'enabled': False, 'expression': '0 2 * * *'}
        first = runtime.submission_digest('example.com')
        schedule.read.return_value['enabled'] = True
        second = runtime.submission_digest('example.com')
        (self.source / 'data/state.json').unlink()
        third = runtime.submission_digest('example.com')
        ui.snapshot.return_value['messages'].append('DNS update submitted')
        fourth = runtime.submission_digest('example.com')
        self.assertEqual(len({first, second, third, fourth}), 4)

    def test_corrupt_and_escaping_archives_never_publish(self):
        target = self.root / ('c' * 32)
        with self.assertRaisesRegex(ValueError, 'checksum'):
            slot.receive(target, '0' * 64, io.BytesIO(b'truncated'))
        with io.BytesIO() as data:
            with tarfile.open(fileobj=data, mode='w') as archive:
                archive.addfile(tarfile.TarInfo('../escape'))
            digest = hashlib.sha256(data.getvalue()).hexdigest()
            data.seek(0)
            with self.assertRaisesRegex(ValueError, 'Unexpected'):
                slot.receive(target, digest, data)
        self.assertFalse(target.exists())

    def test_recently_drained_port_is_eligible_but_a_live_listener_is_not(self):
        try:
            listener = socket.socket()
        except PermissionError:
            self.skipTest('Test environment denies TCP sockets.')
        with listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            addr = listener.getsockname()
            with self.assertRaises(OSError):
                slot.check_web_port(addr[1])
            with socket.create_connection(addr, timeout=2) as client:
                connection, _ = listener.accept()
                connection.close()
                self.assertEqual(client.recv(1), b'')
        slot.check_web_port(addr[1])


@unittest.skipUnless(sys.version_info >= (3, 11), 'Container runtime checks need Python 3.11+')
class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(manager, 'OPS', Path(temp.name)))
        self.enterContext(patch.dict(manager.os.environ, BMDYNIP_CONTROL_IP='192.0.2.1'))
        self.workload = {'metadata': {'uid': 'workload', 'resourceVersion': '1'}, 'spec': {
            'replicas': 1, 'template': {'spec': {'nodeSelector': {manager.LABEL: 'wintermute'},
                'volumes': [{'name': 'volume', 'hostPath': {'path': manager.PREFIX + 'initial'}}]}}}}
        self.node = {'metadata': {'labels': {manager.LABEL: 'neuromancer', 'bmdynip-peer': 'true'}},
                     'spec': {}, 'status': {'conditions': [{'type': 'Ready', 'status': 'True'}]}}
        self.enterContext(patch.object(manager, 'get', side_effect=lambda resource, *args:
                                      self.node if resource.startswith('node/') else self.workload))
        self.pod = {'status': {'containerStatuses': [{'imageID': 'pinned'}]}}
        self.enterContext(patch.object(manager, 'helper', return_value=self.pod))
        self.enterContext(patch.object(manager, 'active_on', return_value=True))
        self.enterContext(patch.object(manager, 'app_pods', side_effect=lambda:
                                     [self.pod] if self.workload['spec']['replicas'] else []))
        self.enterContext(patch.object(manager, 'patch_workload', side_effect=self.patch_workload))
        self.enterContext(patch.object(manager, 'slot', side_effect=self.slot))
        opener = self.enterContext(patch.object(manager, 'build_opener'))
        opener.return_value.open.return_value.__enter__.side_effect = lambda: io.BytesIO(b'{"ready":true}')

    def slot(self, pod, command, *args, **options):
        if command == 'describe':
            return b'{"domain":"example.com","size":123}'
        if command in ('destination', 'preflight'):
            return json.dumps({'ip': '8.8.8.8', 'free': 2**32}).encode()
        if command == 'export':
            options['output'].write(b'cold archive')
        if command == 'receive':
            self.assertEqual(options['input_stream'].read(), b'cold archive')

    def patch_workload(self, workload, spec):
        workload['spec']['replicas'] = spec['replicas']
        if 'template' in spec:
            workload['spec']['template'] = copy.deepcopy(spec['template'])

    def start(self):
        return manager.request('migrate', ['wintermute', 'neuromancer'])

    def advance(self, state):
        state['phase'] = manager.advance(state)
        manager.save(state)

    def test_round_trip_and_lost_activation_reply(self):
        for source, target in [('wintermute', 'neuromancer'), ('neuromancer', 'wintermute')]:
            self.node['metadata']['labels'][manager.LABEL] = target
            state = manager.request('migrate', [source, target])
            for phase in ('stop', 'copy', 'activate', 'verify'):
                self.advance(state)
                self.assertEqual(state['phase'], phase)
            # API committed the placement but the worker died before recording 'verify'.
            state['phase'] = 'activate'
            with patch.object(manager, 'patch_workload', side_effect=AssertionError('activated twice')):
                self.advance(state)
            self.advance(state)
            self.assertEqual(state['phase'], 'complete')
            self.assertEqual(manager.placement(self.workload), (target, state['id']))

    def test_failed_preflight_and_concurrent_or_stale_requests(self):
        with self.assertRaisesRegex(ValueError, 'current placement'):
            manager.request('migrate', ['neuromancer', 'wintermute'])
        state = self.start()
        with self.assertRaisesRegex(ValueError, 'unfinished'):
            self.start()
        self.node['spec']['unschedulable'] = True
        with self.assertRaisesRegex(ValueError, 'schedulable'):
            self.advance(state)
        self.assertEqual(self.workload['spec']['replicas'], 1)

    def test_rollback_boundary(self):
        state = self.start()
        self.advance(state)
        self.advance(state)
        self.assertEqual(self.workload['spec']['replicas'], 0)
        manager.save(dict(state, error='copy failed'))
        restored = manager.request('rollback', [])
        self.advance(restored)
        self.assertEqual(restored['phase'], 'rolled-back')
        self.assertEqual(manager.placement(self.workload), ('wintermute', 'initial'))
        manager.save(dict(state, phase='activate', error='unknown API result'))
        with self.assertRaisesRegex(ValueError, 'accepted writes'):
            manager.request('rollback', [])
        self.assertEqual(manager.request('resume', [])['phase'], 'activate')
