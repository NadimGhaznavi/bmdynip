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

## Related work

| Responsibility | Owner and scope |
|---|---|
| [Deployment and handoff](deployment.md) | Operator and orchestration tools. Moving the writer was formerly grouped with UC-04. |
| [Installation and retirement](lifecycle.md) | Installer and resource tools. Former UC-05. |
| [Release verification](release.md) | Release manager and publication tools. Former UC-06. |

Reserve the old IDs for historical references. Keep deployment, lifecycle and
release tests with their owners. A missing application use case alone is
insufficient evidence for removing an artifact.

## Reviewing a change

Apply the [boundary questions](../../.agents/skills/bmforge-up-docs/references/usdp/requirements.md#which-interactions-belong)
before adding an ID. Identify the actor's input, the result BMDynIP can
deliver and why the actor would seek that result independently. For an
existing file, search these pages for its path or symbol. Check a successful
interaction and an important exception against the same decision.
