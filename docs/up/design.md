# Design · Which action commits first?

[Application model](README.md) · [Analysis](analysis.md) · [Decisions](architecture.md) · [Implementation](implementation.md) · [Deployment](deployment.md)

A dashboard edit takes effect before the runner starts. A provider command
can take effect before the request log records success. A minute is consumed
before launch. Each ordering changes what a caller can safely retry.

This design describes the running application. The [service requirements
review](implementation.md#service-requirements-review) identifies the
remaining work for [D-08](architecture.md#service-boundary).

## Collaboration and lifetime

| Analysis role | Design owner and lifetime | Contract |
|---|---|---|
| Selection | [ManageHostnames](UC-02.md#design) per edit, `DnsRecordDb` per connection | Commit a unique identity under the same local lock used for submission. Release resources before launch. |
| Update | [UpdatePublicIp](UC-01.md#design) per run, `PublicIpDb` for its WAN connection | Observe before deciding, record risk before external work, stop on first failure. |
| Completed batch | `IpState` or `SubmissionDb` | Compare the same sorted names and address. Native files and shared rows have distinct failure modes. Only `IpState` owns the local run lock. |
| Evidence | [ViewDnsStatus](UC-03.md#design) per request, `UiDb` per read | Release the database before resolver work. Keep change history separate from the local process buffer. |
| Availability | [ControlHandler](UC-07.md#design) per probe | Reuse the operational read without consulting the process buffer or DNS. |
| Schedule | [RunnerSchedule or ScheduleDb](UC-04.md#design) per server | Both expose read and update. Only the shared backend supplies a conditional claim. |
| Launch | `RunnerProcess` per server | Spawn a separate process and queue a waiter. A successful start cannot guarantee a successful exit. |

<details>
<summary>Design · Two paths to one runner</summary>

```json bmuml
{
  "type": "design-class",
  "title": "Design · Two paths to one runner",
  "classes": [
    {"id": "edit","name": "ManageHostnames","modelId": "UC-02","operations": [{"id": "edit-op","label": "add(domain, name)"}]},
    {"id": "schedule","name": "ScheduledRunner","modelId": "UC-04","operations": [{"id": "schedule-op","label": "tick(now, stopping)"}]},
    {"id": "records","name": "DnsRecordDb","modelId": "membership","operations": [{"id": "records-op","label": "add(domain, name)"}]},
    {"id": "process","name": "RunnerProcess","modelId": "launcher","operations": [{"id": "process-op","label": "start()"}]},
    {"id": "claim","name": "ScheduleDb","modelId": "rule-store","operations": [{"id": "claim-op","label": "claim(now)"}]}
  ],
  "relationships": [
    {"id": "edit-records","type": "dependency","source": "edit","target": "records","label": "commit"},
    {"id": "edit-process","type": "dependency","source": "edit","target": "process","label": "after save"},
    {"id": "schedule-claim","type": "dependency","source": "schedule","target": "claim","label": "check minute"},
    {"id": "schedule-process","type": "dependency","source": "schedule","target": "process","label": "after claim"}
  ]
}
```

</details>

## Schedule ownership

In the original design the draining HTTP loop recognized a concrete
database class and implemented the minute and launch policy inline.
Testing a missed launch therefore required a running loop or a substitute
for signal handling. The [activity](../../bmdynip/activity/ScheduledRunner.py)
now receives the claim and launch operations at startup. The server owns
polling and shutdown. A callback checks for shutdown **after** the database
call because termination can arrive during it. It cannot fence a second writer. No worker thread or second timer was introduced.

The local minute suppresses repeated database work, including after an
error. Only the conditional database write arbitrates across replacements.
A slow claim can still delay request acceptance. Native cron keeps its own
trigger even when the server is configured to drain.

## HTTP contract

The [handler](../../bmdynip/server/__main__.py) checks writes for a conflicting
origin or cross-site fetch (403) and requires JSON (415). POST bodies are
limited to 1,024 bytes with exactly the named fields. [ServiceAccess](../../bmdynip/interface/ServiceAccess.py) authenticates both actors before dispatch.
[Machine requests](service.md) use a separate grant for each approved operation.
The following paths belong to the operator except for the readiness probe.

| Request | Result | Failure visible to the caller |
|---|---|---|
| POST `/api/records` with `name` | 201 with `id` and `runnerStarted` | 400 invalid, 409 duplicate or busy, 503 unavailable |
| DELETE `/api/records/{id}` | 200 with `removed` | 404 absent, 409 busy, 503 unavailable |
| GET `/api/snapshot` | 200 with domain, observation, records, timestamps and messages | 503 unavailable. Browser marks data stale and blocks edits. |
| GET `/api/records/{id}/dns` | 200 with `expectedAddress`, `dnsAddresses` and `status` | 404 absent, 503 unavailable. Resolver failures have their own status. |
| GET or POST `/api/runner-schedule` | 200 with `schedule` containing `enabled` and `expression` | 400 invalid update, 503 unreadable or unavailable store |
| GET or HEAD `/ready` | 200 on a successful operational read | 503 on failed read. HEAD omits the body. |

A lost reply after a mutation leaves the client uncertain. The browser
limits requests to 15 seconds. Refresh membership or reload the schedule
before repeating an edit. A runner skip exits 0 just like successful work.
Use history and the saved state to distinguish the two.

## Failure boundaries

| Last durable event | What can be trusted | Next observation |
|---|---|---|
| Membership committed, launch failed | Name survives. DNS may still be unchanged. | Refresh the list and check the next manual or scheduled run. |
| Public address observed | Last check can advance without a submission. | Compare recorded addresses and pending work. |
| Pending request committed | Even a timeout after deletion can leave DNS changed. | Retry the current set under the writer lock. |
| One request submitted | Other names may still fail. | Keep the prior batch until all succeed. |
| Batch applied, snapshot write failed | Address rows can be ahead of the snapshot. | Compare again on the next run. Repetition is possible. |
| Minute claimed, process failed to start | A replacement cannot reclaim that minute. | Check the next due minute or invoke manually. |

Provider commands never participate in the local database transaction.
[Deployment](deployment.md) owns exclusive writer handoff. The
[architecture questions](architecture.md#decisions-still-open) remain open.
