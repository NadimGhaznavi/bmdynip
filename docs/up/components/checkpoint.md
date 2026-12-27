# UC-CHECKPOINT · Review completed work before release

[Project scenarios](../README.md) · [bmforge-checkpoint](../../../.agents/skills/bmforge-checkpoint/references/specification.md) `0.2.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

The release manager needs a review tied to the exact candidate before publication.

## Analysis

A verified iteration answers a narrower question. A later change can affect both the application and the evidence for it.

## Design

Trace affected responsibilities through the [design](../design.md), review failure handling and retain active native and pilot paths until the architect decides their future. Use the [checkpoint skill](../../../.agents/skills/bmforge-checkpoint/SKILL.md) for a release candidate.

## Artifacts

[Candidate procedure](../release.md), [release script](../../../scripts/new-release.sh) and [current iteration evidence](../evaluation-03.md).

## Acceptance

Check the exact commit, incomplete observations and release owner's decision. The script does not enforce the full checkpoint. No release pass is recorded for this iteration.

## Project responsibilities

- [Release verification](../release.md)
