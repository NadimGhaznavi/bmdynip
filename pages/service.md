---
title: "BMDynIP service interface"
lang: en
locale: en-US
language_name: English
translation_key: bmdynip-service
---

[Documentation index]({{ site.baseurl }}{% link index.md %})

## Authentication and installation

Use one writer. Stop old web and runner instances before upgrading. Back up
the catalog, apply the additive DnsAllocation and DnsAttempt definitions
from schema/bmdynip-schema-v1.sql with DBA rights, and
preserve the existing records as operator-managed. Reapplying the schema
does not claim any name. Never run an old unauthenticated writer against
a catalog with service allocations.

Set BMDYNIP_ACCESS to a trusted, read-only directory containing service.json,
tls.crt (server chain), tls.key and http.keytab. Protect the private files
from other users. Supply the system Kerberos configuration and a writable
private replay cache. The shared pod uses the bmdynip-access Secret and
krb5.conf in that mount. Restart after policy or credential rotation.
The native web archive needs the system Python's python3-gssapi package.
Set up /etc/bmdynip/access before running the native installer and trust the
issuer in the system CA store. The probe uses the service hostname.

With access configured, all connections use HTTPS. Only GET and HEAD /ready
can run anonymously. A listener without configuration serves only the HTTP
readiness probe and rejects all controls. Invalid configured credentials
prevent startup. Readiness checks database reads, never DNS convergence.

Example service.json for the configured zone example.test

```json
{
  "service": "HTTP/dns.example.test@EXAMPLE.TEST",
  "operators": ["operator@EXAMPLE.TEST"],
  "grants": [{
    "principal": "bmops-dynip/ops.example.test@EXAMPLE.TEST",
    "application": "gallery", "environment": "dev",
    "hostname": "photos.example.test", "operations": ["start", "observe", "retire"]
  }]
}
```

Use [HTTP Negotiate](https://www.rfc-editor.org/rfc/rfc4559.html) with
Kerberos mutual authentication and no delegation. The client verifies TLS,
the exact service principal and the final Negotiate response token.
Use a dedicated client keytab. The application never receives that keytab.
Human operators can view the site and manage operator records and schedules.
Only the authorized service can retire a service membership. Service callers
cannot use operator endpoints. The written policy binds caller, application,
environment, hostname and action. Authorization precedes allocation lookup.

## Calls and recovery

POST application/json to /api/v1/allocations/start with a unique, durable
32-character lowercase hex allocation reference. Example with the dedicated
test identity already authenticated in an isolated ticket cache

```sh
base=https://dns.example.test:49700/api/v1/allocations
body='{"application":"gallery","environment":"dev","hostname":"photos.example.test","allocation":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}'
curl --negotiate -u : --max-time 10 --json "$body" "$base/start"
curl --negotiate -u : --max-time 10 --json "$body" "$base/observe"
```

Start returns HTTP 200 with allocation, membership (opaque 32-digit hex),
hostname, state (active or retired), createdAt, retiredAt and launch
(started, failed or unknown). Repeating the same start recovers the original
identity without a launch. An interrupted launch can remain unknown.
Use observe to reconcile an uncertain start. A saved membership is eligible
for later scheduled runs even after a launch failure.

Observe returns those fields plus observed, observedAt, submitted,
submittedAt, pending, history (latest 100 attempts, newest first) and dns.
Timestamps are UTC. A null submission means none succeeded for this lifetime.
A pending batch can coexist with a successful per-name submission. The live
dns object contains checkedAt, expectedAddress, dnsAddresses and status.
A retired name has null dns and retains its own history.

For retire, add the exact membership to the start body and POST to
/api/v1/allocations/retire. Repeating the same request confirms retirement.
The provider A record remains. A new allocation gets a new membership.

| Outcome | Next step |
| --- | --- |
| 400 invalid, 401 challenge, 403 denied | Correct the request or access. No mutation |
| 404 missing | No matching authorized lifetime. Reconcile the reference |
| 409 busy | After the writer finishes, repeat the same intent |
| 409 conflict | Stop and review ownership |
| 503 unavailable, timeout or lost reply | Preserve intent and inspect by reference before any retry |
