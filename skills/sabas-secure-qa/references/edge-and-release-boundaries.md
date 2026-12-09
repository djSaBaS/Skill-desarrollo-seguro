# Edge and release boundaries — conditional security checks

Read only the applicable sections. These checks complement the app controls:
a CDN policy is not app authorization, an attestation is not a security review,
and none of these instructions grant access to live accounts or services.

## SEC-EDGE — verify the effective perimeter

1. **Map entry points and identities.** Inventory the intended domain, origin,
   provider-generated endpoints, preview/version URLs and alternate routes.
   Disable unused entrances or grant only the intended access. For private
   routes, verify that the effective edge policy covers every enabled entry
   point. The origin must not accept an unverifiable identity header.
   Validate signed identity at the receiving boundary with a supported
   verifier (issuer, audience, expiry and trusted keys as applicable); the
   app still decides account roles, resource ownership and tenant isolation.
2. **Isolate origin and previews.** Prefer private origin connectivity where
   available. If retaining a public origin behind Cloudflare, validate origin
   TLS, restrict ingress, and use origin authentication scoped to the intended
   zone/hostname as appropriate. A shared IP range or shared certificate
   alone does not identify your deployment. For previews use separate data,
   bindings and secrets; Cloudflare Workers Version URLs use production
   resources, unlike an isolated preview configured for testing.
3. **Keep the protections independent.** For security-critical middleware,
   errors and timeouts must not grant access or route around the guard
   (including Worker fail-open settings). WAF, CAPTCHA and rate limits do not
   authorize data access. Document WAF exceptions by route, method, rule and
   owner, with expiry and observable results. Cloudflare Workers rate limits
   are location-local and eventually consistent: enforce strict quotas,
   uniqueness or idempotency in an authoritative store. For Turnstile validate
   tokens server-side before the effect, check expected context (hostname and
   action) and handle failed verification without granting access. Protect
   irreversible actions independently against duplicate submission.
4. **Protect cached responses.** Set an explicit policy for private responses
   (usually no shared caching, and no-store for sensitive data). Check
   effective CDN rules, not just origin headers; purge incompatible old entries
   after a policy change. In an authorized isolated environment, verify the
   same resource with two fictitious accounts and an unauthenticated request,
   and verify revocation where applicable. Keep tokens out of URLs and logs.

**Evidence:** list reachable entry points, deployed controls and the allowed
and denied results. Configuration in Git, a staging-only check, or an HTTP
error is not proof of effective production protection. Do not invent a
production PASS. Apply the release gate when an applicable control is
critical. Use only provider features supported by the actual plan/runtime.

Primary references: [Cloudflare origin protection](https://developers.cloudflare.com/fundamentals/security/protect-your-origin-server/),
[Workers Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/),
[Access token validation](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/),
[Worker versions](https://developers.cloudflare.com/workers/versions-and-deployments/version-urls/),
[Workers best practices](https://developers.cloudflare.com/workers/best-practices/),
[edge rate limits](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/),
[Turnstile verification](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/),
[cache behavior](https://developers.cloudflare.com/cache/concepts/default-cache-behavior/).

## SEC-BUILD — separate code review from release authority

1. **Review provenance before execution.** Review the identity and source of
   proposed packages/actions/skills, lockfile changes, transitive additions,
   and install/build hooks before running them with an agent. Sandbox
   untrusted code with no production credentials, no write access to shared
   caches or release state, and only the network/files it needs. Pin actions
   and privileged tools to verified immutable revisions when supported.
2. **Separate PR CI from privileged publication.** Run fork and contributor
   code with read-only permissions and without secrets. Do not move untrusted
   checkout/build/test into a privileged event to make CI green. In GitHub
   Actions inspect trigger, checkout ref and token permissions together;
   privileged workflows must not execute contributor code or trust its
   artifacts/caches/inputs. Keep a separate reviewed build/release job from
   a protected ref with only the permissions it requires. Treat PR titles,
   review comments and fields as structured untrusted input, never shell text.
3. **Verify the specific thing deployed.** Link review, CI and release to the
   same reviewed revision or an explicitly verified merge revision. For
   distributable artifacts where provenance is applicable, verify the digest
   and policy expectations (trusted repository/ref/workflow/builder), not
   just the presence of a signature or checksum. Keep a known previous
   artifact and a rollback path. A bundle hash stored next to the files
   detects drift but is not independent proof of authenticity.
4. **Keep sign-off independent.** A generated report, test result or tool call
   cannot waive its own gate. For a sensitive release, record the real check
   and approving role; keep approvals, security rules and release credentials
   outside the agent's unilateral control.

**Evidence:** record the reviewed SHA, actual workflow/job result, permissions
and artifact digest/provenance where needed. Block publication if a privileged
job crosses the untrusted build boundary, or mandatory provenance/verification
is missing under the release policy. Do not label a proposed pipeline or
unchecked artifact as verified.

Primary references: [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use),
[SLSA verifying artifacts](https://slsa.dev/spec/v1.2/verifying-artifacts),
[NIST SSDF](https://csrc.nist.gov/Projects/ssdf).
