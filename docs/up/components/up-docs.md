# UC-UP-DOCS · Review a change against its purpose

[Project scenarios](../README.md) · [bmforge-up-docs](../../../.agents/skills/bmforge-up-docs/references/specification.md) `0.11.0` · [Pin](../../../.agents/bmforge/lock.json)

**Starter · unverified.** Confirm the project goal and record the decision before treating it as approved.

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

**Evidence** — Not run. Link tests and record the revision and observed results.

## Artifacts

The application uses [BMUml 1.2.0](../../../requirements.txt). To browse
[UC-01](../UC-01.md) locally, run these commands from the repository root
with a separate documentation environment active. Choose a new output directory.

```sh
python -m pip install -r .agents/skills/bmforge-up-docs/assets/requirements-model.txt
python -m bmuml.pages --project BMDynIP --revision "working tree" \
  --output /tmp/bmdynip-model docs/up/UC-01.md
```

Open `/tmp/bmdynip-model/index.html` and follow the diagram's source link
back to the scenario.

Link the affected scenarios from the index. The [local manager](../../../.agents/bmforge/manage.py) creates initial copies.

## Project responsibilities

- [UC-01 · Maintain dynamic DNS records](../UC-01.md)
