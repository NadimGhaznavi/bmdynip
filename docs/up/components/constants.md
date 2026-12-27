# UC-CONSTANTS · Keep identifiers stable

[Project scenarios](../README.md) · [bmforge-constants](../../../.agents/skills/bmforge-constants/references/specification.md) `0.1.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

The maintainer needs stable defaults and identifiers across the runner, server and installer.

## Analysis

Listener defaults and the installed paths have several consumers. The pending marker must retain the same spelling across restarts.

## Design

DBMDynIP declares literal release metadata, listener defaults, component paths and timeouts. DDbMgr supplies connection defaults and the pending marker. Network validates local overrides before a listener starts.

## Artifacts

[DBMDynIP](../../../bmdynip/constants/DBMDynIP.py), [DDbMgr](../../../bmdynip/constants/DDbMgr.py), [Network](../../../bmdynip/interface/Network.py), [PublicIpDb](../../../bmdynip/interface/PublicIpDb.py).

## Acceptance

[Network tests](../../../tests/test_network.py) check literal defaults, overrides and invalid input. [01-C](../testing.md#uc-01) depends on reading the same marker after interruption.

## Project responsibilities

- [UC-01 · Maintain dynamic DNS records](../UC-01.md)
- [UC-07 · Check service readiness](../UC-07.md)
