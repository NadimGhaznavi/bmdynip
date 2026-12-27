# UC-GITHUB-PAGES · Find a published guide

[Project scenarios](../README.md) · [bmforge-github-pages](../../../.agents/skills/bmforge-github-pages/references/specification.md) `0.3.0` · [Pin](../../../.agents/bmforge/lock.json)

**Documentation delivery.** The [index](../../../index.md) links to operator and developer
guides. The [site configuration](../../../_config.yml) selects the shared theme.
The [workflow](../../../.github/workflows/jekyll-gh-pages.yml) builds and publishes from main.
Live acceptance follows authorized publication.

## Use case

A reader follows a project link to a guide and can return to the home page. Missing assets or dead navigation block acceptance.

[Analysis](#analysis) · [Design](#design) · [Artifacts](#artifacts) · [Acceptance](#acceptance)

## Analysis

The project supplies its content and identity. The site connects guides and provides consistent navigation.

## Design

The project supplies its title, subtitle, logo and guides. The `bmtheme` single layout renders the masthead, language links and responsive author profile. Apply the site base path once. Separate source review from authorized publication.

**Pinned references only** — [`_config.yml`](../../../.agents/skills/bmforge-github-pages/assets/_config.yml) · [`jekyll-gh-pages.yml`](../../../.agents/skills/bmforge-github-pages/assets/jekyll-gh-pages.yml)

## Acceptance

Follow a homepage button to a guide and return. Check for one branded header, readable phone navigation and the correct project path. Where translations exist, follow a language link and return to the localized homepage. Record live publication checks separately.

The [local model](../README.md#browse-the-diagrams) is built separately. The site configuration excludes `docs/up`. Publication and live guide navigation remain unverified.

## Artifacts

Follow the web interface button to the [guide](../../../pages/web-interface.md).
Check the [control panel screenshot](../../../pages/images/bmdynip-web-interface.png)
and return using Documentation index. Verify title, logo and language metadata
against the [Pages acceptance checks](../../../.agents/skills/bmforge-github-pages/references/specification.md#acceptance-checks).

## Project responsibilities

- [Release verification](../release.md)
