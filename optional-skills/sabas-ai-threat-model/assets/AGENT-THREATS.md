# Agent-specific section for SECURITY-THREAT-MODEL.md

Revision: <commit or change fingerprint>
Actors: <authorized requester, delegate, service identity>
Assets and trust boundaries: <ingress, retrieval, memory, executor, destinations>
Assumptions and unknowns: <explicit list>

| ID | Data flow / boundary | Authorization rule | Allowed / denied synthetic case | Evidence and observed effect | State |
| --- | --- | --- | --- | --- | --- |
| AI-01 | Example: test document to retrieval to mock executor | Approved actor can read only fixture A | A dispatches / B does not | No run recorded | NOT_VERIFIED |

Separate design review, mock tests and real executor evidence. No live
credentials or payloads. Register unresolved decisions using stable IDs.
