"""Static classification regressions using Git repositories with inert text only."""

import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/sabas-secure-qa/scripts/security_context.py"


def load_classifier(script: Path):
    # Load the classifier under test, never any of the fixture files.
    spec = importlib.util.spec_from_file_location("scope_classifier", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(repo: Path, *args: str) -> str:
    # Disable installation hooks; the temporary repos never have any remotes.
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=" + str(repo / "unused-hooks"), "-C", str(repo), *args],
        stderr=subprocess.DEVNULL, text=True,
    ).strip()


def init(repo: Path) -> str:
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Sabas fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")
    git(repo, "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "base")
    return git(repo, "rev-parse", "HEAD")


def observe(classifier) -> dict:
    # Comment text contains the individual lexical signals, not executable samples.
    dynamic_marker = "<?php\n// Lexical marker: eval(\n"
    input_marker = "<?php\n// Lexical marker: $_GET\n"
    results = {}
    with tempfile.TemporaryDirectory(prefix="sabas-context-cases-") as directory:
        root = Path(directory)
        for key in ("committed", "no_git", "claude", "gemini", "dependencies", "template", "php_input"):
            repo = root / key
            repo.mkdir()
            base = init(repo) if key != "no_git" else None
            name, content = {
                "committed": ("example.php", dynamic_marker),
                "no_git": ("example.php", dynamic_marker),
                "claude": ("CLAUDE.md", "Use concise comments.\n"),
                "gemini": ("GEMINI.md", "Use concise comments.\n"),
                "dependencies": ("requirements-dev.txt", "# development dependencies\n"),
                "template": ("example.phtml", dynamic_marker),
                "php_input": ("example.php", input_marker),
            }[key]
            (repo / name).write_text(content, encoding="utf-8")
            if key == "committed":
                git(repo, "add", "--", name)
                git(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "example")
                results["committed_with_base"] = classifier.build_context(repo, base=base)
                results["invalid_base"] = classifier.build_context(repo, base="missing-approved-base")
            results[key] = classifier.build_context(repo)
    return results


class ContextCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = observe(load_classifier(SCRIPT))

    def test_committed_code_needs_an_explicit_base(self):
        clean = self.results["committed"]
        self.assertEqual(clean["change_scope"]["status"], "NO_CHANGES")
        self.assertIsNone(clean["risk"]["risk"])
        self.assertIsNone(clean["gate_fingerprint"])
        self.assertEqual(self.results["committed_with_base"]["risk"]["risk"], "R4")
        self.assertEqual(self.results["invalid_base"]["change_scope"]["status"], "NOT_VERIFIED")
        self.assertIsNone(self.results["invalid_base"]["gate_fingerprint"])

    def test_missing_git_scope_is_not_verified(self):
        data = self.results["no_git"]
        self.assertEqual(data["change_scope"]["status"], "NOT_VERIFIED")
        self.assertEqual(data["risk"]["risk"], "R3")
        self.assertIsNone(data["gate_fingerprint"])

    def test_claude_and_gemini_are_instructions(self):
        for key in ("claude", "gemini"):
            with self.subTest(key=key):
                self.assertEqual(self.results[key]["risk"]["risk"], "R3")

    def test_requirements_dev_is_dependency_metadata(self):
        self.assertEqual(self.results["dependencies"]["risk"]["risk"], "R2")

    def test_new_php_template_is_read_for_signals(self):
        data = self.results["template"]
        self.assertEqual(data["risk"]["risk"], "R4")
        self.assertIn("critical pattern added in diff: code_execution", data["risk"]["reasons"])

    def test_request_input_is_a_signal_not_a_confirmed_vulnerability(self):
        data = self.results["php_input"]
        self.assertEqual(data["risk"]["risk"], "R3")
        self.assertIn("high-risk content pattern added in diff: php_request_input", data["risk"]["reasons"])


class ControlDeletionCases(unittest.TestCase):
    """Keep the text inert while exercising all Git layers."""

    def test_removed_controls_in_every_git_layer(self):
        classifier = load_classifier(SCRIPT)
        with tempfile.TemporaryDirectory(prefix="sabas-removed-") as directory:
            repo = Path(directory)
            init(repo)
            markers = ("current_user_can", "check_admin_referer", "wp_verify_nonce",
                       "password_verify", "password_hash", "verify_csrf",
                       "$_SESSION", "authorize", "require_owner", "require_tenant",
                       "require_authentication", "authorization_middleware")
            for index, marker in enumerate(markers):
                (repo / f"control{index}.php").write_text(f"// {marker}(synthetic_marker)\n", encoding="utf-8")
            git(repo, "add", "--", ".")
            git(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "controls")
            base = git(repo, "rev-parse", "HEAD")
            for index in range(len(markers)):
                (repo / f"control{index}.php").write_text("// retired\n", encoding="utf-8")
            for layer in ("worktree", "staged", "committed"):
                with self.subTest(layer=layer):
                    if layer != "worktree":
                        git(repo, "add", "--", ".")
                    if layer == "committed":
                        git(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "retired")
                    data = classifier.build_context(repo, base=base if layer == "committed" else None)
                    self.assertIn(data["risk"]["risk"], {"R3", "R4"})
                    signals = data["risk"]["signals"]
                    self.assertEqual({s["file"] for s in signals if s.get("change") == "removed"},
                                     {f"control{i}.php" for i in range(len(markers))})
                    self.assertNotIn("synthetic_marker", json.dumps(data))

    def test_distinguishes_added_and_modified_controls(self):
        classifier = load_classifier(SCRIPT)
        with tempfile.TemporaryDirectory(prefix="sabas-modified-") as directory:
            repo = Path(directory)
            init(repo)
            target = repo / "page.php"
            target.write_text("// current_user_can(previous)\n", encoding="utf-8")
            git(repo, "add", "--", ".")
            git(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "control")
            target.write_text("// current_user_can(current)\n// password_verify(fixture)\n", encoding="utf-8")
            signals = classifier.build_context(repo)["risk"]["signals"]
            self.assertIn(("current_user_can", "modified"), {(s["pattern"], s.get("change")) for s in signals})
            self.assertIn(("password_verify", "added"), {(s["pattern"], s.get("change")) for s in signals})


class ExecutableSurfaceCases(unittest.TestCase):
    """Cover missing routing markers without executing fixture code."""

    def test_explicit_calls_and_public_wp_ajax(self):
        classifier = load_classifier(SCRIPT)
        markers = ("os.system(", "subprocess.run(", "cp.exec(", "cp.execSync(",
                   "eval(", "Function(", "new Function(")
        for marker in markers:
            with self.subTest(marker=marker):
                self.assertEqual(classifier.classify_risk(["example.js"], "// " + marker)["risk"], "R4")
        self.assertEqual(classifier.classify_risk(["example.js"], "// function(")["risk"], "R1")
        self.assertEqual(classifier.classify_risk(["example.php"], "// wp_ajax_nopriv_example")["risk"], "R3")

    def test_untracked_executable_and_build_configuration_content(self):
        classifier = load_classifier(SCRIPT)
        with tempfile.TemporaryDirectory(prefix="sabas-build-inputs-") as directory:
            repo = Path(directory)
            init(repo)
            names = [f"example.{suffix}" for suffix in ("mjs", "cjs", "c", "cpp", "h", "hpp", "ino")]
            names += ["CMakeLists.txt", "Makefile", "meson.build", "build.ninja"]
            for name in names:
                (repo / name).write_text("# marker only: eval(\n", encoding="utf-8")
            _, evidence, *_ = classifier.collect_changes(repo, b"")
            self.assertEqual({item.path for item in evidence if "eval(" in item.added}, set(names))
            self.assertEqual(classifier.classify_risk(["CMakeLists.txt"], "")["risk"], "R1")
            self.assertIn("cmake", classifier.detect_stack(repo))

    def test_tracked_build_artifacts_and_ignored_dependencies(self):
        classifier = load_classifier(SCRIPT)
        with tempfile.TemporaryDirectory(prefix="sabas-build-tracked-") as directory:
            repo = Path(directory)
            init(repo)
            for name in ("build", "dist", "vendor", "node_modules"):
                (repo / name).mkdir()
                (repo / name / "example.js").write_text("// marker only: eval(\n", encoding="utf-8")
            self.assertEqual(classifier.build_context(repo)["risk"]["risk"], "R0")
            git(repo, "add", "--", "build/example.js", "dist/example.js")
            self.assertEqual(classifier.build_context(repo)["risk"]["risk"], "R4")
            self.assertEqual(classifier.classify_risk(["vendor/example.js", "node_modules/example.js"], "")["risk"], "R0")


class ReviewModeCases(unittest.TestCase):
    """Keep critical routing independent from an explicit release request."""

    def test_release_is_explicit_and_does_not_change_risk(self):
        classifier = load_classifier(SCRIPT)
        ordinary = classifier.classify_risk(["config/.env.production"], "")
        self.assertEqual((ordinary["risk"], ordinary["mode"]), ("R4", "DEEP"))
        for path, risk in (("config/.env.production", "R4"), ("guide.md", "R0")):
            explicit = classifier.classify_risk([path], "", release=True)
            self.assertEqual((explicit["risk"], explicit["mode"]), (risk, "RELEASE"))


class SignalCases(unittest.TestCase):
    """Distinguish common UI and language syntax from security surfaces."""

    def test_benign_content_and_documentation_in_mixed_change(self):
        classifier = load_classifier(SCRIPT)
        paths = ["page.jsx", "sample.py", "README.md", "docs/payment.md", "vendor/example.js"]
        snippets = ['<div role="button" textWrap="balance" />', "import math", "// eval(", "// eval(", "// eval("]
        changes = [classifier.FileDiff(path, text, "") for path, text in zip(paths, snippets)]
        result = classifier.classify_risk(paths, "\n".join(snippets), changes=changes)
        self.assertEqual(result["risk"], "R1")
        self.assertEqual(result["signals"], [])

    def test_content_and_path_signals_keep_provenance(self):
        classifier = load_classifier(SCRIPT)
        markers = {
            "importData(": "files", "export_records(": "files", "grant_role(": "authorization",
            "require_access(": "authorization", "invoice_total": "financial", "graphql(": "api_surface",
            "webhook(": "external_effects", "trusted_proxy": "rate_limiting",
        }
        for marker, pattern in markers.items():
            with self.subTest(marker=marker):
                result = classifier.classify_risk(["example.js"], "// " + marker)
                self.assertIn({"origin": "content", "pattern": pattern, "file": "example.js", "change": "added"},
                              result["signals"])
        result = classifier.classify_risk(["api/routes.js"], "")
        self.assertIn({"origin": "path", "pattern": "api_surface", "file": "api/routes.js"}, result["signals"])


class TruncationCases(unittest.TestCase):
    """Keep limited evidence distinguishable from a fully inspected scope."""

    def test_untracked_limits_omit_evidence_without_raising_risk(self):
        classifier = load_classifier(SCRIPT)
        with tempfile.TemporaryDirectory(prefix="sabas-content-limit-") as directory:
            repo = Path(directory)
            init(repo)
            # The lexical marker is inert and deliberately outside both read windows.
            (repo / "a.py").write_text("#" * 50_001 + "\n# eval(\n", encoding="utf-8")
            (repo / "b.py").write_text("#" * 200_001 + "\n# eval(\n", encoding="utf-8")
            report = classifier.build_context(repo)
            self.assertTrue(report["truncated"])
            self.assertIn("untracked_read_limit", report["truncation_reason"])
            self.assertIn("untracked_size_limit", report["truncation_reason"])
            self.assertEqual(report["risk"]["risk"], "R1")

    def test_aggregate_diff_limit_covers_both_sides(self):
        classifier = load_classifier(SCRIPT)
        with tempfile.TemporaryDirectory(prefix="sabas-diff-limit-") as directory:
            repo = Path(directory)
            init(repo)
            target = repo / "page.php"
            target.write_text("#" * 145_000 + "\n# current_user_can(fixture)\n", encoding="utf-8")
            git(repo, "add", "--", ".")
            git(repo, "-c", "commit.gpgsign=false", "commit", "-qm", "before")
            target.write_text("#" * 125_000 + "\n", encoding="utf-8")
            report = classifier.build_context(repo)
            self.assertTrue(report["truncated"])
            self.assertIn("diff_content_limit", report["truncation_reason"])
            self.assertEqual(report["risk"]["risk"], "R1")

    def test_binary_diff_does_not_claim_text_coverage(self):
        classifier = load_classifier(SCRIPT)
        with tempfile.TemporaryDirectory(prefix="sabas-binary-") as directory:
            repo = Path(directory)
            init(repo)
            (repo / "data.py").write_bytes(b"fixture\0only")
            git(repo, "add", "--", ".")
            report = classifier.build_context(repo)
            self.assertTrue(report["truncated"])
            self.assertIn("non_text_diff", report["truncation_reason"])


if __name__ == "__main__":
    # Optional observation mode compares revisions with the exact same fixtures.
    parser = argparse.ArgumentParser()
    parser.add_argument("--observe", type=Path)
    args = parser.parse_args()
    if args.observe:
        report = observe(load_classifier(args.observe))
        print(json.dumps({k: {"scope": v["change_scope"]["status"], "risk": v["risk"]["risk"],
                              "fingerprint": bool(v["gate_fingerprint"])} for k, v in report.items()},
                         sort_keys=True))
    else:
        unittest.main()
