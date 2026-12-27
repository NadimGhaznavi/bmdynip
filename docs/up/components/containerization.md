# UC-CONTAINERIZATION · Publish a tested release image

[Project scenarios](../README.md) · [bmforge-containerization](../../../.agents/skills/bmforge-containerization/references/specification.md) `0.7.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

The operator needs to distinguish the tested image from the writer actually serving requests.

## Analysis

Image production, resource ownership and writer activation have different evidence. A successful build cannot establish exclusive access to DNS.

## Design

The shared image uses the Containerfile and a remote database. The Dockerfile builds the node-local pilot. The retained 0.7.0 template still supplies the three resource commands. Moving publication and provisioning to BMOps requires a separate operational handoff.

## Artifacts

[Recipe](../../../container.json), [Containerfile](../../../Containerfile), [publisher](../../../scripts/publish-container.sh), [runbook](../../container.md), [resource lifecycle](../lifecycle.md) and [placement](../deployment.md#builds-and-placement).

**Pinned references only** — [`container_tool.py`](../../../.agents/skills/bmforge-containerization/assets/scripts/container_tool.py) · [`container.md`](../../../.agents/skills/bmforge-containerization/assets/docs/container.md)

## Acceptance

[Container tests](../../../tests/test_container.py) check script equality, legacy help delegation, missing mounts and shared state. Image provenance, UID 65532 access, read-only operation, registry receipt and live replacement still need target evidence.

## Project responsibilities

- [UC-04 · Configure the update schedule](../UC-04.md)
- [Deployment and handoff](../deployment.md)
- [Installation and retirement](../lifecycle.md)
- [UC-07 · Check service readiness](../UC-07.md)
