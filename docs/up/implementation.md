# Implementation · Find the owner of a change

[Application model](README.md) · [Analysis](analysis.md) · [Design](design.md) · [Deployment](deployment.md)

Start with a goal and follow the call path across a row. In reverse,
find the symbol or file, then follow the goal to its decision and tests.
The two processes share state. A web request that starts the updater
returns before provider work completes.

## Service requirements review

The first iteration of [issue #2](https://github.com/NadimGhaznavi/bmdynip/issues/2) adds the
[actor model](README.md#primary-actors) and [allocation rules](analysis.md#allocation-ownership).
The following gaps in the current operator implementation explain why
exposing the existing dashboard operations would be insufficient.

| Required result | Current implementation and gap |
|---|---|
| [Enforce authority on every path](architecture.md#service-boundary) | [ControlHandler.allow_write](../../bmdynip/server/__main__.py) checks browser origin and content type. It cannot establish allocation authority. Snapshot, lookup, change and schedule operations also need review. |
| [Recover a saved enrollment](UC-02.md#recover-an-enrollment) | [ManageHostnames.add](../../bmdynip/activity/ManageHostnames.py) releases the writer before launch and returns an ID and a launch result. There is no durable association with a caller's reference to recover after a lost response. |
| [Retire a lifetime](UC-02.md#bmops-retirement) | [DnsRecordDb.remove](../../bmdynip/interface/DnsRecordDb.py) deletes the [managed row](../../schema/bmdynip-schema-v1.sql). Its absence alone cannot establish who held it or whether a particular retirement succeeded. |
| [Report submission for one membership](UC-03.md#bmops-inspection) | [PublicIpDb](../../bmdynip/interface/PublicIpDb.py) can reuse an unfinished request by connection, hostname and address. `submitted` changes its status without recording a submission time. `applied` advances addresses and a shared timestamp after batch success. Neither identifies a successful submission time for M1 in a partial batch. |
| [Inspect retained history](UC-03.md#inspect-a-retired-allocation) | [UiDb.snapshot](../../bmdynip/interface/UiDb.py) reads site-wide records and recent requests. [ViewDnsStatus](../../bmdynip/activity/ViewDnsStatus.py) adds process messages and resolves a name by active ID. A caller needs evidence restricted to the authorized lifetime even after removal. |

For design, decide how to prove authority, what rights the operator has
over an allocated name, and how to treat existing records without an
allocation. Specify how to report an unknown launch result if the process
stops after a save and how to retain evidence across reassignment. Check
each choice against the [four acceptance scenarios](testing.md#bmops-acceptance)
and the existing [writer rule](architecture.md#one-name-through-four-interactions).

## Executable paths

| Goal and decision | Entry and coordination | Durable effect or observation |
|---|---|---|
| [UC-01](UC-01.md#design) · D-02, D-03, D-04 | [Module entry](../../bmdynip/__main__.py) → [run_update](../../bmdynip/app/main.py) → [UpdatePublicIp.run](../../bmdynip/activity/UpdatePublicIp.py) | [PublicIpService.current_address](../../bmdynip/interface/PublicIpService.py) → [PublicIpDb](../../bmdynip/interface/PublicIpDb.py) → [GoDaddyCli.replace](../../bmdynip/interface/GoDaddyCli.py). Only a complete batch advances the snapshot. |
| [UC-02](UC-02.md#design) · D-01, D-04 | [ui.js](../../bmdynip/server/static/ui.js) → [api.js](../../bmdynip/server/static/api.js) → [ControlHandler.api](../../bmdynip/server/__main__.py) → [ManageHostnames](../../bmdynip/activity/ManageHostnames.py) | [DnsRecordDb.add/remove](../../bmdynip/interface/DnsRecordDb.py) operates under [IpState.lock](../../bmdynip/interface/IpState.py). Only a successful add requests [RunnerProcess.start](../../bmdynip/interface/RunnerProcess.py). |
| [UC-03](UC-03.md#design) · D-03 | [loadSnapshot and checkDns](../../bmdynip/server/static/ui.js) → [ControlHandler.api](../../bmdynip/server/__main__.py) → [ViewDnsStatus](../../bmdynip/activity/ViewDnsStatus.py) | [UiDb.snapshot/dns_target](../../bmdynip/interface/UiDb.py) reads membership and WAN state. Merge [StatusMessages](../../bmdynip/interface/StatusMessages.py) for a snapshot or call [DnsLookup.check](../../bmdynip/interface/DnsLookup.py) for one target. |
| [UC-04](UC-04.md#design) · D-05 | [schedule.js](../../bmdynip/server/static/schedule.js) → [ControlHandler.schedule](../../bmdynip/server/__main__.py) → [RunnerSchedule.validate](../../bmdynip/interface/RunnerSchedule.py) | Native cron file or [ScheduleDb.update](../../bmdynip/container/interface/RuntimeDb.py). In shared mode [ScheduledRunner.tick](../../bmdynip/activity/ScheduledRunner.py) invokes `claim` and, if permitted, `RunnerProcess.start`. |
| [UC-07](UC-07.md#design) · D-06 | [Native startup](../../scripts/install.py) or [pod readinessProbe](../../deploy/k3s/shared.yaml) → [ControlHandler.api](../../bmdynip/server/__main__.py) | [UiDb.snapshot](../../bmdynip/interface/UiDb.py) reads live data. The probe returns availability and discards the snapshot. |

<details>
<summary>Components · Where web and runner meet</summary>

```json bmuml
{
  "type": "component",
  "title": "Components · Where web and runner meet",
  "components": [
    {"id": "ui","name": "Browser controls"},
    {"id": "web","name": "Web service","modelId": "http"},
    {"id": "runner","name": "Updater","modelId": "UC-01"},
    {"id": "db","name": "MariaDB interfaces","modelId": "status-read"},
    {"id": "cli","name": "GoDaddy CLI","modelId": "provider"}
  ],
  "relationships": [
    {"id": "ui-web","type": "dependency","source": "ui","target": "web","label": "HTTP"},
    {"id": "web-runner","type": "dependency","source": "web","target": "runner","label": "launch"},
    {"id": "web-db","type": "dependency","source": "web","target": "db","label": "read and edit"},
    {"id": "runner-db","type": "dependency","source": "runner","target": "db","label": "audit"},
    {"id": "runner-cli","type": "dependency","source": "runner","target": "cli","label": "replace"}
  ]
}
```

</details>

## Data and resource ownership

**Connection selection.** [open_database](../../bmdynip/app/database.py)
uses [DatabaseEnvironment](../../bmdynip/interface/DatabaseEnvironment.py)
and the [native manager](../../bmdynip/interface/DbMgr.py) or mounted
credentials and the [cluster manager](../../bmdynip/container/interface/DbMgr.py).
The runner closes its connection in `finally`. Web activities and schedule
operations close their own connections. A transaction can finish while the
runner still owns its connection and the local writer lock.

**Discovery.** [DiscoveryCoordinator.run](../../bmdynip/activity/DiscoveryCoordinator.py)
collects [route and neighbor data](../../bmdynip/activity/sources/NetworkSource.py)
and [host identity](../../bmdynip/activity/sources/HostSource.py) before
[DiscoveryDb.reconcile](../../bmdynip/interface/DiscoveryDb.py) writes
anything. [NamespaceDb](../../bmdynip/interface/NamespaceDb.py) allocates
shared identities. [TaggedValueDb](../../bmdynip/interface/TaggedValueDb.py)
locates existing roles. Missing gateway information uses the local machine
for the WAN client. Placeholder deployments are recorded as such. They
are not observations of router firmware or the upstream installation.

**Stored identities.** The [base schema](../../schema/bmdynip-schema-v1.sql)
and [entity declarations](../../bmdynip/entity/) describe related data.
The SQL adapters write tables directly. This map describes the local
implementation and makes no claim of full CWM conformance.

| Data | Entity and access path | Consequence |
|---|---|---|
| Membership | [DnsRecord](../../bmdynip/entity/DnsRecord.py), unique domain and label, generated ID | Removal erases the selection. Audit entries use a separate identity. |
| Ownership and tags | [ModelElement](../../bmdynip/entity/ModelElement.py), [Namespace](../../bmdynip/entity/Namespace.py), [Package](../../bmdynip/entity/Package.py), [TaggedValue](../../bmdynip/entity/TaggedValue.py) | One value per tag and element. The WAN role identifies the owner of observation and repair tags. |
| Discovered deployment | [Machine](../../bmdynip/entity/Machine.py), [SoftwareSystem](../../bmdynip/entity/SoftwareSystem.py), [Component](../../bmdynip/entity/Component.py), [DeployedComponent](../../bmdynip/entity/DeployedComponent.py) | Discovery reuses tagged identities across runs. A machine and the component deployed on it are distinct. |
| WAN connection | [DataManager](../../bmdynip/entity/DataManager.py), [DataProvider](../../bmdynip/entity/DataProvider.py), [ProviderConnection](../../bmdynip/entity/ProviderConnection.py) | The WAN client and upstream manager are the stored endpoints. The connection ID scopes `PublicIpDb`. |
| Per-name history | [ChangeRequest](../../bmdynip/entity/ChangeRequest.py), `ModelElementChangeRequest` and tags | Requests attach to the WAN connection. Name and address tags survive membership deletion. The live path calls `submitted`. The older `succeeded` operation marks a different terminal state. |
| Last batch and time rule | [IpState](../../bmdynip/interface/IpState.py) and [RunnerSchedule](../../bmdynip/interface/RunnerSchedule.py), or [RuntimeDb](../../bmdynip/container/interface/RuntimeDb.py) and [RunnerState](../../schema/container.sql) | Shared row 1 starts disabled. Snapshot, schedule and minute updates change separate columns. Locks and the process log remain local. |

## Configuration, presentation and packaging

- [DBMDynIP](../../bmdynip/constants/DBMDynIP.py) and [DDbMgr](../../bmdynip/constants/DDbMgr.py)
  supply paths, version, limits, endpoints and the pending marker.
  [Configuration](../../bmdynip/interface/Configuration.py) reads the
  [domain file](../../conf/bmdynip.json). The obsolete hostname list is ignored.
  [Network](../../bmdynip/interface/Network.py) resolves configured bindings.
- [Credentials](../../bmdynip/interface/Credentials.py) checks mounted secrets.
  [Native authentication](../../pages/root-authentication.md) belongs to
  the CLI environment. [DatabaseProvisioning](../../bmdynip/interface/DatabaseProvisioning.py)
  belongs to the [native lifecycle](lifecycle.md).
- The [web entry](../../bmdynip/server/__main__.py) serves the [page](../../bmdynip/server/static/index.html),
  [stylesheet](../../bmdynip/server/static/style.css), [background](../../bmdynip/server/static/ridge.png)
  and [logo](../../pages/images/bmdynip-logo.png). The server injects the application
  version. Distribution inputs are listed in [deployment](deployment.md#builds-and-placement).
- Public IPv4 requests use 10 s connect, 20 s request and 25 s process limits.
  Each provider command has a 60 s CLI and 65 s process limit. Resolver
  lookups have 3 s. The web launcher queues child waits on one worker with
  a 600 s wait timeout. This limit starts when the waiter runs. It does
  not bound a whole batch of arbitrary size.

## Integration order

1. Check [schema constraints](../../tests/test_schema.py), configuration and
   native/shared state independently. A shared row is needed before startup.
2. Join discovery, membership, audit and the provider substitute in the
   [runner fixture](../../tests/test_runner_integration.py). Interrupt a write.
3. Exercise the [API](../../tests/test_control_api.py), [scheduled launches](../../tests/test_scheduled_runner.py)
   and [readiness](../../tests/test_readiness.py). Check browser-visible
   responses with the [live UI fixture](../../tests/test_control_browser.py).
4. Check packaged inputs and replacement separately. See the [test model](testing.md)
   for the limits of local evidence and [release verification](release.md)
   for the release owner's decision.
