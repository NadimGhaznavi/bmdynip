# Architectural decisions

[Application model](README.md) · [Implementation evaluation](evaluation-03.md) · [Service requirements review](implementation.md#service-requirements-review)

D-01 through D-06 describe the existing application. The service decision
below extends the actor model for [issue #2](https://github.com/NadimGhaznavi/bmdynip/issues/2). The configured
zone policy and the other questions at the end remain open.

## Service boundary

**D-08 · One dynamic DNS service, two primary actors.** The architect
approved BMDynIP as a general-purpose service. The human operator and
BMOps invoke the same [membership](UC-02.md) and [inspection](UC-03.md)
capabilities. A new caller must have explicit authority for each operation.
A caller's interface cannot confer broader rights than the caller holds.

- The operator selects operator-managed names. BMOps assigns an approved
  name on behalf of an application and environment. BMDynIP checks the
  authenticated caller's authority and protects existing memberships.
- BMDynIP must expose stable, machine-readable outcomes and recovery
  instructions independent of the Web UI and database schema. BMOps
  must be able to recover after a lost response without starting new work.
- The same access rules apply to all paths to protected information and
  changes, including existing browser operations. A machine caller must
  never gain access to another allocation, process logs or credentials.
- BMDynIP alone discovers the address and performs provider operations.
  BMOps cannot choose an IP, force a global run, modify the schedule or
  delete provider records. Enrollment may cause BMDynIP to launch UC-01.

**D-09 · Kerberos over HTTPS.** The architect selected HTTP Negotiate for
both primary actors. Use a dedicated BMOps client keytab. The verified
principal reaches policy before any protected operation. See the
[service contract](service.md) and [operator interface](design.md#http-contract).

## One name through four interactions

An operator adds `home` in [UC-02](UC-02.md). The name is saved, but the
immediate runner fails to start. Seeing it in the list answers “Was it
saved?” A later [scheduled run](UC-04.md) can submit the address through
[UC-01](UC-01.md). The operator returns to [UC-03](UC-03.md) and sees the
submission alongside a different resolver answer. All three observations
can be true at once.

| Decision and source | Consequence for design and verification |
|---|---|
| D-01 · [The operator selects managed names](../../pages/web-interface.md#manage-hostnames) | UC-02 owns membership changes. [D-08](#service-boundary) extends selection to authorized allocations. UC-01 reads the current set on retry. Stopping management preserves the provider record and UC-03 history. |
| D-02 · [Discovery must agree](../../pages/running.md#run-immediately) | UC-01 requires two agreeing public addresses. Counterexample to test — one valid response and one timeout must cause no DNS writes. |
| D-03 · [Submission and resolution are separate facts](../../pages/running.md#dns-updates-and-retries) | Only a complete provider batch advances the submission snapshot. UC-03 can show a mismatch after success. A lookup alone cannot authorize a rewrite. |
| D-04 · [Only one writer may operate](../container.md) | UC-01 and UC-02 serialize changes locally. UC-04 can claim a scheduled minute in shared storage. Neither mechanism fences a second host. [Deployment](deployment.md) owns that guarantee. |
| D-05 · [Schedule changes affect future launches](../../pages/web-interface.md#runner-schedule) | UC-04 can disable recurring work without interrupting a run or disabling manual updates. A saved expression provides no evidence of a completed run. |
| D-06 · [Readiness requires a readable snapshot](../../pages/web-interface.md#service-status-and-troubleshooting) | [UC-07](UC-07.md) can succeed after a provider error. The [probe](design.md#http-contract) reports whether the service can read its data. |

## Decisions still open

| Question for the architect | What depends on it |
|---|---|
| When the configured zone changes, what should happen to existing names? | [Stored rows](../../bmdynip/interface/DnsRecordDb.py) retain their domains. UC-02 and UC-01 need a transition rule before any automatic migration. |
| What should a later address mean for an earlier submitted request? | [PublicIpDb.begin](../../bmdynip/interface/PublicIpDb.py) can record a rejection. UC-03 must preserve historical meaning. Decide the status semantics before retiring older reads or fixtures. |
| Should a missed scheduled launch be caught up? | UC-04 records a claim before launch. UC-01 cannot demonstrate a submission from that claim alone. |
| Which native and pilot paths remain supported, and when may credentials be removed? | [Lifecycle](lifecycle.md) and [deployment](deployment.md) retain the current obligations until the architect changes them. |
