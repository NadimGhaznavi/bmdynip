# Iteration 1 · Recover after a partial DNS update

[Scenarios](README.md) · [UC-01](UC-01.md)

The operator needs a failed batch to remain eligible for retry. Use disposable MariaDB, simulated discovery and a stateful substitute for GoDaddy. Check both file and database snapshots. A real provider and production rollout are outside this iteration.

| Case | Required observation |
|---|---|
| First submission and unchanged rerun | Submit the names once, then make no provider calls. |
| Discovery disagreement | Leave DNS and the previous successful snapshot untouched. |
| Partial change and return to the prior IP | Retry even when the last completed snapshot matches. Restore the managed addresses and clear the failure. |
| Removal during recovery | Exclude the removed name from the next submission. |

Baseline at 6e0fce0 with local changes: a simulated partial change from A to B followed by a return to A produced zero recovery calls and exit 0.

## Observed results

Working tree based on `6e0fce0`, DevLog task 1085. With the two new
reversal tests and the original updater, both tests failed. After the
change, full discovery passed **158 tests, zero skips** using Python
3.13.5, disposable socket-only MariaDB and headless Chrome. Set
`BMDYNIP_TEST_DB_SOCKET` to a disposable instance and
`BMDYNIP_TEST_CHROME` to the browser executable before running
`.venv/bin/python -B -m unittest discover -s tests -v`. Never use an
operational database for these checks.

| Goal | Evidence and remaining limits |
|---|---|
| [UC-01](UC-01.md) | The [integration suite](../../tests/test_runner_integration.py) passed the file and shared snapshot reversal cases, including timeout after deletion, current membership, cleared error and unchanged rerun. Interruption without a logged error also passed. Shared storage used RunnerState with a local test connection. No live DNS changes. |
| [UC-02](UC-02.md) | API persistence passed. Chrome timed out after confirmation under the virtual clock. Waiting for real browser completion passed the standalone check and full suite with the original assertions, including loss of response and database recovery. |
| [UC-03](UC-03.md) | Status and lookup checks passed with substitutes. The resolver view is separate from submission history. The meaning of a superseded request remains open. |
| [UC-04](UC-04.md) | Schedule tests passed locally. |
| [Deployment](deployment.md) | Replacement tests passed locally. A live worker move, network reachability and fencing remain unverified. |
| [Lifecycle](lifecycle.md) | Container script equality and legacy command routing via help passed. No provisioning, credential changes or live deprovisioning were performed. Native uninstall tests demonstrate the existing policy only. |
| [Release](release.md) | Local release rehearsals passed. No candidate checkpoint, tag, push or deployment was performed. |

## Test and artifact ownership

Keep MariaDB for persistence across connections, the simulated provider for
partial writes and Chrome for focus, confirmation and visible outcomes.
The API cannot demonstrate browser behaviour. The old container lifecycle
implementation was replaced by delegation. Keep its command aliases for
operator compatibility. Keep the historical lastAppliedOn fixture separate
from current submission evidence. Check for external model consumers and
decide pilot support before removing entity classes or handoff fixtures.
