# Security gates

## Blocking by default

The following block `PASS` when introduced or directly affected by the current change:

- Confirmed/high-confidence Critical.
- Confirmed/high-confidence High.
- Real credential/token/private key/secret committed or printed unsafely.
- Missing server-side authentication/authorization for a sensitive operation.
- Cross-user/cross-tenant access not explicitly intended.
- SQL/command/code injection with reachable untrusted input.
- Unrestricted executable upload or path traversal enabling sensitive file access.
- Security regression tests failing.
- Existing relevant tests failing because of the change.

After two consecutive unsuccessful attempts to resolve the same blocker,
report `BLOCKED` with the affected control, the two attempts and observed
results, and the unresolved prerequisite or failure.

## Five control-family gates

Use `five-security-controls.md` and the same evidence standards as the
general security gate. When the applicable surface was introduced or directly
modified, a confirmed/high-confidence High/Critical violation blocks PASS:

- **SEC-ENV / SEC-PROD:** actual secret committed, copied into client/build,
  exposed via the web, logged, present in a public path or insecure production
  default; suspected exposure requires safe rotation/remediation.
- **SEC-RATE:** reachable high-impact authentication/OTP/reset endpoint lacks
  effective abuse protection, or a spoofable proxy header bypasses the budget
  with demonstrable security impact; document risk and avoid arbitrary
  blanket limits for low-risk endpoints.
- **SEC-ROW:** client-only filtering, missing owner/tenant predicates or
  cross-user/cross-tenant access on a protected operation.
- **SEC-SESS:** missing effective server-side expiration or revocation on a
  security-sensitive session, or access remains possible after logout or
  credential revocation where the policy requires it.

The other subchecks are context-dependent: absence of a particular optional
feature is not automatically Critical/High. Do not claim PASS based solely on
static wording, a scanner's green status or a fingerprint.

## Untrusted-input and generated-code gates

Apply [SEC-FILE, SEC-AUTH and SEC-GEN](untrusted-input-and-generated-code.md)
to the changed boundaries. Block an affected change if data can become
executable/configuration, unverified input grants identity or privilege,
or a required security assertion/gate is bypassed. For release-critical
changes, missing evidence of effective upload isolation, login or session
controls blocks closure until the required verification exists.

## Edge and release pipeline gates

Apply [SEC-EDGE and SEC-BUILD](edge-and-release-boundaries.md) where applicable.
Block an affected release when a required access boundary or private-cache
isolation lacks effective evidence, untrusted PR code can reach release
permissions/secrets, or a required artifact cannot be bound to the reviewed
source and approved builder. Document the unverified control instead of
substituting an origin header, a passing linter, or a package checksum.

## Release-only expansion

For `RELEASE`, also block when:

- a reachable/relevant Critical/High vulnerable dependency remains;
- CI/deployment change grants materially excessive token/workflow permissions;
- required lockfile or reproducible dependency state is broken without justification;
- the project handles secrets but obvious secrets scanning is absent and cannot be compensated by another verified check;
- auth/permission behavior cannot be meaningfully verified and the release depends on the changed behavior;
- a known High/Critical accepted risk has expired.
- an applicable SEC-ENV/SEC-PROD/SEC-RATE/SEC-ROW/SEC-SESS release-critical control lacks adequate verified evidence.

## Risk acceptance

Look for `SECURITY-RISK-ACCEPTANCE.md` or the file configured in `.sabas-security.yml`.

A valid acceptance includes:

- stable ID;
- finding and severity;
- exact scope;
- rationale;
- compensating control if any;
- accountable owner and authorized approval reference;
- acceptance and expiration dates, up to 90 days apart.

Rules:

- Never invent acceptance on the user's behalf.
- An acceptance never waives a blocker.
- An expired acceptance is inactive. The Release Compliance history helper
  still reports it in `expired_exceptions`.
- A period beyond 90 days requires a new explicit review before renewal.
- Broad statements like "known issue" are not sufficient.
- A scanner suppression without a traceable reason is not a valid acceptance.

## NOT_VERIFIED semantics

`NOT_VERIFIED` is not a failure by itself for normal development when another strong control covers the same risk, but it prevents claiming that specific check passed.

For release-critical auth/authorization or destructive external effects, missing verification may itself justify `BLOCKED` until evidence is available.

## Pre-existing findings

For ordinary change review:

- report pre-existing Critical/High findings clearly;
- block if the change makes them reachable, worsens them or relies on the vulnerable component;
- do not silently expand a tiny task into an unlimited legacy remediation project.

For `RELEASE`:

- unresolved reachable/relevant pre-existing Critical/High findings are blockers.
