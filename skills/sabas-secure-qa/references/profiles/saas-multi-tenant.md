# Multi-tenant SaaS profile v1

Load whenever a change can cross a tenant boundary. Define tenants,
membership, resource ownership, operator roles and legitimate cross-tenant
operations first. Model pooled and dedicated resources separately. A tenant
ID received in a request does not, by itself, prove membership.

| ID | Control | Acceptable evidence |
| --- | --- | --- |
| MT-01 | Establish tenant context from authenticated membership and propagate it through policy checks. | Tenant A and B fixtures each work for their members; a member of A cannot read or mutate B's resource. |
| MT-02 | Apply tenant scope consistently to lists, direct reads, search/indexes, counts, exports and downloads. | Fixture tests cover each touched surface, including pagination or totals and the absence of other-tenant contents or metadata. |
| MT-03 | Include tenant and permission context in cache keys and shared storage policy; invalidate access after revocation. | Cache warmed by A does not alter B's result; revoked test access stays denied after a cached or queued operation. |
| MT-04 | Keep tenant scope isolated through queues, workers, scheduled tasks, webhooks and retries. | Cross-tenant fixture jobs do not share context, and retries stay idempotent and within the original resource. |
| MT-05 | Separate support/operator powers, scope and audit explicit cross-tenant actions. Test per-tenant limits without harming other tenants. | Scoped support access is attributable and expires; a routine role and an unrelated tenant do not inherit it. |

Use synthetic tenants and separate accounts. For every denial, verify no
data or side effect escaped. If only a single tenant and no suitable
environment were tested, record the isolation control as `NOT_VERIFIED`.

Primary source: [AWS SaaS tenant isolation strategies](https://docs.aws.amazon.com/whitepapers/latest/saas-architecture-fundamentals/tenant-isolation.html).
