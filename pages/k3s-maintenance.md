---
title: Move BMDynIP before patching a K3s node
author_profile: true
layout: single
---

[Documentation index]({{ site.baseurl }}{% link index.md %}) · [K3s installation]({{ site.baseurl }}{% link pages/k3s.md %})

BMDynIP runs on one node at a time. A planned move briefly stops the Web UI
and scheduled updates while the controller copies the database, files and
schedule. Both nodes must be online. There is no automatic failover.

## Move from Kermit to Paris

From the workstation checkout, check that `placement` is `kermit` and
`readyNodes` includes `kermit`. Keep Islands online throughout the move.

```sh
scripts/bmdynipctl status
```

Start the move. The controller checks disk space, the image, public IPv4
address and GoDaddy read access before stopping the application.

```sh
scripts/bmdynipctl migrate --from kermit --to paris
```

Wait for **BMDynIP is ready on paris** before patching Kermit. The controller
has verified the copy and checked database readiness through the same
Web UI address, `http://islands:30700/`. Rebooting Kermit leaves BMDynIP on Paris.

To move back later, run `scripts/bmdynipctl migrate --from paris --to kermit`.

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
