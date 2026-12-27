# Deployment and handoff

[Application model](README.md) · [Architecture](architecture.md) · [Current evidence](evaluation-03.md) · [Supporting checks](testing.md#supporting-procedures)

## Keep one writer active

The operator and orchestration tools move workloads. BMDynIP must preserve
the managed names, completed submission and schedule on the supported
target. The writer lock protects one local state directory. It cannot
prevent two separate hosts from submitting DNS changes.

| Arrangement | What survives and who starts updates | Operational evidence |
|---|---|---|
| [Native](../../pages/running.md) | MariaDB holds names and history. The installed host holds the submission snapshot. Cron runs independently of the Web UI. | Check configured schedule, installed version and last completed snapshot before handoff. |
| [Shared pod](../container.md) | MariaDB also holds the snapshot and schedule. Scheduled launches depend on the server loop. Process locks and recent process messages are local. | Check the active digest, readiness, restored settings and the first due run after replacement. |
| [Node-local pilot](../../pages/k3s-maintenance.md) | Separate migration tooling coordinates the local database move. | Retain the pilot procedure while support is undecided. Its tests cannot establish shared-pod failover. |

## Builds and placement

The following is the repository's deployment design. No running host
or cluster revision was inspected.

| Target | Build and launch | Persistent and local inputs |
|---|---|---|
| Native | [Installer](../../scripts/install.py) stages [dependencies](../../requirements.txt), modules and logo into the runner and web archives under `/opt/prod/bmdynip/bin`. The service starts the web archive. Root cron invokes the runner. | Local configuration, CLI authentication, database settings, saved state and cron entry. Check the executable version and [readiness](UC-07.md) separately. |
| Shared | [Containerfile](../../Containerfile) installs [hashed packages](../../deploy/container/requirements.txt), modules, configuration and [runner wrapper](../../deploy/container/runner). The non-root server runs with draining enabled. | [StatefulSet](../../deploy/k3s/shared.yaml) expects an injected image reference, mounted CA and credentials. Database state persists. The runtime volume is ephemeral. Check the running digest and the next claim after replacement. |
| Pilot | [Dockerfile](../../Dockerfile) starts [runtime.py](../../deploy/k3s/runtime.py) with a local database, cron and web process. | [Pilot manifest](../../deploy/k3s/pilot.yaml), [manager](../../deploy/k3s/manager.py), [slot](../../deploy/k3s/slot.py) and [runner](../../deploy/k3s/runner) handle the active volume and draining. Check the transferred state before enabling the destination. |

<details>
<summary>Deployment · Shared writer and durable state</summary>

```json bmuml
{
  "type": "deployment",
  "title": "Deployment · Shared writer and durable state",
  "nodes": [
    {"id": "browser","name": "LAN workstation"},
    {"id": "pod","name": "Single active pod"},
    {"id": "database","name": "MariaDB"}
  ],
  "artifacts": [
    {"id": "image","name": "BMDynIP image","modelId": "http"},
    {"id": "schema","name": "Application schema","modelId": "schema"}
  ],
  "relationships": [
    {"id": "browser-pod","type": "communication","source": "browser","target": "pod","label": "HTTP"},
    {"id": "pod-database","type": "communication","source": "pod","target": "database","label": "TLS"},
    {"id": "pod-image","type": "deploy","source": "pod","target": "image"},
    {"id": "database-schema","type": "deploy","source": "database","target": "schema"}
  ]
}
```

</details>

The [shared schema input](../../deploy/container/schema.sh) combines the
[base schema](../../schema/bmdynip-schema-v1.sql) and [runner row](../../schema/container.sql).
[Implementation ownership](implementation.md#data-and-resource-ownership)
explains what crosses the pod boundary. The single replica is a deployment
setting. A stranded writer on a disconnected worker remains a cutover risk.

## Cutover and recovery

Follow the [shared runbook](../container.md) for cutover. Stop or fence the
previous writer before enabling another. If ownership is uncertain, stop
the move. For rollback, verify the pod writer has stopped and reconcile
state before restoring native scheduling.

After replacement, check [membership](UC-02.md), [history](UC-03.md),
[the saved schedule](UC-04.md) and [the submission decision](UC-01.md).
A successful [readiness probe](UC-07.md) establishes database access through the
application. It cannot establish DNS reachability or exclusive ownership.

## Artifacts and evidence

- [Shared workload](../../deploy/k3s/shared.yaml), [LAN access](../../deploy/k3s/private.yaml) and [shared state](../../schema/container.sql)
- [Pilot control](../../scripts/bmdynipctl) and [handoff tests](../../tests/test_k3s_handoff.py)
- [Replacement tests](../../tests/test_container.py) and [readiness checks](../../tests/test_readiness.py)

Live worker movement, fencing, connectivity from the intended LAN and
rollback remain unverified. Keep the [native support decision](lifecycle.md)
open until the architect confirms the supported targets.

Related components include [installation](components/installation.md), [containerization](components/containerization.md), [testing](components/testing.md), [rca](components/rca.md).
