---
title: Containerization
lang: en
locale: en-US
language_name: English
component_id: "bmforge.containerization"
spec_version: "0.7.0"
spec_status: "draft"
translation_key: bmforge-component-containerization
---

**Component ID** `{{ page.component_id }}` · **Specification** `{{ page.spec_version }}` ({{ page.spec_status }})

Select `bmforge-containerization` independently. Sally builds an image from
an existing GitHub release tag, publishes it to BMConHub and records its
provenance. The resource owner provisions and deprovisions separately.
The orchestrator deploys, upgrades and removes workloads. An image change
alone needs no resource operation. Container projects need no native installer.

## Project files

The pinned bundle contains the files in `components/templates/containerization/`.
Copy all five scripts unchanged. Make the four shell scripts executable. The
project owns the following inputs and supplies its own Containerfile.

| Project file | Purpose |
| --- | --- |
| `container.json` | One GitHub `owner/project`, lowercase image repository, platform, test command, smoke arguments, initial non-secret configuration and optional database |
| `Containerfile` and `.containerignore` | Digest-pinned base, locked dependencies, explicit runtime payload, unprivileged entry point and no credentials or developer files |
| `docs/container.md` | Diagnostic runbook linked to the exact source commit in the catalog |
| `scripts/container_tool.py` | Standard implementation and literal component marker |
| `scripts/publish-container.sh` | Build and publish an image |
| `scripts/provision-container.sh` | Deliver credentials and prepare declared resources |
| `scripts/verify-container.sh` | Check existing local resources and credential delivery without DBA access |
| `scripts/deprovision-container.sh` | Remove owned resources and optionally retire credentials |
| `credentials.json` and `scripts/credentials.py` | Shared project credential declarations and implementation for resource operations |

The release recipe supplies `test` as a complete argument array and `smoke` as
arguments to the image entry point. Neither undergoes shell expansion. Use
`linux/amd64` or `linux/arm64` for a single target architecture. Provide any
test setup in the project's ordinary test command. Keep the runbook for
diagnosis. An operator should never have to replay its internal steps.

For skill upgrades, compare the project's scripts with the prior pinned files,
resolve any drift, then replace all five from the approved pin and test.
Project-owned inputs stay separate. No dependency on an installed BMForge
package, per-project forks or automatic upgrades.

## Publish on Sally

Use the existing BMConHub publisher identity and protected mTLS files under
`~/.config/containers/certs.d/registry.lab.osoyalce.com/`. Set
`BMCONHUB_RECORDER` once to the absolute executable path of the existing
`scripts/record-publication` CLI with its dependencies on the publisher's
interpreter path. Use its provisioned writer credential. The default file
is `~/.config/bmconhub/publisher.json`. Keep DBA credentials out of builds.
Use trusted releases only. Run from the project with one command.

```sh
scripts/publish-container.sh v1.2.3
```

1. Lock the repository and exact tag in Sally's BMConHub receipt directory.
   Clone the GitHub release tag into temporary build space. Verify the tag's
   commit, clean checkout, project, image repository and required files. The
   release script publishes Git tags. No separate GitHub release object is required.
2. Check the registry over mTLS. Only HTTP 404 permits a new build. Run the
   released tests in a separate copy. Build the clean tree with Podman, OCI
   source, version and revision labels and the commit timestamp. Smoke-test
   the resulting image ID read-only, with networking disabled.
3. Save build inputs and Podman version. Recheck tag absence and push that
   tested ID with a digest receipt. Every publisher on Sally must share the
   same lock. Registry checks cannot exclude an unrelated writer.
4. Pull by digest and call the existing BMConHub recorder with checkout,
   repository, tag, digest, GitHub project and runbook. The recorder verifies
   the live tag digest and provenance before writing. Report the immutable
   reference only after success. Never edit the registry or catalog directly.

Keep the temporary workspace private (0700). Only the Git clone uses
umask 0022 inside it. With ordinary Linux permissions and no default ACL,
the build context has 0755 directories and tracked executables, and 0644
ordinary files. A plain `COPY` lets the non-root image user traverse the
package, import modules, read assets and run tracked commands without
write access to the root-owned payload. No project ACL setup is required.
Keep umask 0077 for the publisher, including lock and receipt creation.
Keep credentials outside the context and preserve their private modes.

A failed command exits nonzero. Repeating the command after a catalog outage
uses the matching receipt in
`~/.local/state/bmconhub/publications/REPOSITORY/TAG/`, skips building and
pushing and repeats verification and recording. Reconcile unknown existing
tags, missing evidence or changed inputs manually. Never overwrite a tag.

## Provision and deprovision

Run independently on the Linux host as the resource owner. Declare the
resources the application owns in `container.json`.

| `config` | `database` | Persistent resources |
| --- | --- | --- |
| `null` | `null` | None. Only credentials are managed. |
| JSON object, including `{}` | `null` | Private filesystem tree |
| JSON object, including `{}` | Database declaration | Private filesystem tree and dedicated schema |

Replace `__OWNER__` in the generated recipe with the GitHub owner and
review the repository, platform, test and smoke commands.
Use the project's [credentials helper]({{ site.baseurl }}{% link pages/component-credentials.md %})
for all resource commands, even with an empty manifest. Match the repository
to the credential project. Preview with `--check` before making changes.
The helper checks ownership before mutation. A provider failure stops the
operation. Report the failed step without revealing secret values.

For a stateless container, provision delivers credentials and leaves any
existing resource tree untouched. Ordinary deprovision retains credentials.
Verify delivery independently with `scripts/credentials.sh verify`.

For a filesystem tree, `~/.local/share/bmcontainers/REPOSITORY/` holds
a private `data/` directory, initial `conf/REPOSITORY.json` and an ownership
marker. Provisioning preserves existing settings and data. Never place
credentials in this tree or the recipe.

```sh
scripts/provision-container.sh --check
scripts/provision-container.sh
scripts/deprovision-container.sh --check
scripts/deprovision-container.sh --decommission --check
```

For a dedicated MariaDB schema, set `database` to an object like this one.

```json
{
  "name": "example",
  "host": "db.lab.osoyalce.com",
  "account_hosts": ["192.0.2.4", "198.51.100.0/255.255.255.0"]
}
```

For a database, declare the same three fields in one `mariadb`
entry in [credentials.json]({{ site.baseurl }}{% link pages/component-credentials.md %}).
Supply `--dba-file /absolute/path/to/private.cnf` on provisioning
and deprovisioning, including previews. Use operator-owned mode 0600 options
with the DBA login and one unquoted `ssl-ca=/absolute/path/to/ca.pem`
line under `[client]`, outside the resource tree. Require schema, grant
and login visibility and only the necessary management privileges.

Use the cluster DNS name `db.lab.osoyalce.com` on port 3306. All DBA
connections explicitly require TCP, TLS 1.3, the configured CA and server
certificate verification. Mount the trusted CA read-only for application
connections under the [DB transport contract]({{ site.baseurl }}{% link pages/component-db-server.md %}).
Keep DBA credentials and CA private keys out of the image and workload.

Replace the illustrative sources with the exact client addresses or networks
seen by MariaDB. Use a nonempty list of distinct, disjoint IPv4 addresses
or networks with dotted netmasks. Reject wildcards and unrestricted networks.
The source set is part of resource ownership. Reordering is harmless.
Review ownership explicitly before changing the set or adopting a new pin.
Never translate legacy manifests or rewrite existing ownership markers.

Provisioning creates or verifies every login first. The resource helper creates
the dedicated schema with `utf8mb4` and `utf8mb4_unicode_ci`, records ownership
and grants SELECT, INSERT, UPDATE and DELETE to every declared source
account. Validate the entire plan before applying any grants. Use a lowercase alphanumeric
schema name beginning with a letter to avoid grant wildcards. Table definitions
and migrations belong to the application.

**Deprovisioning destroys the dedicated database and all owned files.**
Stop writers and unmount separately. Check the inventory, then run
`scripts/deprovision-container.sh`. It validates ownership, revokes all
declared source grants, drops the database and deletes the private tree.
Credentials survive for reuse. For permanent retirement, run
`scripts/deprovision-container.sh --decommission` and enter the project
name before the first change. Revoke owned credentials last, even if
resources were removed earlier. Preserve externally issued originals.
Never remove shared schemas or unowned paths. Investigate mismatched markers
or partial failures before retrying. No publication or workload command
may trigger removal.

## Verify existing resources

Run `scripts/verify-container.sh` as the resource owner. It accepts no
options for DBA access or changes. It requires neither native installation
scripts nor a running workload. Use `provision-container.sh --check` only
to preview provisioning, which can include creating missing resources.

Every recipe must match the credential project. Verify delivery of every
declared credential against its source. A stateless recipe stops there
and ignores any local tree. For filesystem and database recipes, require
the existing tree, its exact ownership marker, real `conf/` and `data/`
directories and a regular `conf/REPOSITORY.json` file. Reject symlink
redirection. Leave operator settings intact regardless of recipe defaults.

For a database, also match the schema name, server and source set against
the credential declaration. Verification never contacts MariaDB. Live
schema, login and grant checks require separate DBA inspection.
Exit nonzero on any failed check. Never repair files, change credentials,
provision resources or operate workloads on either outcome.

## Approved runtime modules

The scripts use Python 3.10+ on Linux with `argparse`, `fcntl`, `ipaddress`, `json`,
`os`, `pathlib`, `re`, `shutil`, `subprocess`, `sys` and `tempfile`.
External commands are POSIX sh and dirname, Git, curl, Podman, the project's
test command, BMConHub's existing recorder CLI, and the MariaDB client only
when a database is selected. No runtime imports from BMForge or BMConHub.
Ask before extending the inventory.

## Acceptance checks

1. Attach the skill alone, verify every pinned file offline and detect
   template drift. Preserve project code and leave release tooling unchanged.
2. Test a tagged checkout, the actual entry points, smoke failure and
   rejection of missing tags, unknown registry state or mismatched receipts.
   Use a tagged package, asset and executable under a temporary parent
   without a default ACL. Check the modes above and private locks and
   receipts (0600). With plain `COPY` and `USER 65532:65532`, verify import,
   asset read and execution offline on a read-only root. Capture modes and
   ownership on failure. Disable registry and catalog writes.
3. Simulate a recorder outage. A repeat must record the original digest
   without a second build or push. Confirm that publication never provisions.
4. Prove both checks are read-only. Provision twice, retain edited settings,
   deprovision twice, verify the entire owned database and tree are gone, then
   reprovision using the retained login. Refuse unowned paths and schemas. Verify delayed decommission and cancellation.
5. In a separately authorized disposable environment, verify the pinned image,
   live registry digest, catalog links, MariaDB grants, deletion and credential
   reuse. Report simulated checks separately from live verification.
6. Verify both helpers reject invalid sources, mismatched declarations and
   insecure connections before mutation. Test two sources, one schema, both
   grants, and revocation of both before the single schema drop. Check
   TLS 1.3 and CA and hostname enforcement with a disposable server.
7. With both fields null, verify the credential lifecycle without creating
   or removing a tree. Reject a database declaration with null `config`
   and refuse `--dba-file` without a database before changing anything.
8. Exercise provisioning and removal without native scripts. Stop on a failed
   credential lookup before creating resources. Failed cleanup must leave
   credentials intact. Keep publication independent of credentials for the workload.
9. Verify all three recipe types without DBA credentials. Exercise missing,
   redirected and unowned paths, inconsistent declarations and failed
   delivery. Compare files and provider calls before and after each run.
   Require unchanged settings and data, only credential reads and no
   database or workload operations.
