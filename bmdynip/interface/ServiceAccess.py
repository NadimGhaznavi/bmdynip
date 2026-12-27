"""Verify the HTTP service identity and enforce exact operator and allocation grants."""

import base64
import json
from pathlib import Path
import re
import ssl


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate field')
        result[key] = value
    return result


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


class ServiceAccess:
    def __init__(self, data, domain):
        if (not isinstance(data, dict) or set(data) != {'service', 'operators', 'grants'}
                or not matches(r'HTTP/[a-z0-9.-]+@[A-Z0-9.-]+', data['service'])
                or not isinstance(data['operators'], list) or not isinstance(data['grants'], list)):
            raise ValueError('Invalid service policy')
        self.service = data['service']
        realm = re.escape(self.service.split('@')[1])
        if not all(matches(r'[A-Za-z0-9._-]+@' + realm, p) for p in data['operators']):
            raise ValueError('Invalid operator')
        self.operators = frozenset(data['operators'])
        self.grants = {}
        for grant in data['grants']:
            if (not isinstance(grant, dict)
                    or grant.keys() != {'principal', 'application', 'environment', 'hostname', 'operations'}
                    or not matches(r'[a-zA-Z0-9._-]+/[a-z0-9.-]+@' + realm, grant['principal'])
                    or len(grant['principal']) > 255
                    or not matches('[a-z][a-z0-9-]{0,39}', grant['application'])
                    or grant['environment'] not in ('dev', 'qa', 'prod')
                    or not matches(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.' + re.escape(domain),
                                   grant['hostname']) or len(grant['hostname']) > 253
                    or not isinstance(grant['operations'], list) or not grant['operations']
                    or any(op not in ('start', 'observe', 'retire') for op in grant['operations'])):
                raise ValueError('Invalid allocation grant')
            key = grant['principal'], grant['application'], grant['environment'], grant['hostname']
            if key in self.grants:
                raise ValueError('Duplicate grant')
            self.grants[key] = frozenset(grant['operations'])

    @classmethod
    def load(cls, directory, domain):
        directory = Path(directory)
        data = json.loads((directory / 'service.json').read_text(), object_pairs_hook=unique_fields)
        policy = cls(data, domain)
        policy.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        policy.tls.minimum_version = ssl.TLSVersion.TLSv1_2
        policy.tls.load_cert_chain(directory / 'tls.crt', directory / 'tls.key')
        policy.accept = Negotiate(policy.service, directory / 'http.keytab')
        return policy


class Negotiate:
    def __init__(self, service, keytab):
        import gssapi
        self.service = service
        self.creds = gssapi.Credentials(
            name=gssapi.Name(service, name_type=gssapi.NameType.kerberos_principal),
            usage='accept', store={'keytab': str(keytab)})

    def __call__(self, header):
        import gssapi
        scheme, _, value = header.partition(' ')
        if scheme.lower() != 'negotiate' or not value:
            return None, None
        try:
            context = gssapi.SecurityContext(creds=self.creds, usage='accept')
            reply = context.step(base64.b64decode(value, validate=True))
            flags = gssapi.RequirementFlag
            if (not context.complete or context.mech != gssapi.MechType.kerberos
                    or str(context.target_name) != self.service
                    or flags.mutual_authentication not in context.actual_flags
                    or flags.delegate_to_peer in context.actual_flags
                    or flags.anonymity in context.actual_flags or not reply):
                return None, None
            return str(context.initiator_name), base64.b64encode(reply).decode('ascii')
        except (ValueError, gssapi.exceptions.GSSError):
            return None, None
