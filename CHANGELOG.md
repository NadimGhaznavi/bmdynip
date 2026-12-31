---
title: "Changelog"
lang: en
locale: en-US
language_name: English
translation_key: bmdynip-changelog
permalink: /CHANGELOG/
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

## [4.0.1] - 2026-12-31 @ 15:45

### Summary

The sidebar now names Bear & Moose so readers know where the link leads.

### Changed

- Rename the sidebar link from “My Website” to “Bear & Moose” and keep its destination unchanged.

## [4.0.0] - 2026-12-27 @ 14:42

### Summary

Operators and BMOps now authenticate over HTTPS with Kerberos. BMOps can
recover a saved request, inspect per-name evidence and retire one membership
without affecting later reuse of the hostname.

### Added

- Provide a loopback test service so BMOps can verify both Kerberos hops
  with simulated DNS writes.
- Exercise the allocation lifecycle against disposable MariaDB and verify
  mutual authentication with a private Kerberos realm.
- Protect the Web UI and allocation API with HTTPS and Kerberos. Without
  service configuration, only the readiness probe remains available.
- Preserve each allocation's identity, launch outcome and submission attempts
  when a name is retired or another record fails in the same batch.

### Changed

- Require the full approved hostname and reject a mismatched zone before saving.
- Show BMOps ownership in place of the operator delete action.
- Documented service setup and retry rules. The shared deployment requires
  an access Secret, an HTTPS probe and the additive allocation tables.

- Defined how BMOps can request management and inspect one approved name
  while BMDynIP retains control of DNS updates and scheduling.
- Distinguished the allocation reference from the lifetime of a managed
  hostname. Documented how a lost reply and a later reassignment affect
  the caller's authority and history. Mapped the four planned BMOps
  acceptance scenarios to gaps in the current application.
- Updated the BMForge manager and 13 skills to the 0.40.0 release, including
  DevLog. Kept the containerization 0.7.0 scripts for existing installations.
- Added the BMOps 0.7.0 skill and pinned BMUml 1.2.0 for the application
  and 1.6.0 for the separate documentation build.
- Added editable diagrams for the five interactions and documented the
  failure boundaries for retries, launches and readiness.
- Documented the four operator goals, their shared data and the independent
  readiness check used during startup and routing.
- Linked each scenario to executable paths, storage, deployment inputs and
  test cases. Replaced generic component guidance with project references
  and recorded the limits of local evidence.
- Separated shared schedule checks from HTTP request handling. The server
  checks for shutdown after claiming a minute and before starting a runner.

## [3.1.0] - 2026-12-24 @ 16:42

### Summary

BMDynIP retries interrupted DNS updates even if the public IP changes back.
Operators can reach the K3s interface from the lab LAN, and maintainers can
trace four application goals separately from deployment and release work.
The control panel and documentation now share the Bear & Moose visual identity.

### Fixed

- Keep DNS change history visible when recent runner messages fill the log.
  A lookup now reads only the selected hostname and its expected address.
- Report unavailable hostname and schedule storage as a service failure.
  Confirm the saved shared schedule before reporting success.
- The browser test now waits for actual dialog, save and refresh events
  instead of advancing the browser clock ahead of the local server.
- Keep incomplete DNS batches eligible for retry across runner restarts.
  Added regression checks for native and shared snapshots, including a
  timeout after deletion and a hostname removed before recovery.

### Added

- Adopted the project BMForge skills and linked four application use cases
  to the architecture decisions, components and acceptance checks.
  Separate guides retain deployment, lifecycle and release obligations.

### Changed

- Adopted the shared bmtheme layout for GitHub Pages and grouped guides by task.
- Restyled the control panel with a responsive status overview, DNS indicators
  and a compact runner schedule. The landscape ships with the server.
- Label the submitted address and current DNS status separately in the Web UI.
  Added checks that disabling automatic updates leaves manual and active runs intact.
- Separated hostname management and status inquiries from the HTTP handler.
  Database interfaces own the corresponding transactions. The updater now
  handles public IP observation even when the managed set is empty.
- Updated all 14 BMForge skills to the 0.39.1 release. The offline UP
  guide now explains how to separate operator tasks from system behaviour
  and when a read-only result warrants its own use case.
- Adopted BMForge container tools 0.7.0. Operators can verify existing
  resources without DBA access. Existing container-resources commands
  delegate to the dedicated scripts.
- Open the K3s Web UI at `http://bmdynip.lab.osoyalce.com:49700/` on the
  lab LAN without a port forward.

## [3.0.2] - 2026-12-19 @ 13:11

### Changed

- Legacy `scripts/uninstall.sh` now permanently removes configuration, saved
  data, installed credential files and the installer-managed local MariaDB
  database and account. Run it again to clean up files left by older releases.

## [3.0.1] - 2026-12-19 @ 12:46

### Summary

BMDynIP can run as one non-root K3s pod on either worker. Its schedule,
DNS history and last successful submission follow it through shared MariaDB.

### Added

- Publish a tested release image to BMConHub and provision the database
  and credentials independently. Access the private UI by port forwarding.
- Pin BMForge guidance for container publishing, installation, credentials
  and MariaDB connections.

### Changed

- Refresh the BMForge skill manager and troubleshooting references.
- The K3s installation guide now covers the first move from Wintermute to
  Neuromancer and verifies the three hostnames on the destination.
- New K3s installations start with a fresh database instead of importing a
  legacy SQL dump at startup.

### Fixed

- Scheduled and Web UI-triggered DNS updates on K3s now run without a manual
  source edit before building the image.

## [3.0.0] - 2026-12-12 @ 08:21

### Added

- Run BMDynIP on either of two K3s peers and use `bmdynipctl` to migrate its
  database, files and schedule before planned node maintenance.

### Changed

- Validated new record creation process.
- Refresh pinned BMForge troubleshooting references and management tooling,
  including local hash verification.

## [2.3.2] - 2026-10-29 @ 18:47

This release is named for the element **Gold (Au)**. Gold is so malleable that 
a single gram can be hammered into a sheet covering roughly a square meter.

### Fixed

- Retry failed or timed-out GoDaddy DNS commands instead of saving them as
  submitted. Run commands sequentially and report failures in status messages.

## [2.3.1] - 2026-10-28 @ 04:59

- Updated readme.

## [2.3.0] - 2026-10-20 @ 18:56

This release is named for the element **Hydrogen (H)**. Hydrogen is the most abundant element in the universe, hydrogen fuels the stars and accounts for roughly 75% of ordinary matter by mass.

- Declare CMDB application, filesystem, database, and listener metadata, and use
  these declarations for runtime defaults and installation.
- Support validated Web UI listener overrides in `conf/bmdynip.json`, shared by
  service startup and deployment readiness checks.

## [2.2.0] - 2026-10-08 @ 06:00

## [2.1.7] - 2026-10-07 @ 04:36

- Added a reference to my KB article on setting up GoDaddy's PAT.

## [2.1.6] - 2026-10-07 @ 03:56

- Added *front end matter* to the *DB Schema* and *Coding Guidelines* page.

## [2.1.4] - 2026-10-07 @ 03:40

- Minor website edits.

## [2.1.2] - 2026-10-07 @ 02:46

### Added

- Architecture page with a nice diagram.

### Changed

- Complete website contents review and updates.

### Removed

- Remove automatic import of legacy JSON hostname lists during installation and
  upgrades. Manage hostnames through the Web UI.

## [2.1.1] - 2026-10-06 @ 04:54

- MyCount update.

## [2.1.0] - 2026-10-06 @ 04:44

### Added

- Add the "Rebuild Jekyll Site" GitHub Actions workflow for manual site rebuilds
  and automatic deployment on pushes to `main`.

## [2.0.1] - 2026-10-05 @ 18:48

- Add CMDB scanner metadata: subtype `Dynamic DNS Service`, supplier `Nadim-Daniel`,
  and codename `Insight`.
- Updated `scripts/new-release.sh`.

## [2.0.0] - 2026-10-04 @ 23:54

### Fixed

- Make installed BMDynIP releases discoverable by CMDB through readable version
  constants, updated on upgrade and removed on uninstall.
- Refresh only changed status text every five seconds, preserving table rows,
  keyboard focus, and unfinished hostname input without flicker.

## [1.7.0] - 2026-10-04 @ 23:38

### Added

- Check registered hostnames through DNS on page load and each refresh, showing
  Current, Mismatch, Not found, or Lookup failed in the status column.

### Changed

- Dispatch ordered GoDaddy DNS commands without waiting for completion or parsing
  their output. Save and display the submitted address immediately.

## [1.6.3] - 2026-10-04 @ 23:22

### Fixed

- Invoke `gddy` with root's configured authentication instead of overriding it
  with the legacy BMDynIP PAT. Installation and upgrades no longer require or copy that PAT.
- Remove the PAT-replacement advice from authentication failure messages.

## [1.6.1] - 2026-10-04 @ 23:12

### Fixed

- Show the sanitized DNS failure reason in status messages, including GoDaddy
  authentication rejection and instructions to refresh the configured PAT.

## [1.6.0] - 2026-10-04 @ 23:05

### Added

- Show hostname addition and runner process steps in the Web UI status messages,
  including discovery, DNS updates, completion, and failures with module names as sources.

## [1.5.0] - 2026-10-04 @ 22:41

### Added

- Start the runner immediately after adding a hostname in the Web UI, with
  clear feedback if the name is saved but the runner cannot launch.

## [1.4.1] - 2026-10-04 @ 22:16

### Fixed

- Refresh installed GoDaddy credentials from `$HOME/.godaddy-cli` during
  installation and upgrades; normal runtime continues to use `/etc/bmdynip/auto.env`.

## [1.4.0] - 2026-10-04 @ 22:02

### Added

- Import existing JSON hostnames into MariaDB once during installation or upgrade,
  preserving later Web UI changes and the original configuration file.
- Connect the Web UI to persistent hostname management, live system status,
  and database-backed DNS change history, with automatic status refresh.
- Provision the local MariaDB database and account, save protected database
  credentials, and apply the schema during installation and upgrades.
- Retain existing database credentials and records when reapplying the schema.

### Fixed

- Wait for database-backed Web UI readiness during installation, upgrades, and
  restarts; report unavailable credentials, schema, or database instead of success.
- Update running and uninstall guidance for database-backed hostname management,
  live status, and retained database records.

## [1.3.0] - 2026-10-04 @ 20:37

### Added

- Expose the runner cron schedule in the Web UI with an enabled checkbox,
  cron expression, and Update button; default to every five minutes.

### Fixed

- Preserve custom and disabled runner schedules during installation and upgrades.

## [1.2.2] - 2026-10-04 @ 20:18

### Fixed

- Declare PyMySQL in `requirements.txt` and bundle it in both executable
  archives during installation and upgrades.

## [1.2.1] - 2026-10-04 @ 20:09

### Fixed

- Stop the Web UI before deploying an upgrade and start it afterward.
- Allow the Web UI time to become active before failing its readiness check.

## [1.2.0] - 2026-10-04 @ 20:02

### Added

- Add `scripts/upgrade.sh` to redeploy BMDynIP and restart the Web UI while
  preserving configuration, saved state, and credentials.

## [1.1.0] - 2026-10-04 @ 19:58

### Added

- Add the MariaDB schema for the CWM WAN connection model, per-record change requests,
  and managed DNS records.

### Fixed

- Show the Web UI listening address in status output instead of the localhost readiness URL.

## [1.0.3] - 2026-10-04 @ 15:05

### Fixed

- Start the Web UI on port 49700 during installation and enable it at boot.
- Restart the Web UI on upgrades and print its status and port after HTTP responds.

### Added

- Add `scripts/restart.sh` to restart the Web UI and report its status and port.

## [1.0.2] - 2026-10-04 @ 10:28

### Fixed

- Create the protected GoDaddy credential file during first installation using
  root's `/root/.godaddy-cli` PAT, `GDDY_PAT`, or hidden PAT entry, and preserve
  existing credentials on reinstall.
- Use the saved production PAT for DNS updates even when `GDDY_PAT_PROD` is set.

## [1.0.1] - 2026-10-04 @ 10:17

### Added

- Add a web UI preview on port 49700 with logo-matched colors, system status,
  sample A-record management, and activity messages. Preview changes reset on reload.

### Summary

Rename the project to BMDynIP (Bear & Moose), updating branding, GitHub and
website references, application names, and installation paths consistently.

### Changed

- Rename the Python package to `bmdynip` and the constants class to `DBMDynIP`.
- Use `bmdynip` for the executable, configuration filename, cron job, and syslog tag.
- Update installation and credential paths to `/opt/prod/bmdynip` and `/etc/bmdynip/auto.env`.
- Update documentation, tests, logo filename, and the site address to `bmdynip.osoyalce.com`.
- Identify BM as Bear & Moose and link to `osoyalce.com` from the documentation index.
- Adopt BMGeoIP's development guidance, adapted to BMDynIP's updater, installation, and verification workflows.

## [1.0.0] - 2026-09-26 @ 14:42

### Added

- Document root's GoDaddy PAT setup, the distinction from dan's OAuth login, authentication checks, and token rotation in a dedicated guide.

## [0.2.0] - 2026-09-26 @ 14:20

### Summary

Add the cron-driven public IPv4 updater for configurable hostnames, with root
installation and uninstall scripts that preserve configuration and data.

### Added

- Configure one domain and a hostname list, empty by default; no application hostnames are hardcoded.
- Add public-IP discovery, DNS record entities, and the update activity with GoDaddy CLI and saved-state interfaces.
- Add root installation under `/opt/prod/bmdynip` and a cron job every five minutes.
- Read the root-owned GoDaddy PAT from `/etc/bmdynip/auto.env` with mode `0600`.
- Preserve saved state on DNS failure, skip overlapping runs, and refresh records when configuration changes.
- Document installation, configuration, logging, and uninstall behavior.
- Include production credential setup and installation verification commands in the user guides.
- Add the GoDaddy CLI path as `DBMDynIP.GODADDY_CLI`.
- Add the ipify and ifconfig.me URLs as `DBMDynIP.PUBLIC_IP_URLS`.
- Define the five-minute cron schedule as `DBMDynIP.CRON_SCHEDULE`.

### Changed

- Move configuration and running instructions into separate guides, linked from installation and the documentation index.
- Move uninstall instructions into their own guide.

## [0.1.0] - 2026-09-26 @ 13:35

### Summary

### Added

- Add isolated release-script checks covering publication to a local Git remote and validation failures.
- Copy `scripts/new-release.sh` from R3el.
- Add the project `VERSION` constant, initially `0.0.1`.
- Document the constants naming convention in the coding guidelines.

### Changed

- Validate release and stored versions as Semantic Versions, rejecting duplicate version declarations and numeric prerelease identifiers with leading zeroes.
- Follow Ax3l's constants convention with `DBMDynIP.VERSION` in `DBMDynIP.py`.
- Adapt the release script to read and update the BMDynIP version constant.
- Use Jekyll-generated documentation links and remove links to missing pages inherited from R3el.

### Removed

---
