---
title: BMDynIP container operations
---

# BMDynIP container operations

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
the contents of the two read-only Secret mounts.

Use a private mode 0600 DBA option file with `ssl-ca=/etc/ipa/ca.crt`
under `[client]`. Supply its absolute path as `dba`.

```sh
scripts/install.sh container-resources --check --dba-file "$dba"
scripts/install.sh container-resources --dba-file "$dba"
scripts/upgrade.sh container-resources --check
scripts/credentials.sh verify
```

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
applying the manifests. The service has no login. Ingress is denied by
default and the UI is available by local port forwarding.

```sh
kubectl --context lab-islands -n bmdynip apply -f deploy/k3s/private.yaml
kubectl set image --local -f deploy/k3s/shared.yaml "bmdynip=${image:?use the published digest}" -o yaml |
  kubectl --context lab-islands -n bmdynip apply -f -
kubectl --context lab-islands -n bmdynip rollout status statefulset/bmdynip --timeout=15m
kubectl --context lab-islands -n bmdynip port-forward service/bmdynip 49700:49700
```

Check `http://127.0.0.1:49700/ready` and the UI. On first cutover, stop
the native web service, disable its boot start and move its cron entry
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

Run `scripts/install.sh container-resources --check` or `scripts/uninstall.sh container-resources --check` as the
resource owner. For a database, supply `--dba-file` with the private MariaDB
client options file. Verify the `ssl-ca` path, TLS 1.3 and certificate
identity for the cluster DNS name. Check that `account_hosts` in both
manifests matches the approved sources visible to MariaDB. Verify each
TLS-required login and its grants. Inspect the ownership markers,
mounts and effective permissions before retrying. Preserve credentials
outside the resource tree. Uninstall permanently destroys the entire owned
database and resource directory. Quiesce the application separately first.

Plain uninstall preserves credentials. Verify the original manifest and
preview `scripts/uninstall.sh container-resources --decommission --check` before permanent
retirement. The same command without `--check` requires project-name
confirmation and revokes owned credentials last. Keep external issuers,
the operator login and shared infrastructure outside this operation.
