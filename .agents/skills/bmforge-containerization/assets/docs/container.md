# Container troubleshooting

Publish a release on Sally with `scripts/publish-container.sh TAG`. Use
the exact GitHub tag. Set `BMCONHUB_RECORDER` to the absolute executable
path of BMConHub's `scripts/record-publication` with its Python environment
active. Keep the existing publisher certificate, key, CA and writer
credential in their private stores. Use the default recorder credential
file unless the site provides a configured recorder command.

## Diagnose a failed release

| Last completed stage | Evidence and recovery |
| --- | --- |
| Checkout | Compare the remote tag's commit with the expected release. Inspect that commit's container.json, Containerfile and this document. |
| Tests or build | Check the released test command, pinned inputs and target platform. The test copy is separate from the image context. |
| Smoke test | Check the image entry point with the configured arguments, no network and a read-only root. |
| Push | Inspect the release receipt and the registry manifest. Never overwrite an existing tag or invent a lost digest. |
| Pull or record | Restore access to the registry or catalog and repeat the publication command. A matching receipt skips the build and push. |

For a permission error, inspect file owners and modes in the image as
well as the runtime UID. A normal checkout inside the private workspace
uses 0755 for directories and tracked executables and 0644 for other
regular files. Check the executable bit in the tag and the Containerfile
copy destinations. Keep credentials, locks and receipts private.

Receipts live on Sally in
`~/.local/state/bmconhub/publications/REPOSITORY/TAG/`. Match the commit,
platform and timestamp in `build-inputs`, the Podman version and the digest
against the catalog. A missing or conflicting receipt requires reconciliation
with the original publication evidence. Report failures without secrets.

## Resource troubleshooting

Run `scripts/verify-container.sh` as the resource owner without a DBA file.
Check the ownership marker, configuration and data paths and credential
delivery. Investigate failures before provisioning. This check preserves
local settings and does not inspect live schemas, logins or grants.
If `config` and `database` are both `null` in `container.json`, expect
only credential delivery. An empty config object selects storage.
Use `scripts/credentials.sh verify` to check delivery. The orchestrator
rolls out the image independently.

For a database, supply `--dba-file` with the private MariaDB client
options file for provisioning and removal, including `--check`. Verify the CA, TLS 1.3, host
identity, matching account sources and ownership markers.

Stop writers and unmount separately. Review the removal plan with
`scripts/deprovision-container.sh --check`. Ordinary deprovision
preserves credentials. Preview permanent retirement with
`scripts/deprovision-container.sh --decommission --check`. Without
`--check` this requires project-name confirmation and revokes owned
credentials last. Keep external issuers and shared infrastructure intact.
