# BMDynIP service model

BMDynIP is a general-purpose dynamic DNS service. It keeps selected
hostnames pointed at the site's public IPv4 address. A human operator
and an authenticated service can ask BMDynIP to manage a name and
explain what happened to it.

**Implementation status.** The human operator's workflows exist today.
The BMOps flows in [issue #2](https://github.com/NadimGhaznavi/bmdynip/issues/2) describe the agreed service
direction and the requirements for the next implementation. The current
Web UI and API do not provide authenticated access for BMOps.
See the [implementation gaps](implementation.md#service-requirements-review)
and [planned acceptance scenarios](testing.md#bmops-acceptance).

[Analysis](analysis.md) · [Current design](design.md) · [Implementation](implementation.md) · [Deployment](deployment.md) · [Test model](testing.md) · [Latest implementation evaluation](evaluation-03.md)

## Primary actors

| Actor | Goal and authority | Where responsibility ends |
|---|---|---|
| Human operator | Manage operator-selected names, inspect activity, configure the schedule and invoke the updater. | The operator interprets the evidence and decides when to change the selection or schedule. |
| BMOps | Enroll, inspect and retire an approved allocation for one application and environment. | BMOps authorizes the application, assigns the approved name, records the outcome and checks the application's endpoint separately. |

The application owner asks BMOps for a name. BMOps is the direct caller
at the BMDynIP boundary. Both actors use the same membership and evidence
rules, with different authority. BMDynIP validates each caller's authority
for the requested operation and owns discovery, scheduling, provider
credentials, submission and retries. See [the service decision](architecture.md#service-boundary).

## Goals and participation

| Use case | Who initiates it | Result |
|---|---|---|
| [UC-01 · Maintain dynamic DNS records](UC-01.md) | Operator, time trigger or internal handoff after enrollment | Submit the agreed address, skip unnecessary work or report a failure for retry. |
| [UC-02 · Manage hostnames](UC-02.md) | Human operator or BMOps | Start or stop management. A saved membership survives a failed immediate launch. |
| [UC-03 · View DNS status and change history](UC-03.md) | Human operator or BMOps | Inspect observation, submission and resolver evidence. BMOps sees only its authorized allocation. |
| [UC-04 · Configure the update schedule](UC-04.md) | Human operator | Change future automatic runs independently of an active update. |

Read the [architecture decisions](architecture.md) for shared rules and
questions that still need the architect. The [first evaluation](evaluation.md) covers recovery. The
[second evaluation](evaluation-02.md) covers the four application goals. The [component pages](components/README.md)
describe engineering capabilities and link back to the obligations they support.

## Supporting interaction

[UC-07 · Check service readiness](UC-07.md) lets a deployment probe
decide whether the service can read live data. It can succeed while
a provider request fails. An empty managed set is a valid result.

<details>
<summary>BMDynIP · Service actors and goals</summary>

```json bmuml
{
  "type": "use-case",
  "title": "BMDynIP · Service actors and goals",
  "subject": {"id": "system","name": "BMDynIP"},
  "actors": [
    {"id": "owner","name": "Human operator","modelId": "actor-operator"},
    {"id": "bmops","name": "BMOps","modelId": "actor-bmops"},
    {"id": "timer","name": "Native cron"},
    {"id": "sources","name": "IPv4 services"},
    {"id": "provider","name": "DNS provider"},
    {"id": "resolver","name": "Server resolver"},
    {"id": "probe","name": "Deployment probe"}
  ],
  "useCases": [
    {"id": "update","name": "Maintain DNS","modelId": "UC-01"},
    {"id": "edit","name": "Manage hostnames","modelId": "UC-02"},
    {"id": "view","name": "View status and history","modelId": "UC-03"},
    {"id": "time","name": "Configure schedule","modelId": "UC-04"},
    {"id": "ready","name": "Check readiness","modelId": "UC-07"}
  ],
  "relationships": [
    {"id": "owner-update","type": "association","source": "owner","target": "update"},
    {"id": "owner-edit","type": "association","source": "owner","target": "edit"},
    {"id": "owner-view","type": "association","source": "owner","target": "view"},
    {"id": "owner-time","type": "association","source": "owner","target": "time"},
    {"id": "bmops-edit","type": "association","source": "bmops","target": "edit"},
    {"id": "bmops-view","type": "association","source": "bmops","target": "view"},
    {"id": "timer-update","type": "association","source": "timer","target": "update"},
    {"id": "sources-update","type": "association","source": "sources","target": "update"},
    {"id": "provider-update","type": "association","source": "provider","target": "update"},
    {"id": "resolver-view","type": "association","source": "resolver","target": "view"},
    {"id": "probe-ready","type": "association","source": "probe","target": "ready"}
  ]
}
```

</details>

An association means participation. The operator can run the updater
directly. Native cron can invoke it on the operator's behalf. In a shared
pod the clock check belongs inside the application. A successful add
requests a launch, but a failed launch does not undo membership.
BMOps participates directly in UC-02 and UC-03 only. Discovery services,
the DNS provider and the resolver support those workflows through BMDynIP.

## Related work

| Responsibility | Owner and scope |
|---|---|
| [Deployment and handoff](deployment.md) | Operator and orchestration tools. Moving the writer was formerly grouped with UC-04. |
| [Installation and retirement](lifecycle.md) | Installer and resource tools. Former UC-05. |
| [Release verification](release.md) | Release manager and publication tools. Former UC-06. |

Reserve the old IDs for historical references. Keep deployment, lifecycle and
release tests with their owners. A missing application use case alone is
insufficient evidence for removing an artifact.

## Read across the models

Start with the [analysis model](analysis.md) for the vocabulary, shared
rules and collaborations. The [design model](design.md) connects those responsibilities to each
interaction, its interfaces and its failure boundaries.
The [architecture decisions](architecture.md) distinguish current obligations
from unresolved policy. The [implementation map](implementation.md) gives the call paths and data
owners. The [test model](testing.md) identifies the observation that would
disprove each claim. [Engineering procedures](components/README.md) describe
the current project and remaining gaps separately from operator goals.

## Browse the diagrams

Use a separate documentation environment with
[BMUml 1.6.0](../../.agents/skills/bmforge-up-docs/assets/requirements-model.txt).
Run from the project root. Choose an empty output directory. For a draft,
replace the commit ID with a working-tree label.

```sh
python -m pip install -r .agents/skills/bmforge-up-docs/assets/requirements-model.txt
python -m bmuml.pages --project BMDynIP --revision "$(git rev-parse HEAD)" \
  --logo pages/images/bmdynip-logo.png --output build/up-service-model \
  docs/up/README.md docs/up/analysis.md docs/up/design.md \
  docs/up/UC-01.md docs/up/UC-02.md docs/up/UC-03.md docs/up/UC-04.md \
  docs/up/UC-07.md docs/up/implementation.md docs/up/deployment.md
```

Open `build/up-service-model/index.html` locally. Select **Human operator** to
trace a saved name after a launch failure. Select **BMOps** and follow
the linked actor to the UC-02 recovery example. Follow **Allocation** to
UC-03 to see what remains visible after retirement.

For the existing application, select **Configure schedule**
and follow UC-04 to the launch sequence. Select **RunnerProcess** to find
the other launch path after an add. Check each source range against the
editable Markdown. Rebuild into a new directory after editing the source.

## Reviewing a change

Apply the [boundary questions](../../.agents/skills/bmforge-up-docs/references/usdp/requirements.md#which-interactions-belong)
before adding an ID. Identify the actor's input, the result BMDynIP can
deliver and why the actor would seek that result independently. For an
existing file, search these pages for its path or symbol. Check a successful
interaction and an important exception against the same decision.
