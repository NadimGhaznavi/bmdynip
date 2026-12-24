---
title: "Uninstall"
lang: en
locale: en-US
language_name: English
translation_key: bmdynip-uninstall
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

**Legacy host installs only.** This permanently deletes the native installation
and its data. Back up anything you need first. You can rerun the command
to clean up files left by an earlier uninstall.

Run as root from the BMDynIP checkout on the legacy host.

```sh
./scripts/uninstall.sh
```

The script disables and removes `bmdynip-web.service`, removes
`/etc/cron.d/bmdynip` and waits for any active update to finish. It deletes
the entire `/opt/prod/bmdynip/` directory and the `database.env` and
`auto.env` files in `/etc/bmdynip/`.

When `database.env` identifies the installer’s local MariaDB database and
account, the script drops `bmdynip` and `'bmdynip'@'localhost'`. Keep MariaDB
running with root socket access until cleanup succeeds. If the file is
missing or specifies a custom database or account, the script skips database
removal.

GoDaddy DNS records, root’s GoDaddy CLI login and
[container resources]({{ site.baseurl }}{% link docs/container.md %}) remain intact.
