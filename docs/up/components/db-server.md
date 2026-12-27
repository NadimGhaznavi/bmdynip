# UC-DB-SERVER · Save a complete domain change

[Project scenarios](../README.md) · [bmforge-db-server](../../../.agents/skills/bmforge-db-server/references/specification.md) `0.7.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

An operator needs saved selections and change history to survive failures and replacement.

## Analysis

Membership and history have separate identities. A transaction protects related rows. An external provider operation cannot roll back with the database.

## Design

The [connection factory](../../../bmdynip/app/database.py) selects the native or shared manager. DnsRecordDb owns membership, PublicIpDb owns request progress, UiDb reads a consistent snapshot, and ScheduleDb updates the shared rule.

## Artifacts

[Schema](../../../schema/bmdynip-schema-v1.sql), [shared state](../../../schema/container.sql), [native manager](../../../bmdynip/interface/DbMgr.py), [shared manager](../../../bmdynip/container/interface/DbMgr.py) and [data map](../implementation.md#data-and-resource-ownership).

**Pinned references only** — [`DbMgr.py`](../../../.agents/skills/bmforge-db-server/assets/DbMgr.py) · [`VisitDb.py`](../../../.agents/skills/bmforge-db-server/references/source/mycount/mycount/interface/VisitDb.py)

## Acceptance

[Schema tests](../../../tests/test_schema.py) check rollback and preserved history. [01-B](../testing.md#uc-01) exercises both snapshot stores. Socket-based checks leave live TLS and grant verification to the DBA.

## Project responsibilities

- [UC-01 · Maintain dynamic DNS records](../UC-01.md)
- [UC-02 · Manage hostnames](../UC-02.md)
- [UC-03 · View DNS status and change history](../UC-03.md)
- [UC-04 · Configure the update schedule](../UC-04.md)
- [Installation and retirement](../lifecycle.md)
- [UC-07 · Check service readiness](../UC-07.md)
