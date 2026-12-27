# UC-UP-DOCS · Review a change against its purpose

[Project scenarios](../README.md) · [bmforge-up-docs](../../../.agents/skills/bmforge-up-docs/references/specification.md) `0.11.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

Before assigning an ID, [check participation, outcome and independent value](../../../.agents/skills/bmforge-up-docs/references/usdp/requirements.md#which-interactions-belong). An architect selects a scenario, follows its realization and checks the evidence. An unexplained difference returns to the architect for a decision.

[Analysis](#analysis) · [Design](#design) · [Artifacts](#artifacts) · [Acceptance](#acceptance)

## Analysis

The architect maintains the intent. The test designer derives expected outcomes from it. The tester records observations. A human or an agent can take any of these roles within the project's authority rules.

## Design

Keep a local scenario index and relative links. The project owns the editable copies.
Use [USDP for agents](../../../.agents/skills/bmforge-up-docs/references/usdp.md)
to relate a design choice or an observation to the actor's goal. The pinned templates supply starting material.
Describe the interaction in prose and keep the editable BMUml JSON alongside it.

**Pinned references only** — [`scenario.md`](../../../.agents/skills/bmforge-up-docs/assets/scenario.md) · [`example.md`](../../../.agents/skills/bmforge-up-docs/references/example.md)

## Acceptance

Follow a requirement to a check and a changed file back to the requirement.
Check diagram IDs, endpoints and guard scope against the named path.
If the application displays diagrams, check keyboard order and guards
in its integrated view. Review the effects
on shared rules at release. A missing check remains visible and unverified.
A successful rehearsal leaves live deployment unverified.

See the [model review](../evaluation-03.md#model-review) and [two example traces](../evaluation-03.md#two-traces-to-repeat).

## Artifacts

The application uses [BMUml 1.2.0](../../../requirements.txt).
The [separate documentation build](../README.md#browse-the-diagrams)
uses BMUml 1.6.0 and the explicit list of project diagrams. The
[local manager](../../../.agents/bmforge/manage.py) owns the skill pins.

## Project responsibilities

- [Service actors, goals and supporting interaction](../README.md)
- [Analysis](../analysis.md), [design](../design.md) and [implementation](../implementation.md)
- [Test model](../testing.md)
