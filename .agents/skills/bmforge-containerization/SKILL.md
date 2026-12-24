---
name: bmforge-containerization
description: Prepare a release image for BMConHub using Podman, standard scripts, dedicated MariaDB and filesystem provisioning, and explicit resource removal that retains credentials.
---

# Containerization

Apply [our Unified Process](references/usdp.md).
Use the [deployment view](references/usdp/deployment.md) to distinguish a published image from a running workload.

Read `references/specification.md` (bmforge.containerization 0.7.0),
`references/engineering-contract.md` and the project's own instructions.
Treat the bundled assets as the pinned implementation. Skill installation
never authorizes publication, provisioning, removal or application edits.

## Adopting the skill

1. Inspect the project, existing release tags, test command, runtime inputs,
   data and credential ownership. Confirm the project, repository, platform
   and any dedicated database. Resolve conflicting paths before writing.
2. For an existing project, when authorized copy all five files from `assets/scripts/` to `scripts/`
   verbatim. Set the four shell entry points executable (0755). Keep the
   Python helper beside them. Copy `assets/container.json` to the project
   root and `assets/docs/container.md` to `docs/container.md`. Customize only
   the recipe, runbook and application build inputs. Set the GitHub
   owner, repository and image inputs in `container.json`. For a stateless
   container, set both `config` and `database` to `null` in `container.json`.
   A config object, even `{}`, selects a private resource tree.

   For a dedicated database, declare the same `name`, `host` and nonempty
   `account_hosts` set in `credentials.json`.
   Use `db.lab.osoyalce.com:3306` in the lab. Verify TLS 1.3, CA and hostname
   for DBA and application connections. Mount the CA read-only. Test all
   grants and revocations against one owned schema. Keep credentials out of the
   recipe, tests, source control and build context.

   All resource commands use the project's `bmforge-credentials` helper.
   Adopt it explicitly in existing projects. Publication can run alone.
3. Write the application's root `Containerfile` and `.containerignore`.
   Pin the base image by digest and dependencies by version and hash.
   Copy only required runtime files. Run as a non-root user. Match the
   recipe's offline smoke arguments to the image entry point. Ensure the
   project test command can run in an isolated copy of a clean checkout.
4. Inspect the project diff and compare script bytes to the bundle. Run the
   specification's acceptance checks in temporary fixtures. Document
   prerequisites and failure diagnosis for this application. Report what
   still requires a lab test. Never run live operations simply to test the skill.

## Keeping the standard

On an approved skill upgrade, compare installed scripts against the previous
pin first. Report drift and resolve it deliberately. Replace the five scripts
together from the new pin. Keep project settings and rerun the same checks.
If a requirement exceeds this contract, bring it back to BMForge rather than
adding per-project switches or a second publishing path.

Use the existing BMConHub recorder CLI only. Do not edit BMConHub or copy
its database client. Use `scripts/publish-container.sh` to publish an image. Prepare credentials
and declared resources with `scripts/provision-container.sh`. Check existing
paths, ownership and credential delivery with `scripts/verify-container.sh`.
This needs no DBA file and leaves live schema and grants unchecked.
Remove owned resources with `scripts/deprovision-container.sh`. Provision and deprovision
support read-only `--check`. Keep credentials unless the operator confirms
`--decommission` on removal. The orchestrator owns workload rollout,
upgrade and removal.
