---
title: "BMDynIP container operations"
lang: en
locale: en-US
language_name: English
translation_key: bmdynip-container
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

Use one StatefulSet replica on Neuromancer or Wintermute in `lab-islands`.
MariaDB holds the DNS records, change history, schedule and last successful
submission. Process locks and recent diagnostic messages are pod-local.
Keep the native updater and the older K3s pilot stopped during operation.
The pilot's local database, controller and slot migration do not apply.

## Prepare resources

On Sally, verify the administrator's Kerberos ticket, FreeIPA realm, cluster
context and Secret encryption. Create the dedicated `bmdynip` namespace
and stage the existing DNS provider credential in the external vault named
in `credentials.json`. Do not put its value into a shell command. Mount the
public lab CA via `bmdynip-ca` with key `ca.crt`. Only the BMDynIP container needs
the application Secret mounts. Before upgrading, follow the
[service contract]({{ site.baseurl }}{% link pages/service.md %}) for the
schema additions, bmdynip-access Secret and service identity.

Use a private mode 0600 DBA option file with `ssl-ca=/etc/ipa/ca.crt`
under `[client]`. Supply its absolute path as `dba`.

```sh
scripts/provision-container.sh --check --dba-file "$dba"
scripts/provision-container.sh --dba-file "$dba"
scripts/verify-container.sh
```

Verification checks the local resource tree and credential delivery without
DBA access. Check live schema and grants separately. Use the dedicated
container commands above for new automation. The former container-resources
profile delegates to these commands.

Check that only the ownership marker exists before initializing a fresh
cluster schema. Apply the SQL printed by `deploy/container/schema.sh` as
a schema administrator to the owned `bmdynip` database. The script emits
the existing schema with the cluster collation and a disabled schedule.
Never use it to convert an existing database. The runtime has DML grants
only. Require verified TLS 1.3 for TCP access to `db.lab.osoyalce.com`.

## Publish and deploy

Publish a release on Sally with `scripts/publish-container.sh TAG`. Use
the exact GitHub tag. Set `BMCONHUB_RECORDER` to the absolute executable
path of BMConHub's `scripts/record-publication` with its Python environment
active. Keep the existing publisher certificate, key, CA and writer
credential in their private stores. Use the default recorder credential
file unless the site provides a configured recorder command.

Use the published digest as `image` and check the target context before
applying the manifests. FreeIPA must resolve `bmdynip.lab.osoyalce.com`
to Wintermute's LAN address, `192.168.0.239`. The `bmdynip-lab` Service
routes TCP 49700 to the ready pod on either worker. Keep the headless
`bmdynip` Service for the StatefulSet.

**The UI requires Kerberos over HTTPS.** Keep the address and port on the trusted LAN.
The pod policy allows TCP 49700 from `192.168.0.0/24` and Wintermute's
Flannel address, `10.42.4.0/32`. Forwarding can mask the original client
address, so enforce the LAN boundary at the router.

```sh
kubectl --context lab-islands -n bmdynip apply -f deploy/k3s/private.yaml
kubectl set image --local -f deploy/k3s/shared.yaml "bmdynip=${image:?use the published digest}" -o yaml |
  kubectl --context lab-islands -n bmdynip apply -f -
kubectl --context lab-islands -n bmdynip rollout status statefulset/bmdynip --timeout=15m
curl -fsS https://bmdynip.lab.osoyalce.com:49700/ready
```

Open the [Web UI](https://bmdynip.lab.osoyalce.com:49700/). A pod move
needs no DNS change. If Wintermute goes offline, move the Service's
`externalIPs` entry and FreeIPA A record together and update the allowed
Flannel address. K3s flags `externalIPs` as deprecated. Verify the URL after
cluster upgrades. Port 49700 is outside the cluster's NodePort range.

On first cutover, stop the native web service, disable its boot start
and move its cron entry
outside the cron directory. Wait for the runner lock. Copy the application
tables in dependency order, retaining identifiers, timestamps and associations.
Preserve the target ownership marker. Match the saved address and name set
against the database before importing the snapshot into `RunnerState`.
Compare the source and destination rows and verify provider access before
enabling the original schedule in the UI. The pod uses America/Toronto time.

For maintenance, drain the active worker only after arranging the move.
Do not force-delete a pod on an unreachable node. Confirm it has stopped
or fence the node first. A rollback to native requires scaling the StatefulSet
to zero, verifying the writer is gone, reconciling changes since cutover,
and restoring the native schedule and service. Do not run both writers.

## Diagnose a failed release

| Last completed stage | Evidence and recovery |
| --- | --- |
| Checkout | Compare the remote tag's commit with the expected release. Inspect that commit's container.json, Containerfile and this document. |
| Tests or build | Check the released test command, pinned inputs and target platform. The test copy is separate from the image context. |
| Smoke test | Check the image entry point with the configured arguments, no network and a read-only root. |
| Push | Inspect the release receipt and the registry manifest. Never overwrite an existing tag or invent a lost digest. |
| Pull or record | Restore access to the registry or catalog and repeat the publication command. A matching receipt skips the build and push. |

Receipts live on Sally in
`~/.local/state/bmconhub/publications/REPOSITORY/TAG/`. Match the commit,
platform and timestamp in `build-inputs`, the Podman version and the digest
against the catalog. A missing or conflicting receipt requires reconciliation
with the original publication evidence. Report failures without secrets.

## Resource troubleshooting

Run `scripts/provision-container.sh --check` or `scripts/deprovision-container.sh --check` as the
resource owner. For a database, supply `--dba-file` with the private MariaDB
client options file. Verify the `ssl-ca` path, TLS 1.3 and certificate
identity for the cluster DNS name. Check that `account_hosts` in both
manifests matches the approved sources visible to MariaDB. Verify each
TLS-required login and its grants. Inspect the ownership markers,
mounts and effective permissions before retrying. Preserve credentials
outside the resource tree. Deprovisioning permanently destroys the entire owned
database and resource directory. Quiesce the application separately first.

Plain deprovisioning preserves credentials. Verify the original manifest and
preview `scripts/deprovision-container.sh --dba-file "$dba" --decommission --check` before permanent
retirement. The same command without `--check` requires project-name
confirmation and revokes owned credentials last. Keep external issuers,
the operator login and shared infrastructure outside this operation.
