"""Test the real hook CLI with synthetic lifecycle events and inert files."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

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
        self.classifier = path
        self.git("init", "-q")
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
        self.assertEqual(self.hook("Stop", turn="turn-2"), {})

    def test_missing_classifier_and_missing_start_are_visible(self):
        self.assertIn("NOT_VERIFIED", self.hook("Stop")["systemMessage"])
        self.classifier.unlink()
        self.assertIn("NOT_VERIFIED", self.hook("Stop")["systemMessage"])

    def test_not_verified_grants_no_pass(self):
        outside = self.root / "no-git"
        outside.mkdir()
        self.assertEqual(self.hook("Stop", "SABAS_SECURITY_VERDICT: PASS", cwd=outside)["decision"], "block")
        status = self.hook("Stop", "SABAS_SECURITY_VERDICT: BLOCKED", cwd=outside)
        self.assertNotIn("decision", status)
        self.assertIn("NOT_VERIFIED", status["systemMessage"])
        mixed = self.hook("Stop", "SABAS_SECURITY_VERDICT: BLOCKED\nSABAS_SECURITY_VERDICT: PASS", cwd=outside)
        self.assertEqual(mixed["decision"], "block")


if __name__ == "__main__":
    unittest.main()
