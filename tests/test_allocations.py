"""Issue #2. Exercise the real writer and runner with controlled DNS and launchers."""

import base64
from http.client import HTTPSConnection
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import ssl
import unittest
from uuid import uuid4

from bmdynip.interface.ServiceAccess import ServiceAccess
from test_runner_integration import RunnerFixture, runner

MACHINE = 'bmops-dynip/localhost@DNS.TEST'
OPERATOR = 'operator@DNS.TEST'
REQUEST = dict(application='gallery', environment='dev', hostname='photos.example.test', allocation='a' * 32)
PREFIX = '/api/v1/allocations/'


def policy():
    return dict(service='HTTP/localhost@DNS.TEST', operators=[OPERATOR],
                grants=[dict(principal=MACHINE, application='gallery', environment='dev',
                             hostname=name + '.example.test', operations=['start', 'observe', 'retire'])
                        for name in ('photos', 'other')])


@unittest.skipUnless(os.environ.get('BMDYNIP_TEST_DB_SOCKET'), 'requires disposable MariaDB')
class AllocationTests(RunnerFixture):
    def setUp(self):
        super().setUp()
        access = ServiceAccess(policy(), self.server.domain)
        access.tls = None
        access.accept = lambda header: (header or None, None)
        self.server.access = access

    def call(self, operation, status=200, **fields):
        code, data = self.request(PREFIX + operation, 'POST', {**REQUEST, **fields},
                                  {'Authorization': MACHINE})
        self.assertEqual(code, status, data)
        return data

    def human(self, path, method='GET', data=None):
        return self.request(path, method, data, {'Authorization': OPERATOR})

    def test_recover_failed_launch_and_busy_writer(self):
        with self.state.lock():
            self.assertEqual(self.call('start', 409)['error'], 'busy')
        self.server.start_runner.side_effect = OSError('sensitive')
        first = self.call('start')
        self.assertEqual((first['state'], first['launch']), ('active', 'failed'))
        self.assertEqual(first, self.call('start'))
        self.server.start_runner.assert_called_once()
        self.assertIsNone(self.call('observe')['submitted'])
        self.assertEqual(runner.main(), 0)
        self.assertEqual(self.call('observe')['submitted'], '8.8.8.8')

    def test_scoped_history_survives_partial_batch(self):
        self.call('start')
        self.human('/api/records', 'POST', {'name': 'zulu'})
        self.assertEqual(runner.main(), 0)
        self.public_ip.return_value = IPv4Address('1.1.1.1')
        self.dns.side_effect = [None, OSError('zulu secret')]
        self.assertEqual(runner.main(), 1)
        self.dns_lookup.side_effect = None
        self.dns_lookup.return_value = dict(dnsAddresses=['8.8.8.8'], expectedAddress='1.1.1.1',
                                           status='Mismatch')
        reply = self.call('observe')
        self.assertTrue(reply['pending'] and reply['submittedAt'] and reply['observedAt'])
        self.assertEqual(reply['submitted'], '1.1.1.1')
        self.assertEqual(reply['dns']['status'], 'Mismatch')
        self.assertNotIn('zulu', json.dumps(reply))
        self.dns_lookup.return_value = dict(dnsAddresses=['1.1.1.1'], expectedAddress='1.1.1.1',
                                           status='Current')
        self.assertEqual(self.call('observe')['dns']['status'], 'Current')
        self.assertEqual(self.dns.call_count, 4)
        self.dns.side_effect = OSError('private')
        self.assertEqual(runner.main(), 1)
        reply = self.call('observe')
        self.assertEqual(reply['history'][0]['outcome'], 'failed')
        self.assertEqual(reply['submitted'], '1.1.1.1')
        self.assertNotIn('private', json.dumps(reply))

    def test_replay_while_launch_is_in_progress(self):
        replays = []
        self.server.start_runner.side_effect = lambda: replays.append(self.call('start'))
        first = self.call('start')
        self.assertEqual(first['membership'], replays[0]['membership'])
        self.assertEqual((first['launch'], replays[0]['launch']), ('started', 'unknown'))
        self.server.start_runner.assert_called_once()

    def test_access_and_conflicts(self):
        self.assertEqual(self.request('/api/snapshot')[0], 401)
        for path in ('/', '/api/snapshot', '/api/runner-schedule', '/api/records/1/dns'):
            self.assertEqual(self.request(path, headers={'Authorization': MACHINE})[0], 403)
        self.assertEqual(self.request('/ready')[0], 200)
        self.call('start', 403, application='other')
        self.call('start', 403, hostname='private.example.test')
        self.call('start', 400, hostname='bad.label.example.test')
        self.call('start', 400, hostname='photos.different.test')
        self.call('start', 400, address='8.8.8.8')
        self.call('observe', 404)
        self.human('/api/records', 'POST', {'name': 'other'})
        self.assertEqual(self.call('start', 409, hostname='other.example.test')['error'], 'conflict')
        self.call('start')
        self.call('start', 409, hostname='other.example.test')
        self.call('start', 409, allocation='b' * 32)
        self.call('retire', 404, membership='f'*32)
        snapshot = self.human('/api/snapshot')[1]
        record = next(r for r in snapshot['records'] if r['name'] == 'photos')
        self.assertTrue(record['allocated'])
        identity = record['id']
        self.assertEqual(self.human(f'/api/records/{identity}', 'DELETE')[0], 404)
        self.assertEqual(self.call('observe')['state'], 'active')
        self.assertEqual(self.server.start_runner.call_count, 2)

    def test_retirement_does_not_follow_replacement(self):
        first = self.call('start')
        self.assertEqual(runner.main(), 0)
        retired = self.call('retire', membership=first['membership'])
        self.assertEqual(retired['state'], 'retired')
        self.public_ip.return_value = IPv4Address('1.1.1.1')
        self.assertEqual(runner.main(), 0)
        self.dns.assert_called_once()
        self.assertEqual(self.call('start'), retired)
        second = self.call('start', allocation='b'*32)
        self.assertNotEqual(first['membership'], second['membership'])
        self.assertEqual(self.call('retire', membership=first['membership']), retired)
        historical = self.call('observe')
        self.assertIsNone(historical['dns'])
        self.assertEqual(historical['submitted'], '8.8.8.8')
        current = self.call('observe', allocation='b'*32)
        self.assertEqual((current['state'], current['history']), ('active', []))
        self.assertEqual(runner.main(), 0)
        self.assertEqual(self.call('observe', allocation='b'*32)['submitted'], '1.1.1.1')
        self.assertEqual(len(self.call('observe')['history']), 1)

    def use_https(self, root):
        for name in ('tls.crt', 'tls.key', 'http.keytab'):
            (self.root / name).symlink_to(root / ('HTTP.keytab' if name == 'http.keytab' else name))
        (self.root / 'service.json').write_text(json.dumps(policy()))
        self.server.access = ServiceAccess.load(self.root, self.server.domain)

    @unittest.skipUnless(os.environ.get('BMDYNIP_TEST_REALM'), 'requires private DNS.TEST realm')
    def test_real_https_negotiate(self):
        import gssapi as g
        root = Path(os.environ['BMDYNIP_TEST_REALM'])
        self.use_https(root)
        tls = ssl.create_default_context(cafile=str(root / 'tls.crt'))

        def exchange(path, caller=None, fields=None):
            headers = {'Content-Type': 'application/json'}
            if caller:
                def principal(value):
                    return g.Name(value, name_type=g.NameType.kerberos_principal)
                key = caller.split('/')[0].split('@')[0]
                creds = g.Credentials(name=principal(caller), usage='initiate',
                                      store={'client_keytab': str(root / (key + '.keytab')),
                                             'ccache': 'MEMORY:' + uuid4().hex})
                context = g.SecurityContext(name=principal(policy()['service']), creds=creds,
                                            mech=g.OID.from_int_seq('1.3.6.1.5.5.2'),
                                            flags=[g.RequirementFlag.mutual_authentication])
                headers['Authorization'] = 'Negotiate ' + base64.b64encode(context.step()).decode()
            client = HTTPSConnection('localhost', self.server.server_port, context=tls, timeout=5)
            self.addCleanup(client.close)
            client.request('POST' if fields else 'GET', path, json.dumps(fields) if fields else None, headers)
            response = client.getresponse()
            if caller:
                context.step(base64.b64decode(response.getheader('WWW-Authenticate').split()[1]))
                self.assertTrue(context.complete)
                self.assertEqual(context.mech, g.MechType.kerberos)
            return response.status

        self.assertEqual(exchange('/ready'), 200)
        self.assertEqual(exchange('/'), 401)
        self.assertEqual(exchange('/', OPERATOR), 200)
        self.assertEqual(exchange('/api/snapshot', MACHINE), 403)
        self.assertEqual(exchange(PREFIX + 'start', OPERATOR, REQUEST), 403)
        self.assertEqual(exchange(PREFIX + 'start', MACHINE, REQUEST), 200)
