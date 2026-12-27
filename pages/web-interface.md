---
title: "Web interface"
lang: en
locale: en-US
language_name: English
translation_key: bmdynip-web-interface
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

![Example control panel showing DNS status and the runner schedule for example.test]({{ '/pages/images/bmdynip-web-interface.png' | relative_url }})

## Open the interface

Open the configured HTTPS hostname on port 49700 with an operator
Kerberos ticket and a browser configured for Negotiate at that exact host.
In the lab use [BMDynIP](https://bmdynip.lab.osoyalce.com:49700/).
The [service contract]({{ site.baseurl }}{% link pages/service.md %})
describes setup. Only the readiness probe permits anonymous access.

The interface displays:

- The configured domain and observed public IPv4 address.
- The last check and submission times.
- Managed hostnames and their DNS status.
- The latest 100 DNS change requests.
- Recent process messages, including hostname additions, runner launches,
  discovery, DNS updates, and completion or failure. Each message identifies
  its source module.

Status refreshes every five seconds. Times use your browser's local timezone.

## Manage hostnames

### Add a hostname

Enter a single label, such as `wintermute`, and click **Add hostname**.
Nested names and the apex (`@`) are not supported.

Saving a hostname stores it in MariaDB and starts the installed runner
immediately. The runner waits for ordered DNS delete/add commands to finish
successfully before saving the submitted address. The Web UI remains available
while the runner works.

If the runner cannot start, the hostname remains saved for the next scheduled
or manual run, and the interface shows an error.

If a save request times out, check the refreshed hostname list before retrying.

### Check DNS status

**Submitted IPv4** shows the address recorded for the last completed update.
**DNS status** shows the result of a separate check through the server’s
resolver on page load and every refresh. A mismatch alone does not trigger
an update.

| Status | Meaning |
|---|---|
| **Current** | The hostname's A addresses match the expected public IP. |
| **Mismatch** | The hostname's A addresses differ from the expected public IP. |
| **Not found** | The lookup returned no A address. |
| **Lookup failed** | The DNS check could not complete. |
| **Resolved** | The lookup returned an A address, but the expected public IP is not yet known. |

Hover over a status to see the resolved addresses. DNS caching can delay
visible changes.

### Delete a hostname

Click **Delete** and confirm to stop managing the hostname. Its existing
GoDaddy A record and change history are retained.

Hostname changes persist across reloads. BMOps retires its own names through the service interface.

## Runner schedule

The **Runner schedule** panel controls automatic updates. In the shared
K3s deployment the server checks the schedule in MariaDB. A fresh shared
installation starts with scheduling disabled until cutover. Native
installations use a root cron job.

To enable scheduled runs, select **Enable scheduled runner**, enter a five-field cron
expression, and click **Update**. The default expression, `*/5 * * * *`,
runs every five minutes in the server's local timezone.

To disable scheduled runs, clear **Enable scheduled runner** and click **Update**.
Disabling the schedule does not interrupt a run already in progress.
Manual runs remain available.

Schedule changes persist across reloads and upgrades. On native installations
the Web UI service needs root privileges to save the schedule and cron runs
independently of the UI. In K3s the server must be running for scheduled
launches. After a save timeout, reload and check the saved settings before
retrying.

## Service status and troubleshooting

For K3s, follow the [shared container runbook]({{ site.baseurl }}{% link docs/container.md %}).
For a native installation, restart the Web UI as root from your BMDynIP checkout:

```sh
./scripts/restart.sh
```

The command waits for the service to become active and pass its `/ready`
database check, then prints:

```text
BMDynIP Web UI: active on port 49700 (listening on 0.0.0.0)
```

Installation, upgrades, and restarts wait up to ten seconds for readiness.

`GET /ready` and `HEAD /ready` return:

- HTTP `200` when live status and DNS history can be read.
- HTTP `503` when the database or its configuration is unavailable.

If the database is unavailable, the interface displays an error and disables
hostname changes until status can be refreshed.

Runner launch failures and DNS command failures appear in status messages.
The `gddy` commands write their output to the service log. View the log with:

```sh
journalctl -u bmdynip-web.service
```

To check GoDaddy authentication, follow the
[root DNS query guide]({{ site.baseurl }}{% link pages/root-authentication.md %}).

## Run from a development checkout

With database credentials and the domain configured, use Python 3.10 or newer
to start the Web UI:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-service.txt
BMDYNIP_ACCESS=/path/to/access .venv/bin/python -m bmdynip.server
```

Use the HTTPS hostname configured for the test service.

Stop the development server with Ctrl+C.
