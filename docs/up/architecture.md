# Architectural decisions

[Application model](README.md) · [Evaluation](evaluation.md)

These rules reconstruct the documented product behaviour. They guide
implementation across deployment targets. The architect owns changes to
intent. The questions at the end remain open.

## One name through four interactions

An operator adds `home` in [UC-02](UC-02.md). The name is saved, but the
immediate runner fails to start. Seeing it in the list answers “Was it
saved?” A later [scheduled run](UC-04.md) can submit the address through
[UC-01](UC-01.md). The operator returns to [UC-03](UC-03.md) and sees the
submission alongside a different resolver answer. All three observations
can be true at once.

| Decision and source | Consequence for design and verification |
|---|---|
| D-01 · [Membership belongs to the operator](../../pages/web-interface.md#manage-hostnames) | UC-02 owns the managed set. UC-01 reads the current set on retry. Stopping management preserves the provider record and UC-03 history. |
| D-02 · [Discovery must agree](../../pages/running.md#run-immediately) | UC-01 requires two agreeing public addresses. Counterexample to test — one valid response and one timeout must cause no DNS writes. |
| D-03 · [Submission and resolution are separate facts](../../pages/running.md#dns-updates-and-retries) | Only a complete provider batch advances the submission snapshot. UC-03 can show a mismatch after success. A lookup alone cannot authorize a rewrite. |
| D-04 · [Only one writer may operate](../container.md) | UC-01 and UC-02 serialize changes locally. UC-04 can claim a scheduled minute in shared storage. Neither mechanism fences a second host. [Deployment](deployment.md) owns that guarantee. |
| D-05 · [Schedule changes affect future launches](../../pages/web-interface.md#runner-schedule) | UC-04 can disable recurring work without interrupting a run or disabling manual updates. A saved expression provides no evidence of a completed run. |

D-06 · [Readiness](UC-07.md) requires a readable operational snapshot.
[Startup and probes](../../pages/web-interface.md#service-status-and-troubleshooting)
can succeed after a provider error. See the [design contracts](design.md)
for the difference between an HTTP response and a durable outcome.

## Decisions still open

| Question for the architect | What depends on it |
|---|---|
| When the configured zone changes, what should happen to existing names? | [Stored rows](../../bmdynip/interface/DnsRecordDb.py) retain their domains. UC-02 and UC-01 need a transition rule before any automatic migration. |
| What should a later address mean for an earlier submitted request? | [PublicIpDb.begin](../../bmdynip/interface/PublicIpDb.py) can record a rejection. UC-03 must preserve historical meaning. Decide the status semantics before retiring older reads or fixtures. |
| Should a missed scheduled launch be caught up? | UC-04 records a claim before launch. UC-01 cannot demonstrate a submission from that claim alone. |
| Which native and pilot paths remain supported, and when may credentials be removed? | [Lifecycle](lifecycle.md) and [deployment](deployment.md) retain the current obligations until the architect changes them. |
