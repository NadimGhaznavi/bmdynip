"""Bound machine operations to the authenticated caller's exact site policy."""

import re

from bmdynip.activity.Allocations import Refused
from bmdynip.interface.ServiceAccess import matches


def authorize(access, caller, operation, data, domain):
    required = {'application', 'environment', 'hostname', 'allocation'}
    if operation == 'retire':
        required.add('membership')
    if (not isinstance(data, dict) or data.keys() != required
            or not matches('[a-z][a-z0-9-]{0,39}', data['application'])
            or data['environment'] not in ('dev', 'qa', 'prod')
            or not matches(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.' + re.escape(domain),
                           data['hostname'])
            or not matches('[0-9a-f]{32}', data['allocation'])
            or ('membership' in data and not matches('[0-9a-f]{32}', data['membership']))):
        raise Refused(400, 'invalid')
    key = caller, data['application'], data['environment'], data['hostname']
    if operation not in access.grants.get(key, ()):
        raise Refused(403, 'denied')
