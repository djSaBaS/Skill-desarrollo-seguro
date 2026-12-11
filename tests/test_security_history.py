"""Contract checks for release evidence comparison and non-waivable blockers."""
import copy
from datetime import date
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/sabas-release-compliance/scripts/security_history.py"
SPEC = importlib.util.spec_from_file_location("security_history", SCRIPT)
HISTORY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HISTORY)
TODAY = date(2026, 12, 9)


class HistoryTest(unittest.TestCase):
    def setUp(self):
        self.row = {
            "commit": "a" * 40, "date": "2026-12-01", "scope": "app", "catalog": "v1",
            "controls": [{"id": "SEC-01", "state": "NOT_VERIFIED", "blocking": True}],
        }
        self.exception = {
            "id": "SD-001", "owner": "team", "evidence": "note-1", "blocking": False,
            "state": "exception", "approval_ref": "approved-1", "accepted_on": "2026-12-02",
            "expires_on": "2026-12-09", "scope": "app", "reason": "Synthetic review", "severity": "medium",
        }

    def run_report(self, entries=None, debt=None):
        return HISTORY.build(entries if entries is not None else [self.row], debt or [], TODAY)

    def test_hard_blocker_and_expiry_are_visible(self):
        result = self.run_report(debt=[self.exception])
        self.assertEqual(result["snapshots"][0]["blocking_unresolved"], ["SEC-01"])
        self.assertEqual(result["debt"]["expired_exceptions"], ["SD-001"])
        self.assertEqual(result["debt"]["active_exceptions"], [])
        self.assertEqual(result["release_approval"], "NOT_GRANTED")
        self.exception["blocking"] = True
        with self.assertRaises(ValueError):
            self.run_report(debt=[self.exception])

    def test_exception_requires_metadata_and_a_bounded_duration(self):
        for field in ("scope", "reason", "severity", "owner", "accepted_on", "expires_on"):
            with self.subTest(field=field):
                entry = {key: value for key, value in self.exception.items() if key != field}
                with self.assertRaises(ValueError):
                    self.run_report(debt=[entry])
        for invalid in ({"reason": " "}, {"severity": "unknown"}, {"expires_on": "2027-03-03"}):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    self.run_report(debt=[self.exception | invalid])
        boundary = self.exception | {"expires_on": "2027-03-02"}
        self.assertEqual(self.run_report(debt=[boundary])["debt"]["active_exceptions"], ["SD-001"])

    def test_only_equivalent_reviews_have_delta(self):
        after = copy.deepcopy(self.row)
        after.update(commit="b" * 40, date="2026-12-08")
        after["controls"][0].update(state="FAIL", evidence="test-1")
        result = self.run_report([self.row, after])["snapshots"][1]
        self.assertEqual(result["verified_delta"], 1)
        self.assertEqual(result["blocking_unresolved"], ["SEC-01"])
        after["controls"][0].update(state="NOT_APPLICABLE")
        self.assertNotIn("verified_delta", self.run_report([self.row, after])["snapshots"][1])

    def test_missing_evidence_and_unreliable_history_fail(self):
        with self.assertRaises(ValueError):
            self.run_report([self.row, self.row])
        self.row["controls"][0]["state"] = "PASS"
        with self.assertRaises(ValueError):
            self.run_report()


if __name__ == "__main__":
    unittest.main()
