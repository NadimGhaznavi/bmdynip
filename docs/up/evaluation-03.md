# Evaluation · From intent to an executable check

[Application model](README.md) · [Test model](testing.md) · [Open decisions](architecture.md#decisions-still-open)

## Scope and sequence

The starting point was release 3.1.0 at `53a97e3`. The tooling update
`549f8c8` retained the application's resource commands. The prior
[recovery](evaluation.md) and [operator](evaluation-02.md) reports describe
their original builds. This review covers the checked-in application
through `733594b` and the documentation increment built on it.

| Iteration | Question and evidence | Consequence |
|---|---|---|
| Requirements and analysis · `c0eb337` | Can a caller obtain a useful result without editing DNS or opening the dashboard? The installer and orchestrator directly request a live data check. | Keep the four operator goals. Record [UC-07](UC-07.md) separately from deployment and from viewing DNS status. |
| Design and implementation · `733594b` | Can a scheduled launch be rejected after the minute has been claimed? A simulated termination during the claim suppressed launch and further accepts. | Extract [ScheduledRunner](../../bmdynip/activity/ScheduledRunner.py). Keep claim arbitration in storage and graceful termination in the server. No new scheduling policy. |
| Traceability and evaluation · documentation increment | Can a reviewer work back from code, an event or a diagram to the obligation? Follow the two examples below. | Identify shared dependencies and retain separate observations for the service and the deployment. |

## Observed results

The [integrated procedure](testing.md#integrated-procedure) passed **171
tests with zero skips** on Python 3.13.5, a private socket-only MariaDB
instance and headless Chrome. This includes five new schedule tests. The
baseline had 166 passing tests. Network discovery and provider effects
were controlled in the runner fixture. The database and browser exercised
real local operations. No live application service, DNS provider or cluster
was changed.

| Cases | Result and limit |
|---|---|
| [01-A–C](testing.md#uc-01) | Passed. Both snapshot backends retried after reversal. A removed name stayed outside the replacement calls. The shared test used local MariaDB. |
| [02-A–C](testing.md#uc-02) | Passed. Commit failure prevented launch. Launch failure left membership intact. Confirmation and cancellation ran in Chrome. |
| [03-A–C](testing.md#uc-03) | Passed. Lookup and submission remained distinct. Browser recovery and history retention passed. Public DNS propagation was outside the fixture. |
| [04-A–D](testing.md#uc-04) | Passed. Duplicate polls, failed claims, failed starts, shutdown during claim and native versus shared wiring were checked separately. No live worker move was attempted. |
| [07-A–B](testing.md#uc-07) | Passed. An empty list and a failed provider request allowed readiness. Missing history and unsafe credentials prevented it. |
| [Supporting checks](testing.md#supporting-procedures) | Local schema, install, maintenance and release fixtures passed. No production credential rotation, image publication, release checkpoint or rollout was performed. |

## Two traces to repeat

1. **From a report.** A name is visible after a launch failure. Follow
   [UC-02](UC-02.md#analysis) to [D-01](architecture.md), then
   [ManageHostnames.add](../../bmdynip/activity/ManageHostnames.py).
   Membership commits before launch. [02-A](testing.md#uc-02) tests both
   failure locations. Removing a saved name to compensate would violate
   the operator's selection.
2. **From a change.** Start with [ScheduleDb.claim](../../bmdynip/container/interface/RuntimeDb.py).
   The [launch paths](design.md#schedule-ownership) show which caller can
   start a child. [UC-04](UC-04.md#analysis) separates a claim from an
   actual run. [04-B and 04-C](testing.md#uc-04) distinguish a duplicate
   poll from a lost launch. The persistent claim alone cannot establish
   successful execution of [UC-01](UC-01.md).

## Model review

The local BMUml build produced ten views. A first class diagram built
successfully but failed to route a dependency in the browser. Reordering
the classes preserved the dependencies. The revised views opened in
headless Chrome at 1440 × 960 and 390 × 844. The browser check followed
UC-04 to its launch sequence and then followed RunnerProcess to UC-02. Each generated entry matched the JSON at its source
range. Operator usability still needs human evaluation.

The implementation review also checked the reverse direction. Every
tracked application module with executable or domain content, deployment
input, schema, maintenance script and test file has a path in the model.
Package markers are excluded. A file link shows ownership. The
[case table](testing.md) states what was actually exercised.

## What remains open

The architect still owns zone changes, superseded request terminology,
missed launches and the support and credential policies. A separate
[deployment observation](deployment.md#cutover-and-recovery) must establish
writer fencing, reachability and rollback. Keep the existing resource
helper until its responsibilities are explicitly reassigned. No issue
resolution or release readiness follows from these results.
