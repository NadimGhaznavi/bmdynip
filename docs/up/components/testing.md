# UC-TESTING · Evaluate an iteration

[Project scenarios](../README.md) · [bmforge-testing](../../../.agents/skills/bmforge-testing/references/specification.md) `0.3.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

The maintainer needs to distinguish locally verified outcomes from missing deployment evidence.

## Analysis

An API assertion can show a saved ID. A separate browser observation establishes whether the operator sees the launch failure. A provider substitute can preserve a partial change across runs.

## Design

Select a [case](../testing.md) before choosing its fixture. Check normal completion and refusal or interruption. Preserve the persistent state needed to distinguish retries. Inspect skipped cases before reporting a pass.

## Artifacts

[Integrated procedure](../testing.md#integrated-procedure), [browser actions](../../../tests/browser-control-check.js), [runner fixture](../../../tests/test_runner_integration.py), [current evaluation](../evaluation-03.md).

## Acceptance

Compare [local observations](../evaluation-03.md#observed-results) with the target owner column in [supporting procedures](../testing.md#supporting-procedures). Missing target evidence remains open even after a clean local run.

## Project responsibilities

- [UC-01 · Maintain dynamic DNS records](../UC-01.md)
- [UC-02 · Manage hostnames](../UC-02.md)
- [UC-03 · View DNS status and change history](../UC-03.md)
- [UC-04 · Configure the update schedule](../UC-04.md)
- [Deployment and handoff](../deployment.md)
- [Installation and retirement](../lifecycle.md)
- [Release verification](../release.md)
- [UC-07 · Check service readiness](../UC-07.md)
