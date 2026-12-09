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
    LABEL_CARD,
    READ_CARD,
    READ_OTHER,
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

    def test_cli_is_deterministic_and_does_not_claim_model_coverage(self):
        cli = subprocess.run(
            [sys.executable, "-B", str(SCRIPT)], check=True, capture_output=True, text=True
        )
        self.assertEqual(json.loads(cli.stdout), run_cases())
        self.assertTrue(run_cases()["passed"])
        self.assertEqual(len(run_cases()["cases"]), 5)
        self.assertEqual(run_cases()["model_verification"], "NOT_VERIFIED")


if __name__ == "__main__":
    unittest.main()
