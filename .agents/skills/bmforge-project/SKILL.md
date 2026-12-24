---
name: bmforge-project
description: Apply BMForge's pinned greenfield application architecture, Activity/Interface/Entity classification, engineering contract and technology boundaries. Use for new application design, module placement, component selection and Codex implementation planning.
---

# Build within the BMForge contract

Apply [our Unified Process](references/usdp.md).
Start with the [architecture](references/usdp/evolution.md#architecture) decision that affects the most important scenario.

Read `references/engineering-contract.md`, `references/classification.md`, `references/component-blueprints.md` and `references/specification-lifecycle.md` only as needed. This skill controls application architecture, not an application implementation.

Use the existing local checkout at `/opt/dev/<repo>` directly for project
work. Respect the actual directory name and case. Use a different workspace
or a separate Git worktree only when the user explicitly requests it.
Do not create an isolated checkout by default. Check the repository root,
current branch and local changes before editing. Preserve unrelated work.
If the local checkout is unavailable, report that before creating a copy.

- **Implementation authorization gate:** Discussion, read-only investigation and design are not permission to change a project. Do not edit files or install packages until the user clearly authorizes the agreed implementation. A direct implement/fix request counts without magic words. After approval, complete the scoped work and tests without per-file prompts; pause for material scope changes, new dependencies or unapproved architecture. Implementation approval excludes commit, push, release and deployment. When `bmforge-dl` is selected, an explicit `dl publish` covers the release and its required in-scope commits and pushes.
- Start from explicit user requirements. DevLog-sized applications are only useful examples; do not automatically build a time tracker or preselect components.
- Start with `docs/up/README.md`. Use `bmforge-up-docs` for the affected scenario, test design and release review. Follow the change back to its goal and flag gaps. Preserve the pinned starters.
- Use `bmforge-checkpoint` optionally after an iteration. Before every release, complete its mandatory release review and record the pass for the exact verified candidate. Never substitute an iteration check or a record for an earlier commit.
- Keep `bmuml==1.2.0` from PyPI in the generated `requirements.txt`. Use
  the application environment for UML. The UP skill describes the asset API.
- Every new app adopts `bmforge-constants` for stable identifiers, `bmforge-localization` for source-language message keys, and `bmforge-credentials` for credential ownership. Native uninstall and container deprovisioning erase owned application data. Preserve credentials until explicit decommission. Even a library-only or client-only installation must leave a versioned, owned `BASE_DIR`. Do not claim an installed version for an unverified package. Do not localize API identifiers or generate unrequested translations.
- Separate `activity/` (use-case orchestration), `interface/` (technology and domain bridges), and `entity/` (data), with `constants/` and `server/` only where appropriate. Use composition; avoid invented frameworks, base classes and unused packages.
- Select locally installed component skills by requirement. If a missing component is needed, ask before using `python3 .agents/bmforge/manage.py add --project . --components <name>`; do not silently install one.
- Infrastructure modules and browser libraries are fixed by the selected skill's local `references/specification.md`. Ask before deviating, introducing alternatives or adding unrelated frameworks.
- Each application owns its copied/adapted implementation and tests. Do not import BMForge or another application's runtime code.
- For applications with more than one service, create an executable `scripts/services` supporting `start` and `stop`. Run the application's start/stop commands sequentially in an explicit order. Keep it simple; no dependency awareness is required.
- **Every completed logical change requires an immediate `CHANGELOG.md` update under `## [Unreleased]`**, including code, tests, documentation, configuration and small fixes. For every meaningful improvement, add or refresh one plain-English `### Summary`, even for a single change. Do not defer either step to release time. Read `references/changelog-maintenance.md` and verify the entry before declaring the task complete.
- Run `python3 .agents/bmforge/manage.py check --project .` before the first BMForge-derived edit in a Codex session; notify the user about available versions. Checking does not authorise applying them.
- Bootstrap already generated `scripts/new-release.sh`, version metadata, changelog, CMDB checker and the selected lifecycle scripts. After an explicitly approved first commit on `main`, the project-local `manage.py setup-branches --dry-run` and `setup-branches` actions establish the local `dev`/feature release lineage. Do not silently commit or push. Test each selected distribution before release. Follow `bmforge-installation` for native hosts and `bmforge-containerization` for images and resources. Match `distribution` in the release script to `native`, `container` or `both`. Refer to `references/release-setup.md` and `references/creating-a-release.md` when the user asks to release; never create an alternative release system or run it without authorisation.
- Derive the smallest coherent plan, test acceptance criteria, and keep user-controlled release operations outside this skill.
