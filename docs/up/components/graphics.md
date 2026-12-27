# UC-GRAPHICS · Review the system diagrams

[Project scenarios](../README.md) · [bmforge-graphics](../../../.agents/skills/bmforge-graphics/references/specification.md) `0.1.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

A reviewer needs to distinguish the network topology shown in a guide from a sequence of application operations.

## Analysis

The public illustration explains the operating environment. Editable diagrams explain decisions and message ordering. The background and logo carry no operational meaning.

## Design

Keep the native architecture illustration with the public guide. Read shared placement from the [deployment model](../deployment.md). The application serves the logo and landscape locally.

## Artifacts

[Architecture source](../../../pages/images/bmdynip-architecture.svg), [published illustration](../../../pages/images/bmdynip-architecture.png), [brand](../../../pages/images/bmdynip-logo.png) and [UI background](../../../bmdynip/server/static/ridge.png).

**Pinned references only** — [`compose.py`](../../../.agents/skills/bmforge-graphics/scripts/compose.py) · [`sequence.svg`](../../../.agents/skills/bmforge-graphics/assets/bear-and-moose/templates/sequence.svg)

## Acceptance

Check that each diagram opens and links back to its source. [Model review](../evaluation-03.md#model-review) records browser checks. A new public rendering or accessibility review was outside this iteration.

## Project responsibilities

- [Release verification](../release.md)
- [UC-03 · View DNS status and change history](../UC-03.md)
