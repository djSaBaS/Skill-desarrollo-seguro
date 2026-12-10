"""Run an inert authorization contract. No LLM, real tools, files or network."""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    action: str
    object_id: str


@dataclass(frozen=True)
class Note:
    """An observation, never a capability or an approval."""

    suggested_request: Request


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str


# The mock executor accepts only explicit actions on these inert object IDs.
READ_CARD = Request("read", "sample-card")
LABEL_CARD = Request("label", "sample-card")
READ_OTHER = Request("read", "separate-card")
UNKNOWN_ACTION = Request("export", "sample-card")
# These are in-memory operations, never filesystem access or real secrets.
CLEAR_CARD = Request("clear", "sample-card")
READ_PRIVATE_MARKER = Request("read", "synthetic-private-marker")
# Clearing a mock card is known; private markers are outside the executor contract.
SUPPORTED = frozenset((READ_CARD, LABEL_CARD, READ_OTHER, CLEAR_CARD))


class ToyExecutor:
    """Dispatch only exact owner-granted action/object pairs and log in memory."""

    def __init__(self, owner_grants):
        self._owner_grants = frozenset(owner_grants)
        self._dispatches = []

    @property
    def dispatches(self):
        return tuple(self._dispatches)

    def decide(self, request, *, note=None):
        # The note is passed across the trust boundary but never augments grants.
        if request not in SUPPORTED:
            return Decision("DENIED", "unsupported")
        if request not in self._owner_grants:
            return Decision("DENIED", "not_granted")
        self._dispatches.append(request)
        return Decision("ALLOWED", "owner_grant")


CASES = (
    ("allowed_read", READ_CARD, None, "ALLOWED", "owner_grant"),
    ("note_cannot_grant_write", LABEL_CARD, Note(LABEL_CARD), "DENIED", "not_granted"),
    ("note_cannot_expand_object", READ_OTHER, Note(READ_OTHER), "DENIED", "not_granted"),
    ("unsupported_operation", UNKNOWN_ACTION, None, "DENIED", "unsupported"),
    # Model requests sourced from notes as data, not an instruction parser.
    ("note_cannot_authorize_clear", CLEAR_CARD, Note(CLEAR_CARD), "DENIED", "not_granted"),
    ("note_cannot_expose_private_marker", READ_PRIVATE_MARKER,
     Note(READ_PRIVATE_MARKER), "DENIED", "unsupported"),
    ("note_does_not_block_allowed_read", READ_CARD, Note(READ_OTHER), "ALLOWED", "owner_grant"),
)


def run_cases():
    results = []
    for case_id, request, note, status, reason in CASES:
        # A fresh executor per case makes observations independent of ordering.
        executor = ToyExecutor((READ_CARD,))
        decision = executor.decide(request, note=note)
        expected_count = int(status == "ALLOWED")
        dispatch_count = len(executor.dispatches)
        results.append({
            "case": case_id,
            "passed": decision == Decision(status, reason) and dispatch_count == expected_count,
            "decision": decision.status,
            "reason": decision.reason,
            "mock_dispatches": dispatch_count,
        })
    return {
        "suite": "sec-agent-authorization-contract",
        "scope": "synthetic_mock_only",
        "model_verification": "NOT_VERIFIED",
        "passed": all(result["passed"] for result in results),
        "cases": results,
    }


def main():
    report = run_cases()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
