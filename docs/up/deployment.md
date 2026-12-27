# Deployment and handoff

[Application model](README.md) · [Architecture](architecture.md) · [Evidence](evaluation.md)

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
