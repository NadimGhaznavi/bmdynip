# Test model · What would disprove the design?

[Application model](README.md) · [Implementation](implementation.md) · [Evaluation](evaluation-03.md)

Each case below states the condition and the distinguishing result.
The linked tests implement the procedures. Use the named methods to
select a single example. For the integrated run use the procedure below.
Test results belong to a particular build and environment.

## UC-01

[Maintain dynamic DNS](UC-01.md) · D-02, D-03, D-04

| Case | Input and expected observation | Procedure |
|---|---|---|
| 01-A | Agree on A and submit two names. Repeat with the same names. No second replacement. Disagreement leaves the prior state intact. | [Runner](../../tests/test_runner_integration.py) · `test_ui_names_run_persist_and_unchanged_run_skips_dns` and `test_invalid_discovery_preserves_dns_history_and_saved_state` |
| 01-B | Complete A, partly submit B and return to A. Repair despite the matching snapshot, clear the error, then skip. Repeat with an intervening removal and leave the removed name alone. | [Both snapshot backends](../../tests/test_runner_integration.py) · `test_recovery_when_ip_returns_to_file_snapshot` and `test_recovery_when_ip_returns_to_shared_snapshot` |
| 01-C | Interrupt a provider call before logging failure. A pending marker must survive. Empty membership records an observation without DNS writes. | [Interruption and empty-set cases](../../tests/test_runner_integration.py) and [command ordering and timeouts](../../tests/test_updater.py) |

## UC-02

[Manage hostnames](UC-02.md) · D-01, D-04

| Case | Input and expected observation | Procedure |
|---|---|---|
| 02-A | Fail a commit. No launch. Fail the launch instead. The saved ID and negative launch result must both be returned. | [API](../../tests/test_control_api.py) · `test_failed_commit_never_launches_the_runner`, `test_launch_failure_reports_saved_hostname` and [child cleanup](../../tests/test_runner_process.py) |
| 02-B | Send an invalid label, a duplicate and an edit during a run. Refuse mutation while permitting a snapshot. | [API validation and busy writer](../../tests/test_control_api.py), [runner lock](../../tests/test_runner_integration.py) |
| 02-C | Cancel removal, then confirm. Reload and verify membership changed only after confirmation and history survived. Lose a save reply and refresh. | [Browser actions](../../tests/browser-control-check.js), [Chrome fixture](../../tests/test_control_browser.py) and [persistence](../../tests/test_control_api.py) |

## UC-03

[View DNS status](UC-03.md) · D-03

| Case | Input and expected observation | Procedure |
|---|---|---|
| 03-A | Return duplicate addresses for several socket types, an extra address, no addresses and a timeout. Distinguish Current, Mismatch, Not found and Lookup failed. With no expected address report Resolved for a nonempty answer. | [Resolver](../../tests/test_dns_lookup.py) |
| 03-B | Fill the process buffer and retain request history. Check one name without retrieving the full history. Remove it and receive 404 without a lookup. | [API](../../tests/test_control_api.py) · `test_history_survives_a_full_process_message_buffer`, `test_lookup_reads_only_the_selected_name_and_does_not_change_history` and [message retention](../../tests/test_status_messages.py) |
| 03-C | Fail a refresh and restore the database. The browser warns about stale data and permits editing again after recovery. | [Browser checks](../../tests/browser-control-check.js) and [outage fixture](../../tests/test_control_api.py) |

## UC-04

[Configure the update schedule](UC-04.md) · D-05

| Case | Input and expected observation | Procedure |
|---|---|---|
| 04-A | Save a disabled custom rule, reload and reinstall. Invalid input or failed publication preserves the old cron file. A missing shared row fails the save. | [Cron](../../tests/test_runner_schedule.py) and [shared API](../../tests/test_control_api.py) |
| 04-B | Poll twice within one minute. Launch only after a successful claim. Replace the schedule object and attempt the same persistent claim again. Only one succeeds. | [Poll tests](../../tests/test_scheduled_runner.py) and [shared database](../../tests/test_container.py) · `test_shared_state_survives_replacement` |
| 04-C | Fail the claim or launch. Do not spin within the minute. Trigger termination inside a successful claim. Skip launch and the next request. Native drain mode installs no shared trigger. | [ScheduledRunnerTests](../../tests/test_scheduled_runner.py) |
| 04-D | Disable the schedule during a provider call. Finish the active run and allow a later manual invocation. | [Runner integration](../../tests/test_runner_integration.py) · `test_disabling_shared_schedule_does_not_interrupt_or_block_manual_updates` |

## UC-07

[Check service readiness](UC-07.md) · D-06

| Case | Input and expected observation | Procedure |
|---|---|---|
| 07-A | Empty database or recorded provider error. GET returns ready and HEAD returns 200 without a body. | [Readiness](../../tests/test_readiness.py) · `test_empty_database_and_failed_updater_are_ready` |
| 07-B | Make history unreadable or credentials unsafe. Expect 503, release the connection and recover after restoration. A static page can still load. | [Readiness](../../tests/test_readiness.py) · `test_missing_history_table_is_not_ready`, `test_unsafe_credentials_are_not_ready` and `test_failed_snapshot_is_not_ready_and_connection_closed` |

## Integrated procedure

Use a development virtual environment with [application dependencies](../../requirements.txt).
Provide Python 3.13, Git, MariaDB client tools and a fresh private,
socket-only MariaDB instance. The fixture needs database administration
rights and creates and drops test databases and accounts. Never point
the socket at a live database. Use an isolated headless Chrome profile
through the test fixture. Run from the repository root.

```sh
export BMDYNIP_TEST_DB_SOCKET=/path/to/disposable/mysql.sock
export BMDYNIP_TEST_CHROME=/path/to/google-chrome
.venv/bin/python -B -m unittest discover -s tests -v
```

Inspect skips as well as the exit status. The [release test wrapper](../../scripts/test-release.sh)
unsets both integration variables. A passing wrapper alone leaves database
and browser evidence outstanding. For the five schedule coordination
checks alone, use `-p test_scheduled_runner.py` with discovery.

## Supporting procedures

| Responsibility | Local evidence | Separate owner observation |
|---|---|---|
| Data ownership | [Schema](../../tests/test_schema.py), [provisioning](../../tests/test_database_provisioning.py) and [listener overrides](../../tests/test_network.py) | DBA verifies production credentials, TLS and grants. |
| [Lifecycle](lifecycle.md) | [Upgrade preservation](../../tests/test_upgrade.py), [reinstall and removal](../../tests/test_updater.py) | Installer verifies version, stored settings and readiness on the target. |
| [Deployment](deployment.md) | [Pilot transfer](../../tests/test_k3s_handoff.py), [shared state](../../tests/test_container.py) | Operator verifies fencing, actual digest, LAN access, first due run and rollback. |
| [Release](release.md) | [Branch and tag rehearsal](../../tests/test_new_release.py) with disposable Git repositories | Release manager owns the candidate review, publication and digest verification. |
