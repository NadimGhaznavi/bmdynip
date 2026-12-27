# Release verification

[Scenarios](README.md) · [Decision source](../../pages/coding-guidelines.md) · [Current evidence](evaluation-03.md) · [Supporting checks](testing.md#supporting-procedures)

## Responsibility

The release manager needs to connect a reviewed candidate to a tag, published image and running version.

## Analysis

A changed candidate invalidates prior evidence. A successful local run does not demonstrate rollout.

## Design

Review the exact commit and its test environment before release. The current release script lacks checkpoint enforcement. The image publication process consumes a release tag.

## Artifacts

Use a disposable local remote for rehearsal. Record live digest and active version separately. GitHub Pages publishes operator guides.

- [`scripts/new-release.sh`](../../scripts/new-release.sh)
- [`scripts/test-release.sh`](../../scripts/test-release.sh)
- [`scripts/publish-container.sh`](../../scripts/publish-container.sh)
- [`.github/workflows/jekyll-gh-pages.yml`](../../.github/workflows/jekyll-gh-pages.yml)
- [`CHANGELOG.md`](../../CHANGELOG.md)

Related components include [checkpoint](components/checkpoint.md), [dl](components/dl.md), [github-pages](components/github-pages.md), [graphics](components/graphics.md), [testing](components/testing.md), [project](components/project.md).

## Acceptance

Refuse stale or missing evidence before modifying release refs. Check the tag, image receipt and active version independently.

- [`tests/test_new_release.py`](../../tests/test_new_release.py)
- [`tests/test_container.py`](../../tests/test_container.py)

The release manager owns publication. Mandatory checkpoint enforcement and [live deployment evidence](deployment.md) remain open.
