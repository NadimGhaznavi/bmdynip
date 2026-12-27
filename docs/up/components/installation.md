# UC-INSTALLATION · Install and retire an application

[Project scenarios](../README.md) · [bmforge-installation](../../../.agents/skills/bmforge-installation/references/specification.md) `0.6.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

The operator needs a replacement installation to retain the configured domain, names, snapshot and schedule.

## Analysis

An upgrade must distinguish a failed preflight from a replacement that has already stopped the previous service. Retirement has different ownership consequences.

## Design

Stage dependencies and two executable archives. Preserve installed configuration, use the writer lock during replacement, install the existing schedule and check the restarted service. The native uninstaller also removes its owned database, local account and installed credentials. External resources must survive.

## Artifacts

[Installer](../../../scripts/install.py), [upgrade](../../../scripts/upgrade.sh), [restart](../../../scripts/restart.sh), [removal](../../../scripts/uninstall.sh) and [database provisioning](../../../bmdynip/interface/DatabaseProvisioning.py).

## Acceptance

[Upgrade tests](../../../tests/test_upgrade.py) check preflight failures and preservation. [Provisioning tests](../../../tests/test_database_provisioning.py) check local ownership. Verify version, dependency imports, cron and readiness separately on an installed target. No target upgrade was attempted.

## Project responsibilities

- [UC-04 · Configure the update schedule](../UC-04.md)
- [Deployment and handoff](../deployment.md)
- [Installation and retirement](../lifecycle.md)
- [UC-07 · Check service readiness](../UC-07.md)
