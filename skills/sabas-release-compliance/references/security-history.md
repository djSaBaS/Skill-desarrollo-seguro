# Security debt and evidence history

Start from [SECURITY-DEBT.md](../assets/SECURITY-DEBT.md). Keep the
[history](../assets/SECURITY_HISTORY.json) and
[machine-readable debt](../assets/SECURITY_DEBT.json) under the access
policy of the project. The samples are fictional. Use opaque IDs rather
than secrets, personal data or URLs containing tokens.

At each release, append a dated snapshot tied to the exact commit and
control catalog version. Never count future or missing evidence as verified.
PASS, FAIL and NOT_APPLICABLE require an evidence reference; the reviewer
still has to check the underlying evidence. Record unresolved blockers
separately. Do not copy a previous PASS to a new commit without review.

```bash
python scripts/security_history.py --history SECURITY_HISTORY.json \
  --debt SECURITY_DEBT.json --as-of YYYY-MM-DD
```

Run from the installed Release Compliance skill directory, or use explicit
paths. Output is local JSON to stdout; the command never mutates records.
A debt row in state `exception` needs `approval_ref`, `accepted_on` and
`expires_on`; an exception on a blocker is rejected. State `closed`
needs `closure_evidence`. Approval references must come from an authorized
owner; the helper cannot authenticate them.

Only identical scope, catalog, control IDs, applicability and blocking
classification produce a coverage delta. The numerator is PASS plus FAIL with evidence; NOT_VERIFIED
is not covered. The summary is not a score and never authorizes release.
