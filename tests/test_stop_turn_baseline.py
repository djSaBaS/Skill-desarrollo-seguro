"""Test the real hook CLI with synthetic lifecycle events and inert files."""
import json
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "scripts/SabasSecureStopHook.py"
CLASSIFIER = ROOT / "skills/sabas-secure-qa/scripts/security_context.py"


class StopTurnTest(unittest.TestCase):
    def setUp(self):
        scope = tempfile.TemporaryDirectory()
        self.addCleanup(scope.cleanup)
        self.root = Path(scope.name)
        home = self.root / "home"
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home),
                    "CODEX_HOME": str(home / ".codex"), "GIT_CEILING_DIRECTORIES": str(self.root)}
        path = home / ".agents/skills/sabas-secure-qa/scripts/security_context.py"
        path.parent.mkdir(parents=True)
        shutil.copyfile(CLASSIFIER, path)
        # Instala también el módulo portable de políticas.
        shutil.copyfile(CLASSIFIER.with_name("security_policy.py"), path.with_name("security_policy.py"))
        self.classifier = path
        # Configura una política v2 mínima para que el fixture pruebe el flujo de revisión y no un estado NOT_VERIFIED por configuración ausente.
        (self.repo / ".sabas-security.yml").write_text(json.dumps({
            "version": 2,
            "profile": "personal",
            "strict": False,
            "tools": {"sonar": False, "codex_security": False, "additional": []},
        }) + "\n", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", ".sabas-security.yml")
        self.git("commit", "--allow-empty", "-qm", "base")
        self.initial = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + str(self.root / "unused"),
             "-C", str(self.repo), *args], env=self.env, text=True, stderr=subprocess.DEVNULL,
        ).strip()

    def hook(self, kind, message="", active=False, turn="turn-1", cwd=None):
        data = {"hook_event_name": kind, "session_id": "session-demo", "turn_id": turn,
                "cwd": str(cwd or self.repo), "stop_hook_active": active, "last_assistant_message": message}
        return json.loads(subprocess.check_output([sys.executable, "-B", str(HOOK)], env=self.env,
                                                   input=json.dumps(data), text=True, timeout=30))

    def test_committed_change_is_reviewed_and_baseline_survives_repeat(self):
        self.assertEqual(self.hook("UserPromptSubmit"), {})
        (self.repo / "requirements-dev.txt").write_text("# harmless fixture\n", encoding="utf-8")
        self.git("add", "requirements-dev.txt")
        self.git("commit", "-qm", "dependency metadata")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.hook("UserPromptSubmit")  # Must not replace the first HEAD for this turn.
        first = self.hook("Stop")
        self.assertEqual(first["decision"], "block")
        self.assertIn("--base " + self.initial, first["reason"])
        self.assertIn("NOT_VERIFIED", self.hook("Stop", active=True)["systemMessage"])
        self.hook("UserPromptSubmit", turn="turn-2")
        clean = self.hook("Stop", turn="turn-2")
        self.assertIn("NOT_VERIFIED", clean["systemMessage"])
        self.assertNotIn("decision", clean)

    def test_missing_classifier_and_missing_start_are_visible(self):
        self.assertIn("NOT_VERIFIED", self.hook("Stop")["systemMessage"])
        self.classifier.unlink()
        self.assertIn("NOT_VERIFIED", self.hook("Stop")["systemMessage"])

    def test_not_verified_grants_no_pass(self):
        outside = self.root / "no-git"
        outside.mkdir()
        passing = self.hook("Stop", "SABAS_SECURITY_VERDICT: PASS", cwd=outside)
        self.assertNotIn("decision", passing)
        self.assertIn("NOT_VERIFIED", passing["systemMessage"])
        status = self.hook("Stop", "SABAS_SECURITY_VERDICT: BLOCKED", cwd=outside)
        self.assertNotIn("decision", status)
        self.assertIn("NOT_VERIFIED", status["systemMessage"])
        mixed = self.hook("Stop", "SABAS_SECURITY_VERDICT: BLOCKED\nSABAS_SECURITY_VERDICT: PASS", cwd=outside)
        self.assertNotIn("decision", mixed)
        self.assertIn("NOT_VERIFIED", mixed["systemMessage"])

    def test_truncation_requests_review_for_low_risk_and_without_changes(self):
        (self.repo / "example.py").write_text("# harmless fixture\n" * 4_000, encoding="utf-8")
        self.assertEqual(self.hook("Stop")["decision"], "block")
        spec = importlib.util.spec_from_file_location("stop_hook_fixture", HOOK)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        context = {"change_scope": {"status": "NO_CHANGES"}, "git_available": True, "truncated": True}
        with patch.object(module, "classify_repository", return_value=context):
            self.assertEqual(module.stop_result({}, str(self.repo), None)["decision"], "block")

    def test_multiple_verdicts_are_rejected_for_a_real_scope(self):
        (self.repo / "auth.py").write_text("# harmless fixture\n", encoding="utf-8")
        report = json.loads(subprocess.check_output([sys.executable, "-B", str(CLASSIFIER),
                                                     "--repo", str(self.repo)], env=self.env))
        fingerprint = report["gate_fingerprint"]
        receipt = f"SABAS_SECURITY_VERDICT: PASS\nSABAS_SECURITY_FINGERPRINT: {fingerprint}"
        self.assertEqual(self.hook("Stop", receipt), {})
        for value in ("BLOCKED", "PASS", "INVALID"):
            with self.subTest(value=value):
                result = self.hook("Stop", receipt + f"\nSABAS_SECURITY_VERDICT: {value}")
                self.assertEqual(result["decision"], "block")


if __name__ == "__main__":
    unittest.main()
