"""Serialized, resumable planned handoffs. The operator console owns no data."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import ProxyHandler, build_opener
from uuid import uuid4

OPS = Path('/operations')
LABEL = 'kubernetes.io/hostname'
PREFIX = '/var/lib/bmdynip-k3s/'
WORKLOAD = 'statefulset/bmdynip'
FINAL = ('complete', 'rolled-back')


def kubectl(*args, timeout=30, **kwargs):
    return subprocess.run(['kubectl', '-n', 'bmdynip', *args], timeout=timeout,
                          check=True, **kwargs)


def get(resource, *args):
    return json.loads(kubectl('get', resource, *args, '-o', 'json', stdout=subprocess.PIPE).stdout)


def journal():
    path = OPS / 'operation.json'
    return json.loads(path.read_text()) if path.exists() else {}


def save(state):
    with tempfile.NamedTemporaryFile(mode='w', dir=OPS, delete=False) as stream:
        json.dump(state, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(stream.name, OPS / 'operation.json')
    fd = os.open(OPS, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def placement(workload):
    spec = workload['spec']['template']['spec']
    volume = next(v for v in spec['volumes'] if v['name'] == 'volume')
    path = volume['hostPath']['path']
    if not path.startswith(PREFIX) or not re.fullmatch('initial|[0-9a-f]{32}', path[len(PREFIX):]):
        raise ValueError('Unrecognized application volume.')
    return spec['nodeSelector'][LABEL], path[len(PREFIX):]


def request(action, nodes):
    with (OPS / 'request.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = journal()
        if action == 'migrate':
            source, target = nodes
            if source == target:
                raise ValueError('Source and destination must differ.')
            if state and state['phase'] not in FINAL:
                raise ValueError('An unfinished handoff exists; use status, resume, or rollback.')
            workload = get(WORKLOAD)
            node, generation = placement(workload)
            if node != source or workload['spec']['replicas'] != 1:
                raise ValueError('Source is not the current placement.')
            state = dict(id=uuid4().hex, source=source, target=target, original=generation,
                         workload=workload['metadata']['uid'], phase='preflight', error=None)
        elif not state.get('error'):
            raise ValueError('No failed operation is awaiting recovery.')
        elif action == 'rollback':
            if state['phase'] not in ('preflight', 'stop', 'copy', 'rollback'):
                raise ValueError('Destination may have accepted writes; resume verification, do not roll back.')
            state['phase'] = 'rollback'
        state['error'] = None
        save(state)
        return state


def ready(pod):
    return (not pod['metadata'].get('deletionTimestamp') and
            any(c['type'] == 'Ready' and c['status'] == 'True'
                for c in pod.get('status', {}).get('conditions', [])))


def helper(node):
    pods = get('pods', '-l', 'app=bmdynip-slot', '--field-selector', 'spec.nodeName=' + node)['items']
    matches = [p for p in pods if ready(p)]
    if len(matches) != 1:
        raise ValueError(f'No single ready storage helper on {node}.')
    return matches[0]


def slot(pod, *args, input_stream=None, output=subprocess.PIPE):
    command = ['exec']
    if input_stream is not None:
        command.append('-i')
    command.extend([pod['metadata']['name'], '--', 'python', '/app/slot.py', *args])
    return kubectl(*command, stdin=input_stream, stdout=output, timeout=3600).stdout


def wait_for(check, description, timeout=1200):
    deadline = time.monotonic() + timeout
    while not check():
        if time.monotonic() >= deadline:
            raise ValueError('Timed out waiting for ' + description)
        time.sleep(2)


def app_pods():
    return get('pods', '-l', 'app=bmdynip')['items']


def active_on(node):
    pods = app_pods()
    return len(pods) == 1 and pods[0]['spec'].get('nodeName') == node and ready(pods[0])


def service_ready():
    opener = build_opener(ProxyHandler({}))
    try:
        # Exercise the same stable NodePort used by the workstation, not a pod IP.
        address = os.environ['BMDYNIP_CONTROL_IP']
        host = f'[{address}]' if ':' in address else address
        url = f'http://{host}:30700/ready'
        with opener.open(url, timeout=10) as response:
            return json.load(response) == {'ready': True}
    except (OSError, ValueError):
        return False


def patch_workload(workload, spec):
    patch = {'metadata': {'resourceVersion': workload['metadata']['resourceVersion']}, 'spec': spec}
    kubectl('patch', WORKLOAD, '--type=strategic', '-p', json.dumps(patch), stdout=subprocess.DEVNULL)


def advance(state):
    phase = state['phase']
    source, target = state['source'], state['target']
    workload = get(WORKLOAD)
    if workload['metadata']['uid'] != state['workload']:
        raise ValueError('Application was replaced during the handoff.')
    current = placement(workload)
    original = (source, state['original'])
    destination = (target, state['id'])
    if current != original and not (phase in ('activate', 'verify') and current == destination):
        raise ValueError('Placement changed outside this handoff.')
    if phase == 'preflight':
        if not active_on(source):
            raise ValueError('Source application is not ready.')
        if not service_ready():
            raise ValueError('The stable Web UI address is not ready before the handoff.')
        candidate = get('node/' + target)
        labels = candidate['metadata']['labels']
        if (labels.get(LABEL) != target or labels.get('bmdynip-peer') != 'true'
                or candidate['spec'].get('unschedulable')
                or any(t['effect'] in ('NoSchedule', 'NoExecute') for t in candidate['spec'].get('taints', []))
                or not any(c['type'] == 'Ready' and c['status'] == 'True'
                           for c in candidate['status']['conditions'])):
            raise ValueError('Destination is not a ready, schedulable BMDynIP peer.')
        peers = [helper(node) for node in (source, target)]
        image = app_pods()[0]['status']['containerStatuses'][0]['imageID']
        if any(p['status']['containerStatuses'][0]['imageID'] != image for p in peers):
            raise ValueError('The application and peer images differ.')
        info = json.loads(slot(peers[0], 'describe', original[1]))
        a = json.loads(slot(peers[0], 'preflight', info['domain']))
        b = json.loads(slot(peers[1], 'destination', info['domain']))
        if a['ip'] != b['ip']:
            raise ValueError('Source and destination public IPv4 addresses differ.')
        # tar includes per-file headers even for a tiny database.
        estimate = info['size'] + max(info['size'] // 5, 16 * 1024**2)
        if b['free'] < 2 * estimate or shutil.disk_usage(OPS).free < estimate:
            raise ValueError('Insufficient staging space for the handoff.')
        return 'stop'
    if phase == 'stop':
        helper(source)  # No forced takeover of a missing node.
        patch_workload(workload, {'replicas': 0})
        wait_for(lambda: not app_pods(), 'orderly source shutdown')
        return 'copy'
    if phase == 'copy':
        if workload['spec']['replicas'] != 0 or app_pods():
            raise ValueError('Source is not stopped.')
        with tempfile.TemporaryFile(dir=OPS) as archive:
            slot(helper(source), 'export', original[1], output=archive)
            archive.seek(0)
            digest = hashlib.file_digest(archive, 'sha256').hexdigest()
            archive.seek(0)
            slot(helper(target), 'receive', state['id'], digest, input_stream=archive)
        return 'activate'
    if phase == 'activate':
        if current == original:
            if workload['spec']['replicas'] != 0 or app_pods():
                raise ValueError('Refusing to activate while the source can run.')
            spec = {'nodeSelector': {LABEL: target},
                    'volumes': [{'name': 'volume', 'hostPath': {'path': PREFIX + state['id']}}]}
            patch_workload(workload, {'replicas': 1, 'template': {'spec': spec}})
        return 'verify'
    if phase == 'rollback':
        patch_workload(workload, {'replicas': 1})
        node = source
    elif phase == 'verify' and current == destination:
        node = target
    else:
        raise ValueError('Unexpected handoff phase or destination.')
    wait_for(lambda: active_on(node), f'ready application on {node}')
    wait_for(service_ready, 'the stable Service to pass database readiness', timeout=60)
    return 'rolled-back' if phase == 'rollback' else 'complete'


def work():
    # A replacement manager must take the same node-local lock before replaying.
    with (OPS / 'worker.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        while True:
            state = journal()
            if not state or state['phase'] in FINAL or state['error']:
                time.sleep(1)
                continue
            try:
                state['phase'] = advance(state)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                state['error'] = str(error)
            save(state)


if __name__ == '__main__':
    os.umask(0o077)
    try:
        action, *args = sys.argv[1:]
        if action == 'work':
            work()
        elif action == 'status':
            print(json.dumps({'placement': placement(get(WORKLOAD))[0],
                              'readyNodes': [p['spec']['nodeName'] for p in app_pods() if ready(p)],
                              'operation': journal()}))
        elif action in ('migrate', 'resume', 'rollback'):
            print(json.dumps(request(action, args)))
        else:
            sys.exit('Unknown operation.')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
