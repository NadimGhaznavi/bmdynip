---
title: "BMDynIP"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: bmdynip-home
permalink: /
---

BMDynIP keeps GoDaddy DNS A records pointed at your current public IPv4 address.

[Run in a container]({{ site.baseurl }}{% link docs/container.md %}){: .btn}
[Open the web interface guide]({{ site.baseurl }}{% link pages/web-interface.md %}){: .btn}

## How it works

On Linux, the runner checks your public address every five minutes by default.
When it changes, the runner updates your hostnames through the [GoDaddy CLI](https://github.com/godaddy/cli).
Use the web interface to add hostnames, adjust the schedule and compare live DNS
with the last submitted address. MariaDB stores the records and change history.

## Operations

- [Configuration]({{ site.baseurl }}{% link pages/configuration.md %})
- [Running and monitoring]({{ site.baseurl }}{% link pages/running.md %})
- [Kerberos and the BMOps API]({{ site.baseurl }}{% link pages/service.md %})
- [Root GoDaddy authentication]({{ site.baseurl }}{% link pages/root-authentication.md %})

## Legacy installations

- [Native Linux installation]({{ site.baseurl }}{% link pages/installation.md %}) · [Uninstall]({{ site.baseurl }}{% link pages/uninstall.md %})
- [K3s pilot with node-local MariaDB]({{ site.baseurl }}{% link pages/k3s.md %})
- [Move BMDynIP before patching a K3s node]({{ site.baseurl }}{% link pages/k3s-maintenance.md %})

## Development

- [Architecture]({{ site.baseurl }}{% link pages/architecture.md %})
- [Database schema]({{ site.baseurl }}{% link pages/database-schema.md %})
- [Coding guidelines]({{ site.baseurl }}{% link pages/coding-guidelines.md %})
- [Changelog]({{ site.baseurl }}{% link CHANGELOG.md %})
