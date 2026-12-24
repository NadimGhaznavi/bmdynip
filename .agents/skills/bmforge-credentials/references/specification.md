---
title: Application Credentials
lang: en
locale: en-US
language_name: English
component_id: "bmforge.credentials"
spec_version: "0.2.0"
spec_status: "draft"
translation_key: bmforge-component-credentials
---

**Every new project declares its credential requirements.** An empty declaration
needs no network service. An authorized operator provisions credentials using
Kerberos and FreeIPA Vault. The application reads only the delivered files.
Neither startup nor ordinary removal needs a Vault connection.

## Manifest and ownership

Bootstrap creates `credentials.json` and the project-owned scripts from
`components/templates/credentials/`. Keep the manifest with the source
checkout so credentials can be retired even after the installed copy is gone.
Use the same project, realm, cluster context and resource owner on repeat runs.
Use a separate manifest and unique vault names for each environment and role.
If a project ships both distributions, keep each deployment's credential
inventory separate. Never decommission credentials still in use.
Never give a client the server's manifest or a provisioner keytab.

```json
{
  "project": "example",
  "credentials": {
    "database": {
      "type": "mariadb", "vault": "example-prod-db",
      "name": "example", "host": "db.lab.osoyalce.com",
      "account_hosts": ["192.0.2.4", "198.51.100.0/255.255.255.0"],
      "namespace": "example-prod"
    },
    "signing": {"type": "secret", "vault": "example-prod-signing"},
    "token": {"type": "external", "vault": "example-prod-token"}
  }
}
```

Use unique lowercase keys. Never put values, inline passwords, arbitrary
commands or administrator credentials in the manifest. The installer rejects
duplicate keys, repeated vaults, conflicting database logins and unknown fields.

| Type | Provisioning | Confirmed revocation |
| --- | --- | --- |
| `secret` | Generate a random 256-bit application secret once and reuse its vault | Remove delivery and dedicated vault |
| `mariadb` | Generate or reuse a password and create or validate every dedicated source account | Drop all verified logins after schema cleanup, then remove delivery and vault |
| `external` | Retrieve a pre-staged issuer-owned secret such as an API token, certificate, SSH key, registry credential or service keytab | Remove only the application's delivery. The issuer owns revocation and the source vault |

An application-owned principal, certificate or token requires an explicit
issuer operation and verification in the consuming project. Do not classify
it as external merely to skip that work. Destroying a copy cannot invalidate
an issued credential. Never remove shared accounts, CA keys, registry
publisher credentials, the DBA's login or the Kerberos identity used to provision.

## Dedicated MariaDB accounts

Use `db.lab.osoyalce.com:3306` for the lab cluster. The `host` field is the
server DNS name. `account_hosts` is the nonempty list of authorized client
sources **as seen by MariaDB**, including any address translation. The
example uses documentation addresses. Choose the narrowest approved sources
for the deployment. Use exact IPv4 addresses or aligned IPv4 networks with
dotted netmasks. Reject wildcards, unrestricted networks, duplicates and
overlapping sources. List order has no effect on ownership.

Use one declaration, one dedicated username and one Vault password for the
whole set. Create each `'name'@'source'` with
[`REQUIRE SSL`](https://mariadb.com/docs/server/reference/sql-statements/account-management-sql-statements/create-user).
Before any change, inspect all rows for the username. Refuse unexpected
sources, foreign password verifiers, different authentication plugins or a
different TLS policy. Require every login for rotation. Provision missing
owned logins with the same password. Revoke each verified login before
removing the delivery and Vault entry. A partial failure stops the operation.

The source set is part of the ownership declaration. A change to the set
or adoption from an earlier pin requires an explicit owner review of
existing Vault, delivery and resource identities before provisioning.
Never rewrite markers or adopt unverified accounts automatically.

## Provisioning and delivery

Use an enrolled Linux provisioner with an existing ticket in the intended
realm and an operational Key Recovery Authority. Use one standard vault per
secret in FreeIPA's shared container. Restrict vault access to the responsible
provisioner. Standard vault members can archive as well as retrieve.
Use a vault-specific ownership description bound to the project, key and
declaration. Refuse an unrelated vault, unexpected type or empty secret.
Review [FreeIPA vault types and permissions](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/working_with_vaults_in_identity_management/vaults-in-idm)
before authorizing access.

- Native provisioning as root writes `/etc/<project>/credentials/<key>/value`.
  An unprivileged owner uses `~/.config/bmcredentials/<project>/<key>/value`.
  Use private directories (0700) and atomic files (0600). Provide the
  service with only its own file through the service manager or run as
  the intended credential owner. Keep all copies outside managed data trees.
- A `namespace` selects a dedicated Kubernetes Secret named `<project>-<key>`
  with one field, `value`. Verify the target context and namespace, restrict
  RBAC and enable K3s encryption at rest. Mount it read-only in just the
  consuming container. Keep workload deployment and restart separate.
- Use `--dba-file /absolute/path/to/client.cnf` for login management.
  The operator owns this mode 0600 file. Under `[client]` set the DBA
  login and one unquoted `ssl-ca=/absolute/path/to/ca.pem` line. Require
  TCP port 3306, `--ssl`, `--tls-version=TLSv1.3`, the explicit CA and
  `--ssl-verify-server-cert` for every operation, including previews.
  Follow the [DB transport contract]({{ site.baseurl }}{% link pages/component-db-server.md %}).
  Dedicated logins use MariaDB's `mysql_native_password` format. The
  application resource helper owns schema creation, grants and removal.
- Keep all values out of arguments, logs, images, build contexts, diagnostics,
  CMDB and version control. CMDB may inventory non-secret ownership and
  expiry metadata. Never import BMForge at runtime.

## Operator commands

Run from the source checkout. Supply the DBA option for affected accounts.

```sh
scripts/credentials.sh status
scripts/credentials.sh provision --check --dba-file /private/client.cnf
scripts/credentials.sh provision --dba-file /private/client.cnf
scripts/credentials.sh verify
scripts/credentials.sh rotate --key signing --check
scripts/credentials.sh revoke --key signing --check
```

`status` reports presence and delivery consistency. `verify` fails on missing
or mismatched deliveries. Test effective application access separately through
its readiness check. Provision creates only missing resources and reconciles
delivery. Upgrade verifies without rotation. Rotate and revoke require a
single key and explicit project-name confirmation. Use `--check` to preview
without confirmation or writes. Revoke only after stopping consumers and
removing dependent grants. Reissue external credentials with their issuer.

For [native installations]({{ site.baseurl }}{% link pages/component-installation.md %})
use `scripts/uninstall.sh`. For [containers]({{ site.baseurl }}{% link pages/component-containerization.md %})
use `scripts/deprovision-container.sh`. Both retain credentials by default.
Preview permanent retirement with `--decommission --check` on the selected
command. For dedicated database accounts supply the private DBA file.
Explicit decommission preflights ownership, requests confirmation, removes owned
resources and revokes credentials last. Missing owned resources are already
removed. Keep the original manifest until this succeeds. These systems have
no shared transaction. On failure stop, inspect the vault, login and delivery
independently and reconcile the failed step before retrying. Never rotate
automatically to cover an access failure.

For a MariaDB rotation, Vault temporarily holds both candidates until the
last login change succeeds. If interrupted, run `provision --key database --check`
with the DBA option, then provision that key. If all logins still use the
old password, retain it. If any login uses the new password, finish updating
the others before storing and delivering the new password alone. Refuse
recovery if any account is missing or matches neither candidate. Never run
competing operations on the same credentials.

## Approved runtime modules

Python 3.10+ on Linux with `argparse`, `base64`, `hashlib`, `ipaddress`, `json`, `os`,
`pathlib`, `re`, `secrets`, `subprocess`, `sys` and `tempfile`. Use POSIX sh
and dirname. Require `ipa`, `mariadb` and `kubectl` only for operations using
the corresponding system. Keep the literal `bmforge.credentials` 0.2.0
marker in the project helper. No daemon, runtime vault client or Python
package installation is required.

## Acceptance checks

1. Bootstrap the baseline skills offline. Verify the pin, manifest and
   executable wrapper. Check an empty manifest without any lab tools.
2. Provision twice. Verify identical vault contents and account, private
   delivery, targeted rotation and redacted failures. Refuse ownership
   mismatches and unsafe paths before mutation.
3. Preview both removal modes and reject missing or wrong confirmation.
   Remove resources while Vault is unavailable. Reuse the same login.
   Decommission after removal and repeat safely. Preserve external sources.
4. In an authorized disposable realm and namespace, verify real authentication,
   least-privilege service access, mounted delivery and revocation at each
   issuer. Report CLI fixture results separately from those live checks.
5. Exercise two sources with one password. Verify TLS 1.3, server identity,
   rejection of plaintext and undeclared clients, source validation, identical
   password rotation and interrupted rotation before and after the first
   change. Reject a foreign or insecure second login before mutation.
   Interrupt revocation and verify the delivery and vault survive until all
   logins are removed.
