# Engineering responsibilities

[Application model](../README.md) · [Implementation](../implementation.md) · [Evaluation](../evaluation-03.md)

The component IDs identify engineering procedures. They do not extend
the operator use-case numbering. The [pin record](../../../.agents/bmforge/lock.json)
identifies the upstream guidance for each page. The project files and tests
show the behaviour actually available. The [BMOps skill](../../../.agents/skills/bmops/SKILL.md)
has its own [adoption record](../../../.agents/skills/bmops/adoption.json).

| Component | Purpose |
|---|---|
| [Project](project.md) | A maintainer needs to identify which operator promise a proposed change affects. |
| [Constants](constants.md) | The maintainer needs stable defaults and identifiers across the runner, server and installer. |
| [Database](db-server.md) | An operator needs saved selections and change history to survive failures and replacement. |
| [Credentials](credentials.md) | An operator needs unattended access to DNS and the database without putting secret values in project files. |
| [Native installation](installation.md) | The operator needs a replacement installation to retain the configured domain, names, snapshot and schedule. |
| [Container delivery](containerization.md) | The operator needs to distinguish the tested image from the writer actually serving requests. |
| [Operator messages](localization.md) | An operator needs to tell whether a hostname was saved when an immediate launch failed. |
| [Visual documentation](graphics.md) | A reviewer needs to distinguish the network topology shown in a guide from a sequence of application operations. |
| [Failure investigation](rca.md) | An operator sees a mismatch after a successful submission and needs evidence before acting. |
| [Testing](testing.md) | The maintainer needs to distinguish locally verified outcomes from missing deployment evidence. |
| [Checkpoint](checkpoint.md) | The release manager needs a review tied to the exact candidate before publication. |
| [DevLog](dl.md) | The maintainer needs DevLog to associate each approved increment with its commit. |
| [GitHub Pages](github-pages.md) | A reader needs a route from the public index to the operator guide and back. |
| [UP documentation](up-docs.md) | A reviewer needs to follow a change from an operator goal to its test and back. |
