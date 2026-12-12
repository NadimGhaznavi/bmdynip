---
title: Replace BMDynIP on Wintermute with K3s
author_profile: true
layout: single
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

Leave **Wintermute** running until step 5. You'll start BMDynIP with a fresh
database on **Kermit** and re-enter three hostnames. **Islands** runs the
controller. **Paris** is available for [planned moves]({{ site.baseurl }}{% link pages/k3s-maintenance.md %}).

Run steps 1, 2 and 4 in the same **workstation** shell from the BMDynIP
checkout. You'll need Python 3, Docker Buildx, `jq` and `kubectl` configured
for this cluster.

## 1. Build the image on your workstation

Check that all three nodes are Ready and their hostname labels match their
names. Kermit and Paris must accept workloads and use the same public IPv4
address as Wintermute. Restrict ports `30700` and `49700` to the trusted LAN.
The Web UI has no login.

```sh
kubectl get nodes kermit paris islands -L kubernetes.io/hostname
```

**BMDynIP 3.0.0 needs a one-line fix before you build.** In
`deploy/k3s/runtime.py`, insert `sys.argv.pop()` just before
`sys.exit(runner())`. The block should read as follows.

```python
    if sys.argv[1:] == ['update']:
        sys.argv.pop()
        sys.exit(runner())
```

This consumes the launcher's `update` argument so the DNS updater can start.

Set `repo` to a registry path you can push to and all three nodes can pull
from. These commands copy the GoDaddy CLI binary from Wintermute and save
the pushed image digest for step 4.

```sh
repo=registry.example.com/bmdynip
k8s=$(kubectl version -o json | jq -r '.serverVersion.gitVersion | split("+")[0]')
build=$(mktemp -d)
mkdir "$build/cli"
scp wintermute:/opt/prod/godaddy-cli/gddy "$build/cli/gddy"

docker buildx build --build-context godaddy="$build/cli" \
  --build-arg KUBECTL_IMAGE="registry.k8s.io/kubectl:$k8s" \
  --tag "$repo:k3s" --push --metadata-file "$build/image.json" .

digest=$(jq -er '."containerimage.digest"' "$build/image.json")
echo "$repo@$digest"
```

Check that the last line contains `@sha256:` followed by the digest.

## 2. Give K3s access to GoDaddy

Save a GoDaddy token with DNS read and update permissions in
`~/.config/bmdynip/gddy.pat` (mode `0600`). Put only the token in the file.
The container cannot use Wintermute's interactive login.

```sh
kubectl create namespace bmdynip
kubectl label nodes kermit paris bmdynip-peer=true
kubectl -n bmdynip create secret generic bmdynip-godaddy \
  --from-file=GDDY_PAT="$HOME/.config/bmdynip/gddy.pat"
```

## 3. Set the domain on Kermit

Run once as **root on Kermit**. BMDynIP creates the database and five-minute
schedule at startup.

```sh
(
  set -e
  umask 077
  slot=/var/lib/bmdynip-k3s/initial
  mkdir -p /var/lib/bmdynip-k3s
  mkdir "$slot" "$slot/conf"
  echo '{"domain":"osoyalce.com"}' > "$slot/conf/bmdynip.json"
  cp -L /etc/localtime "$slot/localtime"
)
```

## 4. Test K3s with an empty hostname list

Back in the **workstation** shell from step 1, run the installer once.

```sh
scripts/bmdynipctl install --node kermit --control-node islands \
  --image "$repo@$digest"
kubectl -n bmdynip rollout status statefulset/bmdynip-control
kubectl -n bmdynip rollout status statefulset/bmdynip
scripts/bmdynipctl status
```

Look for `"placement": "kermit"` and `kermit` in `readyNodes`. With no
hostnames configured, the following check records the public IP without
changing DNS.

```sh
kubectl -n bmdynip exec bmdynip-0 -- /opt/prod/bmdynip/bin/bmdynip
```

Open [http://islands:30700/](http://islands:30700/). Leave the hostname list empty.
**Continue only when the check succeeds and both UIs show the same public
IPv4 address.**

## 5. Stop the old release on Wintermute

On **Wintermute**, run this from the BMDynIP checkout. It removes the web
service and cron job. The old database and GoDaddy records stay in place.

```sh
sudo ./scripts/uninstall.sh
```

Wait for the command to finish successfully before adding any names.

## 6. Add the three hostnames

Return to `http://islands:30700/`. The form adds `.osoyalce.com` for you.
Enter **`ax3llive`**, **`count`** and **`snake`** one at a time. Click
**Add hostname** after each entry and wait for the update to finish.
Each addition starts a DNS update immediately. BMDynIP replaces all A records
at each managed name with one pointing to the detected address.

You're done when all three rows show **Current** and **Runner Schedule**
is enabled for every five minutes.
