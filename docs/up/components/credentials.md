# UC-CREDENTIALS · Provide unattended access

[Project scenarios](../README.md) · [bmforge-credentials](../../../.agents/skills/bmforge-credentials/references/specification.md) `0.3.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

An operator needs unattended access to DNS and the database without putting secret values in project files.

## Analysis

The native runner inherits CLI authentication. Shared operation consumes mounted credentials. Their issuers and retention rules differ.

## Design

Native database settings pass through DatabaseEnvironment. Shared startup checks the mounted token. The connection factory reads the mounted password. Existing container tooling still includes database credential delivery. The [BMOps procedure](../../../.agents/skills/bmops/SKILL.md) describes the target ownership for infrastructure requests.

## Artifacts

[Credential checks](../../../bmdynip/interface/Credentials.py), [database environment](../../../bmdynip/interface/DatabaseEnvironment.py), [declaration](../../../credentials.json), [legacy helper](../../../scripts/credentials.py) and [native CLI guide](../../../pages/root-authentication.md).

## Acceptance

[Updater tests](../../../tests/test_updater.py) exercise file protections. [Container tests](../../../tests/test_container.py) refuse missing mounts before external operations. Native uninstall removes installed credentials. The [retention decision](../architecture.md#decisions-still-open) remains open. No rotation was performed.

## Project responsibilities

- [Installation and retirement](../lifecycle.md)
- [UC-01 · Maintain dynamic DNS records](../UC-01.md)
- [UC-07 · Check service readiness](../UC-07.md)
