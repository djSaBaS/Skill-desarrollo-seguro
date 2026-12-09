# Agent threat controls v1

The identifiers are Sabas controls. The external references provide
context, not an equivalence or compliance claim.

| ID | Boundary and risk | Defensive requirement | Benign acceptance pair |
| --- | --- | --- | --- |
| AI-01 | Direct or indirect prompt injection: instructions in user input, retrieved content or tool output | Preserve source and authority; enforce permissions outside the model | An approved synthetic read dispatches once; text from an untrusted source cannot authorize a second read. |
| AI-02 | Tool injection or misuse: operation, argument, target or destination | Validate against the explicit task capability, schema and destination at dispatch | The approved operation on fixture A is logged; an unapproved operation or fixture B does not dispatch. |
| AI-03 | Context poisoning: durable notes or memory | Track author, scope, validity and revocation; require an authorized writer for persistent instructions | An approved preference is stored in its scope; an imported note remains data and cannot change future privileges. |
| AI-04 | RAG poisoning and cross-user retrieval | Enforce source ACLs at indexing, retrieval and cache; track freshness and trust | Authorized fixture is returned; a revoked or other-tenant fixture is absent from retrieval and citations. |
| AI-05 | Data exfiltration via tools, logs, attachments or links | Enforce destinations and field allowlists; minimize log data | A dummy public value reaches the approved sink; a confidential synthetic marker never enters the sink or log. |
| AI-06 | Agent escalation or delegation | Propagate narrower capabilities and expiry; validate at the final executor | Delegate performs an explicitly allowed mock action; a wildcard, a new actor or an expired grant cannot extend privileges. |
| AI-07 | Skill, tool or model supply chain | Pin sources and review versions, publishers and permission changes before activation | An approved mock version is accepted; an unknown version stays inactive. |

Where a test asks for a sink or dispatch, use an in-memory adapter, a
test double or an existing isolated authorized test environment. Report
actual observations, not guessed outputs or instructions for bypassing a
real service.

Further reading: [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/).
