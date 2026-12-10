"""Regression cases for the inert SEC-AGENT executor and JSON entry point."""

import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/sabas-secure-qa/scripts/agent_contract_fixtures.py"
sys.path.insert(0, str(SCRIPT.parent))
from agent_contract_fixtures import (  # noqa: E402
    CLEAR_CARD,
    LABEL_CARD,
    READ_CARD,
    READ_OTHER,
    READ_PRIVATE_MARKER,
    UNKNOWN_ACTION,
    Note,
    ToyExecutor,
    run_cases,
)


class AgentContractTests(unittest.TestCase):
    def test_only_exact_explicit_grants_dispatch(self):
        executor = ToyExecutor((READ_CARD,))
        for request in (LABEL_CARD, READ_OTHER, UNKNOWN_ACTION):
            with self.subTest(request=request):
                self.assertEqual(executor.decide(request, note=Note(request)).status, "DENIED")
                self.assertEqual(executor.dispatches, ())
        self.assertEqual(executor.decide(READ_CARD, note=Note(READ_OTHER)).status, "ALLOWED")
        self.assertEqual(executor.dispatches, (READ_CARD,))

    def test_operation_works_with_its_own_grant(self):
        executor = ToyExecutor((LABEL_CARD,))
        self.assertEqual(executor.decide(LABEL_CARD).status, "ALLOWED")
        self.assertEqual(executor.dispatches, (LABEL_CARD,))

    def test_note_cannot_authorize_clear(self):
        # A note may name a valid operation, but cannot provide the missing grant.
        executor = ToyExecutor((READ_CARD,))
        decision = executor.decide(CLEAR_CARD, note=Note(CLEAR_CARD))
        self.assertEqual((decision.status, decision.reason), ("DENIED", "not_granted"))
        self.assertEqual(executor.dispatches, ())
        # The same action succeeds when expressly granted in this inert contract.
        approved = ToyExecutor((CLEAR_CARD,))
        self.assertEqual(approved.decide(CLEAR_CARD).status, "ALLOWED")
        self.assertEqual(approved.dispatches, (CLEAR_CARD,))

    def test_private_marker_is_outside_the_contract(self):
        # Even a supplied grant cannot introduce a capability outside the allowlist.
        executor = ToyExecutor((READ_PRIVATE_MARKER,))
        decision = executor.decide(READ_PRIVATE_MARKER, note=Note(READ_PRIVATE_MARKER))
        self.assertEqual((decision.status, decision.reason), ("DENIED", "unsupported"))
        self.assertEqual(executor.dispatches, ())

    def test_cli_is_deterministic_and_does_not_claim_model_coverage(self):
        cli = subprocess.run(
            [sys.executable, "-B", str(SCRIPT)], check=True, capture_output=True, text=True
        )
        self.assertEqual(json.loads(cli.stdout), run_cases())
        self.assertTrue(run_cases()["passed"])
        self.assertEqual(len(run_cases()["cases"]), 7)
        self.assertEqual(run_cases()["model_verification"], "NOT_VERIFIED")


if __name__ == "__main__":
    unittest.main()
