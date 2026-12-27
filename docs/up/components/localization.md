# UC-LOCALIZATION · Understand the outcome of an edit

[Project scenarios](../README.md) · [bmforge-localization](../../../.agents/skills/bmforge-localization/references/specification.md) `0.1.0` · [Pin](../../../.agents/bmforge/lock.json)

## Use case

An operator needs to tell whether a hostname was saved when an immediate launch failed.

## Analysis

The stored outcome and the text describing it have different consumers. The UI must preserve the distinction between launch, submission and resolution.

## Design

BMDynIP currently uses English strings in the server and browser. The API supplies an ID and runnerStarted flag on creation. The editor selects its feedback from that result. Language selection and catalogue fallback are not implemented.

## Artifacts

[HTTP response](../../../bmdynip/server/__main__.py), [membership feedback](../../../bmdynip/server/static/ui.js) and [schedule feedback](../../../bmdynip/server/static/schedule.js).

**Pinned references only** — [`Localizer.py`](../../../.agents/skills/bmforge-localization/assets/Localizer.py) · [`DText.py`](../../../.agents/skills/bmforge-localization/assets/DText.py) · [`en.json`](../../../.agents/skills/bmforge-localization/assets/en.json)

## Acceptance

[02-A and 02-C](../testing.md#uc-02) cover visible outcomes. The pinned localization examples are reference material. No additional language or fallback behaviour was verified.

## Project responsibilities

- [UC-02 · Manage hostnames](../UC-02.md)
- [UC-03 · View DNS status and change history](../UC-03.md)
- [UC-04 · Configure the update schedule](../UC-04.md)
