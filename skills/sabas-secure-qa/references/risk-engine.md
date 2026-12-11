# Risk engine R0–R4

Classify the security risk of the *change*, not the size of the diff.

## R0 — No executable impact

Examples:

- documentation only;
- spelling/content without templating or HTML execution implications;
- formatting-only changes.

Default mode: no security gate or `FAST` if uncertainty exists.

## R1 — Low

Examples:

- CSS/layout;
- non-sensitive presentation logic;
- isolated internal helper without user input, auth, persistence or network effects.

Default mode: `FAST`.

## R2 — Moderate

Examples:

- ordinary forms and CRUD;
- validation changes;
- new UI behavior connected to backend persistence;
- normal database reads/writes;
- new library/dependency without privileged capability;
- non-sensitive API endpoints.

Default mode: `STANDARD`.

## R3 — High

Escalate when any of these are touched:

- login/logout/session/password reset/MFA;
- roles, permissions, ownership or tenant isolation;
- admin actions;
- direct SQL/query construction or migrations affecting security invariants;
- upload/download/import/export;
- webhooks or external requests derived from user input;
- email/SMS actions with user-controlled headers/recipients/content;
- REST/AJAX endpoints that mutate data;
- JWT/OAuth/OIDC/SAML;
- CORS/CSRF/security headers/cookies;
- IP/account rate limiting, abuse protection, reverse-proxy identity and throttling;
- per-user row filtering, data ownership, RLS policies and tenant scoping;
- inactivity timeout, absolute session lifetime, refresh-token rotation or revocation;
- deserialization, dynamic includes or template execution;
- `.github/workflows`, deployment credentials or CI permissions;
- routing, origin access, reverse proxy, CDN headers/caching or edge deployment configuration, including changes with no executable-code extension;
- agent instructions, tool grants, hooks or connections capable of influencing execution or exposing data;
- sensitive personal/business data.

Default mode: `DEEP`.

## R4 — Maximum criticality

Escalate when any of these apply:

- payments, balances, credits or financial state;
- privilege elevation or super-admin controls;
- cryptographic key generation/storage/verification;
- secret management or credential rotation;
- exposure of a production `.env`, deployment-time secret provisioning or credential leakage into client/build artifacts;
- multi-tenant isolation changes;
- command/shell/process execution influenced by input;
- unsafe deserialization or code evaluation paths;
- public upload leading to executable/content delivery risk;
- broad auth middleware/router changes affecting many endpoints;
- security tooling/CI gate disabled or weakened;
- change exposes high-volume or highly sensitive data.

Default mode: `DEEP` with strict controls on the affected surface. Use
`security_context.py --release --base <approved-base>` only on an explicit
release or launch-validation request. RELEASE mode leaves the observed risk
level unchanged. A missing or empty scope still needs explicit evidence.

## Scoring tie-breaker

The JSON classifier reports `truncated` and `truncation_reason` when Git supplies binary evidence, an untracked source cannot be read safely in full, or the content budget is exhausted. Untracked sources have a 50,000-byte read window and files above 200,000 bytes are omitted. The aggregate 200,000-byte budget covers additions and removals. The observed risk stays independent of coverage. Review the omitted scope before claiming completion. The fingerprint identifies the change.

`risk.signals` lists the source (`path` or `content`), pattern and file without including the matched text. Content signals also identify the operation. Ordinary documentation and vendored dependencies are excluded from both signal sources.

When several signals exist, prefer the highest level. Never average a critical signal down.

Use impact questions:

1. Can an unauthenticated actor reach it?
2. Can one normal user affect another user or tenant?
3. Can it change privileges or security settings?
4. Can it read/export sensitive data?
5. Can it cause irreversible/external effects?
6. Can it execute code/commands or access filesystem/network destinations?
7. Does failure propagate across many routes/users?
8. Does the change weaken a defense rather than add functionality?

Two or more strong "yes" answers normally justify at least R3.

## Risk signals are not findings

The deterministic classifier provides a minimum review depth. A scoped
signal such as `agent_surface` routes to SEC-AGENT; determine actual
impact from the authorization boundary and observed evidence before
labeling a finding. Do not copy scanner severity or silently waive an
applicable gate.

Operational text or code in `prompts/`, `agents/`, `skills/` and
`connectors/` is reviewed at R3 or above. Ordinary documentation and
test fixtures do not get that floor merely because of a directory name;
explicit instruction or tool configuration names still do. This
convention is not an inventory of everything a runtime actually loads.
