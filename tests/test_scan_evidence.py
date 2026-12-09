"""Synthetic defensive receipts: no scanners, secrets or network required."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/sabas-secure-qa/scripts/scan_evidence.py"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.repo = folder / "repo"
        self.repo.mkdir()
        self.report = folder / "report.json"
        self.git("init", "-q")
        (self.repo / "example.py").write_text("answer = 42\n", encoding="utf-8")
        self.git("add", "example.py")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture")
        self.commit = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def scan(self, tool, payload=None, code=0, commit=None, extra=()):
        command = [sys.executable, "-B", str(SCRIPT), "--repo", str(self.repo), "--tool", tool,
                   "--version", "2.0.1", "--commit", commit or self.commit,
                   "--scope", "selected-paths", "--path", "example.py", "--exit-code", str(code)]
        if payload is not None:
            self.report.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
            command.extend(["--report", str(self.report)])
        result = subprocess.run([*command, *extra], check=False, capture_output=True, text=True, timeout=30)
        return result.returncode, json.loads(result.stdout)

    def test_findings_preserved_without_echoing_report_data(self):
        code, result = self.scan("gitleaks", [{"Secret": "fixture-not-a-real-secret"}], 1)
        self.assertEqual((code, result["state"], result["finding_count"]), (1, "FINDINGS_REPORTED", 1))
        self.assertEqual(result["commit"], self.commit)
        self.assertEqual(result["declared_scope"]["count"], 1)
        self.assertRegex(result["report_sha256"], r"^[0-9a-f]{64}$")
        self.assertNotIn("fixture-not-a-real-secret", json.dumps(result))
        self.assertNotIn("example.py", json.dumps(result))

    def test_missing_coverage_and_errors_are_not_success(self):
        records = [
            self.scan("gitleaks"), self.scan("gitleaks", []), self.scan("gitleaks", [], 1),
            self.scan("gitleaks", [], 7), self.scan("semgrep", {"results": [], "errors": [{"message": "fixture"}], "paths": {"scanned": ["example.py"]}}),
            self.scan("semgrep", {"results": [], "errors": [], "paths": {"scanned": []}}),
            self.scan("semgrep", '{"results": [], "results": []}'),
            self.scan("trivy-config", {"SchemaVersion": 2, "ArtifactType": "filesystem", "Results": []}),
        ]
        for code, result in records:
            self.assertEqual(code, 2)
            self.assertIn(result["state"], ("EXECUTION_ERROR", "NOT_VERIFIED"))

    def test_receipt_digest_and_worktree_mismatch(self):
        self.assertEqual(self.scan("gitleaks", [], extra=("--report-sha256", "0" * 64))[1]["reason"], "report_digest_mismatch")
        self.assertEqual(self.scan("gitleaks", [], commit="0" * 40)[1]["reason"], "commit_or_worktree_mismatch")
        (self.repo / "example.py").write_text("changed = True\n", encoding="utf-8")
        self.assertEqual(self.scan("gitleaks", [])[1]["reason"], "commit_or_worktree_mismatch")

    def test_known_tools_and_scope(self):
        code, result = self.scan("bandit", {"results": [], "errors": [], "metrics": {"_totals": {"loc": 1}}})
        self.assertEqual((code, result["state"], result["coverage_unit"]), (0, "NO_FINDINGS_REPORTED", "lines_of_code"))
        report = {"SchemaVersion": 2, "ArtifactType": "filesystem", "Results": [{"Target": "example.py", "Class": "config", "Misconfigurations": [{"Status": "FAIL"}]}]}
        self.assertEqual(self.scan("trivy-config", report)[1]["finding_count"], 1)
        self.assertEqual(self.scan("gitleaks", [], extra=("--path", "../outside"))[0], 2)

    def test_trivy_counts_only_failed_checks_and_marks_exceptions(self):
        # Minimized from Trivy 0.77.0 Dockerfile output, with and without pass rows.
        row = {"Target": "Dockerfile", "Class": "config", "MisconfSummary": {"Successes": 27, "Failures": 0}}
        report = {"SchemaVersion": 2, "ArtifactType": "filesystem", "Results": [row]}
        for tool in ("trivy-fs", "trivy-config"):
            for details in ([], [{"Status": "PASS"}] * 27):
                row["Misconfigurations"] = details
                code, result = self.scan(tool, report)
                self.assertEqual((code, result["finding_count"], result["reported_coverage"]), (0, 0, 1))
        row["Misconfigurations"] = [{"Status": "EXCEPTION"}]
        row["MisconfSummary"]["Exceptions"] = 1
        self.assertEqual(self.scan("trivy-config", report)[1]["reason"], "scanner_reported_exceptions")
        row["MisconfSummary"]["Failures"] = 1  # Summary still shows a failure when details are filtered.
        code, result = self.scan("trivy-config", report)
        self.assertEqual((code, result["finding_count"], result["exception_count"]), (1, 1, 1))
        row["Misconfigurations"] = [{"Status": "UNKNOWN"}]
        self.assertEqual(self.scan("trivy-config", report)[0], 2)

    def test_trivy_config_row_without_checks_is_not_verified(self):
        row = {"Target": "Dockerfile", "Class": "config", "MisconfSummary": {"Successes": 0}}
        report = {"SchemaVersion": 2, "ArtifactType": "filesystem", "Results": [row]}
        self.assertEqual(self.scan("trivy-config", report)[1]["reason"], "no_scan_coverage_reported")


if __name__ == "__main__":
    unittest.main()
