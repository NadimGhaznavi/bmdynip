# BMDynIP application model

An operator needs managed DNS names to follow a changing public IPv4 address.
The application includes the updater, its Web UI and API, its scheduling
logic and its persistent state. Public IP services, GoDaddy and the server's
DNS resolver participate through external interfaces.

## Operator goals

| Use case | What the operator can count on | Where the interaction ends |
|---|---|---|
| [UC-01 · Maintain dynamic DNS records](UC-01.md) | Submit the agreed address when an update is due and retry interrupted work. | Submission, a justified skip or a reported failure. DNS visibility is checked separately. |
| [UC-02 · Manage hostnames](UC-02.md) | Start or stop managing a name without losing its history. | The list reflects the saved choice. Adding a name also reports the launch outcome. |
| [UC-03 · View DNS status and change history](UC-03.md) | Inspect current evidence without editing a record. | BMDynIP displays what it could observe and identifies unavailable information. The operator interprets it. |
| [UC-04 · Configure the update schedule](UC-04.md) | Control when future automatic runs are due. | The operator sees the saved schedule or a failure. Running an update belongs to UC-01. |

Read the [architecture decisions](architecture.md) for shared rules and
questions that still need the architect. The [first evaluation](evaluation.md) covers recovery. The
[second evaluation](evaluation-02.md) covers the four application goals. The [component pages](components/)
describe engineering capabilities and link back to the obligations they support.

## Supporting interaction

[UC-07 · Check service readiness](UC-07.md) lets a deployment probe
decide whether the service can read live data. It can succeed while
a provider request fails. An empty managed set is a valid result.

<details>
<summary>BMDynIP · Who interacts with the application?</summary>

```json bmuml
{
  "type": "use-case",
  "title": "BMDynIP · Who interacts with the application?",
  "subject": {"id": "system","name": "BMDynIP"},
  "actors": [
    {"id": "owner","name": "Operator"},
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
from unresolved policy. The component pages are engineering references,
including unverified starters. They do not add operator goals.

## Reviewing a change

Apply the [boundary questions](../../.agents/skills/bmforge-up-docs/references/usdp/requirements.md#which-interactions-belong)
before adding an ID. Identify the actor's input, the result BMDynIP can
deliver and why the actor would seek that result independently. For an
existing file, search these pages for its path or symbol. Check a successful
interaction and an important exception against the same decision.
