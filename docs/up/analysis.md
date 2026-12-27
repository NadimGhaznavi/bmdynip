# Analysis · What has actually changed?

[Application model](README.md) · [Design](design.md) · [Decisions](architecture.md)

Suppose the operator adds `home`. The name appears, the launch fails,
and a later scheduled run submits an address. The resolver still returns
the old address. All four observations can be true. If the operator stops
management now, the next run must leave the name alone. The operator can
still read its recent history.

## Vocabulary and identity

| Concept | Meaning and lifetime |
|---|---|
| Zone and label | A zone qualifies a single label. A managed name belongs to one stored zone. The current configuration supplies the zone for new names. |
| Membership | The set of names selected for maintenance, possibly empty. A membership has an identity. Removing and later adding the same spelling creates a new membership. |
| Observation | A public IPv4 address accepted at a particular check after both sources agree. An observation does not imply an attempted change. |
| Request | An intention to replace one name's A records with one address. The history can span memberships. An unfinished request for the same name and address can be reused. |
| Submission | Success reported by the provider commands. A request can be submitted while the rest of its batch is incomplete. |
| Completed batch | The last address and set of names for which every replacement succeeded. A later interrupted attempt can leave the provider inconsistent with this record. |
| Resolution | The set of addresses the server's resolver returns for a name at lookup time. The answer can change independently of a submission. |
| Schedule and claim | The rule for future launches and, in shared operation, the right to attempt one scheduled launch for a particular minute. Neither implies a completed update. |
| Readiness | Evidence that the service can read its operational data at probe time. A stored provider error is readable data. |

## Collaborations

Boundaries exchange information with actors. Controls order work and enforce
rules. Entities retain the facts that another interaction will need. These
are analysis roles. Several can be realized by one implementation.

| Goal | Boundary | Control and handoff | Entities read or changed |
|---|---|---|---|
| [UC-01](UC-01.md#analysis) | Run request, address sources, DNS provider | Obtain agreement, decide if repair is needed, submit sequentially and record progress. | Read membership, write observation and request history, advance completed batch on full success. |
| [UC-02](UC-02.md#analysis) | Membership editor | Validate and serialize edits. Ask for an update only after addition is durable. | Create or remove membership. Retain earlier requests. |
| [UC-03](UC-03.md#analysis) | Status display, resolver | Assemble evidence, then compare each available answer against its target. | Read membership, observation, submitted addresses, history and local messages. |
| [UC-04](UC-04.md#analysis) | Schedule editor, time trigger | Validate the rule. When due, hand off to the updater. | Replace the rule. Shared scheduling records the claimed minute. |
| [UC-07](UC-07.md#analysis) | Deployment probe | Try the operational read, report availability and discard the data. | Read the status and history needed by UC-03. |

<details>
<summary>Analysis · A saved name and a submitted address</summary>

```json bmuml
{
  "type": "analysis-class",
  "title": "Analysis · A saved name and a submitted address",
  "classes": [
    {"id": "form","name": "Membership editor","stereotype": "boundary"},
    {"id": "edit","name": "Change membership","modelId": "UC-02","stereotype": "control"},
    {"id": "set","name": "Managed names","modelId": "membership","stereotype": "entity"},
    {"id": "run","name": "Maintain DNS","modelId": "UC-01","stereotype": "control"},
    {"id": "history","name": "Request history","modelId": "history","stereotype": "entity"},
    {"id": "batch","name": "Completed batch","modelId": "batch","stereotype": "entity"},
    {"id": "provider","name": "Provider interface","modelId": "provider","stereotype": "boundary"}
  ],
  "relationships": [
    {"id": "form-edit","type": "association","source": "form","target": "edit","label": "requests"},
    {"id": "edit-set","type": "association","source": "edit","target": "set","label": "changes"},
    {"id": "edit-run","type": "association","source": "edit","target": "run","label": "requests after add"},
    {"id": "run-set","type": "association","source": "run","target": "set","label": "reads"},
    {"id": "run-history","type": "association","source": "run","target": "history","label": "records attempts"},
    {"id": "run-batch","type": "association","source": "run","target": "batch","label": "advances on success"},
    {"id": "run-provider","type": "association","source": "run","target": "provider","label": "replaces records"}
  ]
}
```

</details>

## Invariants across goals

1. **Membership governs the next attempt.** The writer and editor cannot
   act on different selections concurrently within one installation. A
   queued launch reloads membership, even if the selection has changed
   since the request. See [D-01 and D-04](architecture.md).
2. **Uncertainty survives interruption.** An agreed address can be saved
   without names. A failed replacement cannot erase the need for repair.
   A matching previous batch alone is insufficient. See [D-02 and D-03](architecture.md).
3. **A read must not become a write.** A discrepancy, a failed lookup or
   an unavailable probe cannot authorize an update. A failure to receive
   a save response cannot establish whether the change committed.
4. **Time has distinct meanings.** Disabling a rule affects future launches.
   It cannot retract a launch already underway. See [D-05](architecture.md).

## How the model was reconstructed

The operator guides linked from each scenario define the external promises.
The examples and tests describe the current implementation. A discrepancy
belongs in the [decision record](architecture.md#decisions-still-open).
For example, a later address can change an earlier request's recorded status.
The label alone cannot establish that the provider rejected the earlier request.

The local BMForge study collection under `docs/references/unified-process`
in the BMForge checkout supplied the method. USDP §§7.2–8.4 distinguish
actor goals from analysis collaborations. §§9.3–10.3 trace those collaborations
to interactions, components and deployed artifacts. §11.3 separates expected
results from procedures and observations. The UML Reference Manual, chapter
14, informs use cases, interactions, realizations and components. BMForge's
SK-03 and UP-01 illustrate traceability and missing evidence. The
[offline project guide](../../.agents/skills/bmforge-up-docs/references/usdp.md)
is sufficient to maintain these records without the study collection.
