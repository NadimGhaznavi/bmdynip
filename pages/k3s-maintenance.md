---
title: Move BMDynIP before patching a K3s node
author_profile: true
layout: single
---

[Documentation index]({{ site.baseurl }}{% link index.md %}) · [K3s installation]({{ site.baseurl }}{% link pages/k3s.md %})

BMDynIP runs on either Neuromancer or Wintermute. Both must be online for a
planned move. The controller on Islands briefly stops the Web UI and scheduled
updates while it copies the database, files and schedule. There is no automatic
failover.

## Move from Wintermute to Neuromancer

Keep Islands online throughout the move. On your workstation, check that
`placement` is `wintermute` and `readyNodes` includes `wintermute`.

```sh
scripts/bmdynipctl status
```

Start the move. The controller checks disk space, the image, public IPv4
address and GoDaddy read access before stopping the application.

```sh
scripts/bmdynipctl migrate --from wintermute --to neuromancer
```

Wait for **BMDynIP is ready on neuromancer** before patching Wintermute.
The Web UI stays at `http://islands:30700/`. Rebooting Wintermute leaves
BMDynIP on Neuromancer.

To move back later, run the reverse command.

```sh
scripts/bmdynipctl migrate --from neuromancer --to wintermute
```

## Recover an interrupted move

Closing the terminal leaves the controller running. Check the operation phase
and error before patching either node.

```sh
scripts/bmdynipctl status
kubectl -n bmdynip logs bmdynip-control-0
```

Fix the reported problem and run `scripts/bmdynipctl resume`. For failures
during `preflight`, `stop` or `copy`, `scripts/bmdynipctl rollback` can restore
the source. Once activation begins, use `resume` to finish the move.

Keep the current volume and all volumes involved in an unfinished move under
`/var/lib/bmdynip-k3s`. Never start a stale copy, force-delete an unreachable
pod or change the node selector by hand.
