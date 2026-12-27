# UC-PROJECT · Review an application change

[Project scenarios](../README.md) · [bmforge-project](../../../.agents/skills/bmforge-project/SKILL.md) `0.1.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

A maintainer needs to identify which operator promise a proposed change affects.

## Analysis

The operator selects names directly. [BMOps](../architecture.md#service-boundary) acts for approved allocations under the service requirements. The architect owns changes to intent. A maintainer can trace observable behaviour before choosing a design.

## Design

Start with the [decision record](../architecture.md). For example, a change in how a failure is reported must preserve the difference between a failed save and a failed launch.

## Artifacts

[Development guidance](../../../AGENTS.md), [coding guidelines](../../../pages/coding-guidelines.md), [implementation map](../implementation.md) and [changelog](../../../CHANGELOG.md).

## Acceptance

Follow [the saved-name trace](../evaluation-03.md#two-traces-to-repeat) in both directions. Record unresolved changes to intent separately from the code review.

## Project responsibilities

- [UC-01 · Maintain dynamic DNS records](../UC-01.md)
- [UC-02 · Manage hostnames](../UC-02.md)
- [Release verification](../release.md)
- [UC-03 · View DNS status and change history](../UC-03.md)
- [UC-04 · Configure the update schedule](../UC-04.md)
- [UC-07 · Check service readiness](../UC-07.md)
