---
title: Planned maintenance on K3s
author_profile: true
layout: single
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

BMDynIP runs on **one peer at a time**. Either peer can be patched after a
successful handoff. There is a short outage during the copy, no automatic
failover, and no preferred home. An unavailable source cannot be migrated.

## Prepare the pilot once

Use two Linux K3s agents on the same public IPv4 egress, plus an independent
K3s management node. Node names must match their Kubernetes hostname labels.
Use a private, trusted LAN: the Web UI has no authentication. Allow the UI's
port 49700 on either peer and use the fixed NodePort 30700 on an independent
cluster address for the workstation URL. Keep the control node out of the
peer pool. The controller needs temporary space for one full volume; each peer
needs space for its retained copies plus a new volume and its transfer archive.

Build one image for both peers with a verified Linux GoDaddy CLI binary for
their architecture. The named build context should contain **only** the binary
named `gddy`, not credentials. Use a kubectl image compatible with the cluster
(override `KUBECTL_IMAGE` at build time if needed).

```sh
docker buildx build --build-context godaddy=/path/to/cli-only \
  --tag "$PILOT_IMAGE_TAG" --push .
kubectl create namespace bmdynip
kubectl label nodes wintermute neuromancer bmdynip-peer=true
kubectl -n bmdynip create secret generic bmdynip-godaddy \
  --from-file=GDDY_PAT=/path/to/protected-bare-token
```

Use a noninteractive GoDaddy token with DNS read and update access. The same
Secret is available on both peers. Do not put it in an image or command argument.

On **only the initial peer**, prepare the directory below as root. For a fresh
installation, put your [domain configuration]({{ site.baseurl }}{% link pages/configuration.md %})
in `initial/conf/bmdynip.json`; the pilot initializes an empty dedicated MariaDB.
Choose either peer. A native installation must not keep running against the
same domain alongside the pilot.

```sh
slot=/var/lib/bmdynip-k3s/initial
install -d -m 0700 /var/lib/bmdynip-k3s "$slot" "$slot/conf" "$slot/data" "$slot/cron"
cp -L /etc/localtime "$slot/localtime"
```

**To adopt an existing installation instead:** on its host, save the dedicated
BMDynIP cron entry **before** stopping it, including any disabled setting. Use
[uninstall]({{ site.baseurl }}{% link pages/uninstall.md %}) to retire the native
web service and cron runner; this preserves the database, files and credentials.
After all runs have finished, seed the empty slot. Do not copy a shared MariaDB
datadir or any unrelated crontab entries. For the default installation:

```sh
# Before uninstall:
install -m 0644 /etc/cron.d/bmdynip "$slot/cron/bmdynip"
# After uninstall, with no other writers:
install -m 0600 /opt/prod/bmdynip/conf/bmdynip.json "$slot/conf/bmdynip.json"
cp -a /opt/prod/bmdynip/data/. "$slot/data/"
(umask 077; mariadb-dump --single-transaction --hex-blob bmdynip > "$slot/initial.sql.tmp") &&
  mv "$slot/initial.sql.tmp" "$slot/initial.sql"
```

Check the dump succeeded before starting the pilot. Supply a **single-catalog**
dump without `CREATE DATABASE` or `USE` statements; use the actual source catalog
name if customized. The pilot imports it before starting the UI or scheduler.
It creates its own database account; it does not reuse the host's MariaDB or
credentials. If a first import fails, correct the seed before allowing service.

From the checkout on any machine with Python 3 and kubectl, target the intended
cluster context. Use the **pushed digest**, not a tag:

```sh
scripts/bmdynipctl install --node wintermute --control-node "$CONTROL_NODE" \
  --image "$PILOT_IMAGE_AT_DIGEST"
kubectl -n bmdynip rollout status statefulset/bmdynip-control
kubectl -n bmdynip rollout status statefulset/bmdynip
scripts/bmdynipctl status
```

Use `install` only for initial creation. Never reapply the initial placement to
an existing deployment. The UI is at `http://<independent-node-or-private-VIP>:30700/`.
Check the hostnames, history and schedule before retiring the legacy backup.
The HTTP port inside the pilot is fixed; the configuration file itself travels
unchanged. Cron uses the seeded time zone on either peer (UTC if not supplied).

## Patch either peer

For routine operations only the standalone `scripts/bmdynipctl`, Python 3,
kubectl and an authorized kubeconfig are needed on the operator machine.
Copy the script to a directory on its PATH; the checkout is not needed for a move:

```sh
bmdynipctl status
bmdynipctl migrate --from wintermute --to neuromancer
```

The controller checks the current owner, target readiness, runtime image, disk
space, public egress, and read-only GoDaddy access. It stops the source UI and
cron, drains updates, shuts down the dedicated MariaDB, then verifies the
checksum and extracted contents of a **new** node-local volume. It changes
placement only after the copy succeeds. Before accepting writes, the destination
checks the restored UI snapshot, last submission state and schedule against the
source's shutdown digest. Success means the destination is ready and the
control node's stable NodePort answered its database readiness check. You
can now patch the source; rebooting it does not restart BMDynIP there.

To move back **when you choose**, swap the arguments. The new handoff always
uses the current node's data. A useful pilot test is to change the schedule on
the second node, reboot the first, then migrate back and check the change.

## If a move stops

Disconnecting the operator console does not stop the handoff. Run
`bmdynipctl status` from another console to see the operation ID, phase,
placement, ready nodes, and any error. Do not patch until verification completes.
For node or transfer errors, `kubectl -n bmdynip logs bmdynip-control-0` shows
the failing Kubernetes or storage command's diagnostics.

- Fix the reported problem and run `bmdynipctl resume` to retry the current phase.
- Before destination activation, `bmdynipctl rollback` can restart the original
  after a failed handoff. Once activation may have accepted writes, only resume
  forward. After success, a reverse migration is the way back.
- Never force-delete an unreachable source Pod, change the node selector by
  hand, or start either node's stale copy. This is not disaster recovery.
- Old generations are retained under `/var/lib/bmdynip-k3s` on each peer. Keep
  the current volume and any volumes in an unfinished handoff. Retire older
  offline generations according to your backup policy, not as part of cutover.
