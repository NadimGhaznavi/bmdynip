---
title: "K3s pilot with node-local MariaDB"
lang: en
locale: en-US
language_name: English
translation_key: bmdynip-k3s
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

Install BMDynIP **once** for both K3s agents. Start with a fresh database
on Wintermute, add the three hostnames, then use `bmdynipctl` to move the
app and its data to Neuromancer. Only one copy runs at a time.

Kermit, Paris and Islands run FreeIPA and the K3s servers. This guide uses
Islands for the migration controller.

## 1. Build the image on your workstation

From the BMDynIP checkout, use a shell with Docker Buildx, Python 3, `jq`
and `kubectl`. Keep this shell open for steps 2, 4 and 6.

Set `repo` to a registry path you can push to and all three nodes can pull from.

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

## 2. Prepare both agents from your workstation

Save the GoDaddy token alone in `~/.config/bmdynip/gddy.pat` with mode
`0600`. It needs DNS read and update access.

```sh
kubectl create namespace bmdynip
kubectl label nodes wintermute neuromancer bmdynip-peer=true
kubectl -n bmdynip create secret generic bmdynip-godaddy \
  --from-file=GDDY_PAT="$HOME/.config/bmdynip/gddy.pat"
```

## 3. Uninstall the old release on Wintermute

As **root on Wintermute**, run these commands from the BMDynIP checkout.
Back up any legacy data you need first. [Uninstalling]({{ site.baseurl }}{% link pages/uninstall.md %})
removes the native installation, its local database and its credential files.
GoDaddy DNS records remain intact.

```sh
(
  set -e
  ./scripts/uninstall.sh
  umask 077
  slot=/var/lib/bmdynip-k3s/initial
  mkdir -p /var/lib/bmdynip-k3s
  mkdir "$slot" "$slot/conf"
  echo '{"domain":"osoyalce.com"}' > "$slot/conf/bmdynip.json"
  cp -L /etc/localtime "$slot/localtime"
)
```

## 4. Start BMDynIP on Wintermute

Run this on your **workstation**. It starts a migration helper on each
agent and the app on Wintermute.

```sh
scripts/bmdynipctl install --node wintermute --control-node islands \
  --image "$repo@$digest"
kubectl -n bmdynip rollout status daemonset/bmdynip-slot
kubectl -n bmdynip rollout status statefulset/bmdynip-control
kubectl -n bmdynip rollout status statefulset/bmdynip
scripts/bmdynipctl status
```

Check that `placement` is `wintermute` and `readyNodes` includes `wintermute`.

## 5. Add the three hostnames

These steps describe the historical pilot. The current build requires
[authenticated service configuration]({{ site.baseurl }}{% link pages/service.md %}).
The original pilot manifest provides only readiness with this build.

Enter each label and click **Add hostname**. The UI appends `.osoyalce.com`
and starts a DNS update immediately. Let each update finish before adding
the next name.

- `ax3llive`
- `count`
- `snake`

After adding the third hostname, check the activity log for
**Saved submitted update state for 3 hostname(s)**. Then wait until all
three rows show **Current**.

## 6. Move BMDynIP to Neuromancer

From your **workstation**, run the move. The Web UI pauses briefly while
the controller stops the app on Wintermute, copies its data and starts it
on Neuromancer.

```sh
scripts/bmdynipctl migrate --from wintermute --to neuromancer
scripts/bmdynipctl status
```

Check that `placement` is `neuromancer` and `readyNodes` includes
`neuromancer`. Refresh [http://islands:30700/](http://islands:30700/).
All three hostnames should still show **Current**.

[Move back to Wintermute for planned maintenance]({{ site.baseurl }}{% link pages/k3s-maintenance.md %}).
