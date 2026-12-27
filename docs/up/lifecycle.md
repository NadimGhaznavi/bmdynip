# Installation and retirement

[Scenarios](README.md) · [Decision source](../../pages/uninstall.md) · [Current evidence](evaluation-03.md) · [Supporting checks](testing.md#supporting-procedures)

## Responsibility

The operator uses installation and resource tools outside the running application. The operator upgrades without losing configuration or removes an owned installation without disturbing external resources.

## Analysis

Distinguish owned data, operator credentials and dedicated logins. Native cleanup currently removes installed credentials. BMForge reserves credential retirement for confirmed decommission.

## Design

Use the [BMOps skill](../../.agents/skills/bmops/SKILL.md) for infrastructure
requests. BMDynIP still uses the containerization 0.7.0 resource commands
and the credentials 0.2.0 helper. The newer BMForge guidance assigns
database provisioning to BMOps. Moving these operations requires a separate
handoff that preserves existing resources and credentials.

The native installer provisions local resources. The container resource helper and credential helper manage separate responsibilities. A failed preflight must leave existing resources intact.

## Artifacts

Keep [native installation](../../pages/installation.md) separate from [shared container resources](../../docs/container.md).

- [Native entry](../../scripts/install.sh) invokes [install.py](../../scripts/install.py). The [credential wrapper](../../scripts/credentials.sh) runs the credential helper. The [provisioning alias](../../scripts/provision.sh) invokes the container tool.
- [Provision](../../scripts/provision-container.sh), [verify](../../scripts/verify-container.sh) and [deprovision](../../scripts/deprovision-container.sh) use containerization 0.7.0. The previous installer profile delegates to them.
- [Container contract checks](../../tests/test_container.py)
- [`scripts/install.py`](../../scripts/install.py)
- [`scripts/credentials.py`](../../scripts/credentials.py)
- [`scripts/container_tool.py`](../../scripts/container_tool.py)
- [`credentials.json`](../../credentials.json)
- [`container.json`](../../container.json)

Related components include [credentials](components/credentials.md), [installation](components/installation.md), [containerization](components/containerization.md), [db-server](components/db-server.md), [testing](components/testing.md).

## Acceptance

Check preserved settings on upgrade, refusal of unsafe paths, external resource survival and repeat cleanup.

- [`tests/test_upgrade.py`](../../tests/test_upgrade.py)
- [`tests/test_database_provisioning.py`](../../tests/test_database_provisioning.py)
- [`tests/test_updater.py`](../../tests/test_updater.py)

Architect to decide the native support horizon and credential retention policy before changing deletion behaviour.
