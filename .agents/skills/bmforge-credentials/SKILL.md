---
name: bmforge-credentials
description: Declare application credentials, provision or reuse them through FreeIPA Vault, verify native or K3s delivery, and separate credential revocation from routine uninstall.
---

# Application credentials

Apply [our Unified Process](references/usdp.md).
Trace a credential through the [design](references/usdp/design.md) to its owner, recipients and retirement decision.

Read `references/specification.md` and `references/engineering-contract.md`.
This skill implements `bmforge.credentials` 0.2.0 and is mandatory for new projects. A project with no secrets keeps
an empty manifest and needs no credential infrastructure.

1. Identify the owner, issuing system, target environment, role, consumer
   and lifetime of every credential. Distinguish dedicated logins and secrets
   from shared infrastructure, operator credentials and externally issued keys.
   Never ask for a value in chat or put one in source, output or test evidence.
2. Use the generated `credentials.json`, `scripts/credentials.py` and executable
   `scripts/credentials.sh`. For explicit adoption, copy the corresponding
   `assets/` files into the project, substitute the canonical lowercase project
   slug, and review conflicts first. Preserve existing pins until approved.
3. Declare only the credentials this role needs. Configure native private
   files or a specific K3s namespace. Verify the selected Kerberos identity,
   realm and Kubernetes context before any live operation. Applications read
   the delivered files. Keep the provisioner's authority out of the workload.
   For MariaDB use `db.lab.osoyalce.com:3306` in the lab and declare one
   `account_hosts` list of exact IPv4 addresses or disjoint dotted-mask
   networks per username. Use one Vault password, `REQUIRE SSL` per source,
   and TLS 1.3 with explicit CA and hostname verification for DBA operations.
   Inspect ownership before changing the source set. Reconcile interrupted
   rotation against every login before delivery.
4. Native `uninstall.sh` and container `deprovision-container.sh` retain
   credentials. Only confirmed `--decommission` retires owned credentials
   after cleanup. Verify delivery with `scripts/credentials.sh verify`.
   Keep deliberate single-key rotation and revocation in `credentials.sh`.
5. Test provisioning twice, redaction, failure, ownership, read-only previews,
   reinstall and decommission after removal. Report simulated and live
   checks separately. Installing this skill grants no operational authority.
