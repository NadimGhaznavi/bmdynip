# Development guidance

Start new or resumed work with the pinned DevLog skill. Read the
[project scenarios](docs/up/README.md) and identify the affected goal or
supporting procedure. Check the [architecture decisions](docs/up/architecture.md)
before changing code. Trace the failure path and test evidence back to
that goal. Keep proposals separate from agreed decisions. Stop and report
suspected upstream gaps before introducing a workaround.

Use the existing BMDynIP checkout (normally `/opt/dev/bmdynip`) by default.
Do not create a separate worktree unless the project owner asks for one.

Read and follow [Coding Guidelines](pages/coding-guidelines.md) before making
development changes in this repository. That document is the canonical guide
for BMDynIP's development style, documentation, verification, and release ownership.

Apply these guidelines to new and modified files. Keep changes focused on the
requested task; existing content is not a reason to expand the scope into an
unrelated refactor.
