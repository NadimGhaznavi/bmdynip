# UC-RCA · Explain an observed failure

[Project scenarios](../README.md) · [bmforge-rca](../../../.agents/skills/bmforge-rca/SKILL.md) `0.1.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

An operator sees a mismatch after a successful submission and needs evidence before acting.

## Analysis

A different resolver answer may reflect cache delay, an external change or a partial replacement. The badge alone cannot distinguish those causes.

## Design

Compare the observed address, completed submission, latest request and independent lookup. Identify the active writer and time window. Reproduce with controlled provider responses. Keep private diagnostics outside the repository.

## Artifacts

[Status and history](../UC-03.md), [recovery evaluation](../evaluation.md), [operating guide](../../../pages/running.md) and [provider substitute](../../../tests/test_runner_integration.py).

## Acceptance

[01-B](../testing.md#uc-01) demonstrates one repair path. [03-A](../testing.md#uc-03) verifies lookup labels. Neither establishes the cause of an unexamined live incident. Report unclear upstream ownership before changing a consumer.

## Project responsibilities

- [Deployment and handoff](../deployment.md)
- [UC-03 · View DNS status and change history](../UC-03.md)
