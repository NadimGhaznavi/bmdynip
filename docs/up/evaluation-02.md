# Iteration 2 · Verify the four operator goals

[Application model](README.md) · [Decisions](architecture.md) · [Prior recovery evaluation](evaluation.md)

Working tree based on `6e0fce0`, DevLog task 1130. The first six targeted
checks reproduced four assertion failures and one error. The failed-commit
check already passed. For the lookup case the test deliberately refused
a full snapshot read to expose the dependency on unrelated history.

| Goal | What was exercised | Local result |
|---|---|---|
| [UC-01](UC-01.md) | [Updater](../../tests/test_updater.py) and [runner](../../tests/test_runner_integration.py) | With no names, record the agreed public IP and leave DNS alone. Existing disagreement, overlap and interrupted-batch recovery checks passed. |
| [UC-02](UC-02.md) | [Membership API](../../tests/test_control_api.py) and [browser](../../tests/browser-control-check.js) | Commit failure prevented launch. Launch failure preserved membership. Invalid server settings produced a service error. Cancellation and confirmed removal preserved the expected state. |
| [UC-03](UC-03.md) | [Lookup](../../tests/test_dns_lookup.py), [API](../../tests/test_control_api.py) and browser | A full process buffer retained change history. Lookup of one registered name avoided a complete snapshot and left history unchanged. Removed names returned 404. The browser displayed separate submission and resolver labels. |
| [UC-04](UC-04.md) | [Schedule API](../../tests/test_runner_schedule.py), [shared state](../../tests/test_container.py) and [active runner](../../tests/test_runner_integration.py) | Invalid inputs were refused. Repeating a valid save succeeded. A missing shared row returned 503. Disabling the schedule during an update allowed completion and a subsequent manual update. |

Full discovery passed **166 tests with no skips**. The browser test included
31 checks. Use the [isolated suite procedure](evaluation.md#observed-results)
with Python 3.13.5, disposable MariaDB and headless Chrome. Browser
artifacts were captured in a temporary directory. Provider calls and
public IP discovery were controlled substitutes. Shared-state integration
used a local socket. These observations do not verify production DNS,
cluster networking, live migration or release readiness.

The actor and application boundaries are unchanged. The browser, SQL
and runner checks cover different failures. Retain all three. The
[open architecture decisions](architecture.md#decisions-still-open)
remain with the architect.
