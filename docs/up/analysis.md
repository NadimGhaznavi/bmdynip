# Analysis · What has actually changed?

[Application model](README.md) · [Design](design.md) · [Decisions](architecture.md)

Suppose the operator adds `home`. The name appears, the launch fails,
and a later scheduled run submits an address. The resolver still returns
the old address. All four observations can be true. If the operator stops
management now, the next run must leave the name alone. The operator can
still read its recent history.

Now suppose BMOps enrolls `photos.example.test` and loses the reply.
It must recover the saved membership without another launch. A month later
the name is retired and reassigned. The original caller needs its own
history, but must have no authority over the replacement. That is why
[D-08](architecture.md#service-boundary) requires more than a label.

## Vocabulary and identity

| Concept | Meaning and lifetime |
|---|---|
| Zone and label | A zone qualifies a single label. A managed name belongs to one stored zone. The current configuration supplies the zone for new names. |
| Managed set | All active memberships, possibly empty. UC-01 reads the current set under the writer rule. |
| Membership | One lifetime of management for a canonical hostname. At most one membership for that hostname is active at once. A later enrollment gets a new identity. |
| Allocation | BMOps approval of a particular name for one application and environment. The stable allocation reference lets the same authorized caller recover the original membership. |
| Authority | Which actor may perform which action for which allocation. Knowing a reference, identity or hostname does not grant permission. |
| Retirement | End of participation in future updates. Managed status changes, the provider A record survives, and authorized history remains available. |
| Observation | A public IPv4 address accepted at a particular check after both sources agree. An observation does not imply an attempted change. |
| Request | An intention to replace one name's A records with one address. The current operator history can span memberships. BMOps evidence must stay within one membership, including when a retry reuses a request. |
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
| [UC-02](UC-02.md#analysis) | Operator editor or authenticated service request | Check authority and conflicts, serialize changes and distinguish a new enrollment from recovery. | Start or retire a membership. Retain allocation identity and history for reconciliation. |
| [UC-03](UC-03.md#analysis) | Operator display or authorized allocation inquiry, resolver | Select permitted evidence, then compare the answer with its target. | Read observation, membership, submissions and history. Local process messages belong only to the operator view. |
| [UC-04](UC-04.md#analysis) | Schedule editor, time trigger | Validate the rule. When due, hand off to the updater. | Replace the rule. Shared scheduling records the claimed minute. |
| [UC-07](UC-07.md#analysis) | Deployment probe | Try the operational read, report availability and discard the data. | Read the status and history needed by UC-03. |

<details>
<summary>Analysis · A saved name and a submitted address</summary>

```json bmuml
{
  "type": "analysis-class",
  "title": "Analysis · A saved name and a submitted address",
  "classes": [
    {"id": "form","name": "Membership editor","modelId": "operator-editor","stereotype": "boundary"},
    {"id": "edit","name": "Membership control","modelId": "UC-02","stereotype": "control"},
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

### Operator enrollment

The operator can leave the saved name in place for the next enabled run.
Compare the [BMOps recovery path](UC-02.md#recover-an-enrollment). Both
actors need separate save and launch outcomes. BMOps also needs to recover
the right identity after a lost response.

<details>
<summary>Analysis · The operator saves a name but launch fails</summary>

```json bmuml
{
  "type": "collaboration",
  "title": "Analysis · The operator saves a name but launch fails",
  "participants": [
    {"id": "operator","name": "Human operator","modelId": "actor-operator","type": "actor"},
    {"id": "editor","type": "boundary","className": "Membership editor","modelId": "operator-editor"},
    {"id": "manage","type": "control","className": "Membership control","modelId": "UC-02"},
    {"id": "names","type": "entity","className": "Managed names","modelId": "membership"},
    {"id": "run","type": "control","className": "Maintain DNS","modelId": "UC-01"}
  ],
  "links": [
    {"id": "link-1","source": "operator","target": "editor"},
    {"id": "link-2","source": "editor","target": "manage"},
    {"id": "link-3","source": "manage","target": "names"},
    {"id": "link-5","source": "manage","target": "run"}
  ],
  "messages": [
    {"id": "m1","number": "1","link": "link-1","from": "operator","to": "editor","label": "Add home"},
    {"id": "m2","number": "2","link": "link-2","from": "editor","to": "manage","label": "Request management"},
    {"id": "m3","number": "3","link": "link-3","from": "manage","to": "names","label": "Save membership"},
    {"id": "m4","number": "4","link": "link-3","from": "names","to": "manage","label": "Confirm saved identity"},
    {"id": "m5","number": "5","link": "link-5","from": "manage","to": "run","label": "Request launch"},
    {"id": "m6","number": "6","link": "link-5","from": "run","to": "manage","label": "Launch failed"},
    {"id": "m7","number": "7","link": "link-2","from": "manage","to": "editor","label": "Keep saved name"},
    {"id": "m8","number": "8","link": "link-1","from": "editor","to": "operator","label": "Report both outcomes"}
  ]
}
```

</details>

## Allocation ownership

**Required for issue #2.** The actor boundary interprets the request.
Membership control checks the caller's authority, the original allocation
and the current holder of the name. Evidence control uses the same
authority and identity when answering a later inquiry. Neither control
may trust a caller-supplied application name as proof of authority.

| Example at the service boundary | Result for the caller | What survives |
|---|---|---|
| The operator already manages `photos`. BMOps requests it for allocation A. | Conflict, without disclosing the holder. | The operator's membership and history. |
| The name is free. Authorized allocation A enrolls it. | One canonical name and membership M1. Launch outcome is a separate fact. | The association between A and M1 even after a lost response. |
| A repeats the same request. | Recover M1 without another launch. | Exactly one enrollment, even if two requests overlap. |
| A retires M1 and the reply is lost. | A repeat confirms retirement. | The provider record, A's history and the fact that M1 ended. |
| Allocation B subsequently enrolls the same spelling. | B obtains M2. A late retirement of M1 cannot touch M2. | A can read its authorized history for M1. B cannot inherit it. |

See [enrollment recovery](UC-02.md#recover-an-enrollment) and
[historical inspection](UC-03.md#inspect-a-retired-allocation) for the
two analysis collaborations.

The examples use symbolic identities. They specify no wire format or
storage layout. The configured zone must still be checked against the
approved name. A replay under a changed configuration must never silently
target a different name. The [zone transition policy](architecture.md#decisions-still-open)
remains open.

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
5. **One authority check for every path.** A caller cannot obtain a
   protected read or change by switching from the service interface to a
   browser operation. Reject an unauthorized request without revealing
   whether another party holds the name.
6. **History follows the membership.** A successful provider submission
   for M1 remains evidence for M1 if the resolver lags, another name fails
   or M2 later takes its place. A pending batch and a successful individual
   submission can coexist.

## How the model was reconstructed

The operator guides describe existing behaviour. [Issue #2](https://github.com/NadimGhaznavi/bmdynip/issues/2)
provides the BMOps requirements.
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
