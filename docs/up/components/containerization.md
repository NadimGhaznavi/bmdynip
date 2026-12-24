# UC-CONTAINERIZATION · Publish a tested release image

[Project scenarios](../README.md) · [bmforge-containerization](../../../.agents/skills/bmforge-containerization/references/specification.md) `0.7.0` · [Pin](../../../.agents/bmforge/lock.json)

**Starter · unverified.** Confirm the project goal and record the decision before treating it as approved.

## Use case

An operator selects a released tag and obtains a verified image digest. A publication that lacks a catalog record remains incomplete.

[Analysis](#analysis) · [Design](#design) · [Artifacts](#artifacts) · [Acceptance](#acceptance)

## Analysis

The builder identifies the release and tests it. The registry stores the image. The recorder associates its digest with the source.

## Design

Use `scripts/publish-container.sh` to publish the image. Verify the digest and receipt. The operator uses `scripts/provision-container.sh` and `scripts/deprovision-container.sh` for resources. The resource owner runs `scripts/verify-container.sh` to check the existing tree and credential delivery without DBA access. The orchestrator upgrades the workload.

**Pinned references only** — [`container_tool.py`](../../../.agents/skills/bmforge-containerization/assets/scripts/container_tool.py) · [`container.md`](../../../.agents/skills/bmforge-containerization/assets/docs/container.md)

For a stateless container, set both `config` and `database` to `null` in `container.json`. For MariaDB, match both manifests and grant access to one schema from each approved source.

## Acceptance

Check a plain copy of a tagged package, asset and executable without a default ACL. The non-root user must import, read and execute them offline on a read-only root. Verify the workspace, locks and receipts remain private.

Exercise publication with fixtures. Simulate recorder failure and confirm a repeat verifies the receipt without rebuilding. For a stateless container, verify credential delivery without a resource tree. Reject missing or redirected paths, foreign markers and delivery drift. Preserve edited settings and check that verification never calls MariaDB or changes resources. Check retention on deprovision and removal only after confirmed decommission. For MariaDB, check TLS, grants and revocation for every declared source before schema removal.

**Evidence** — Not run. Link tests and record the revision and observed results.

## Artifacts

Link the recipe, Containerfile, publisher, diagnostic guide and publication tests.

## Project responsibilities

- [UC-04 · Configure the update schedule](../UC-04.md)
- [Deployment and handoff](../deployment.md)
- [Installation and retirement](../lifecycle.md)
