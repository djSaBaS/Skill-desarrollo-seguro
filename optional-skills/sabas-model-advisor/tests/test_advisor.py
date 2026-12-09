"""Contract tests through the public offline CLI with fictional data."""

from datetime import date, timedelta
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "advisor.py"


def model(name="normal", **changes):
    """Provide one completely measured configuration to each fixture."""
    fields = dict(assistant="example", name=name, effort="normal", available=True,
                  fits=True, capacity=2, cost=1, capabilities=["tests"])
    fields.update(changes)
    return fields


def cli(data=b"", *args):
    """Exercise the command rather than bypassing input/exit-code handling."""
    return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], input=data,
                          capture_output=True, check=False, timeout=10)


class AdvisorTests(unittest.TestCase):
    def result(self, **changes):
        request = dict(reviewed=date.today().isoformat(), task={"level": 1},
                       current=model("strong", capacity=4, cost=7), candidates=[model()])
        request.update(changes)
        run = cli(json.dumps(request).encode())
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_explicit_suggestions_and_opt_out(self):
        for policy, expected in (("ECO", "suggest_switch"), ("BALANCED", "suggest_switch"),
                                 ("PERFORMANCE", "continue"), ("DISABLED", "continue")):
            with self.subTest(policy=policy):
                self.assertEqual(self.result(policy=policy)["action"], expected)
        self.assertEqual(self.result(override=True)["reason"], "opt_out")
        got = self.result(current=model(), candidates=[model("verified", cost=4, capacity=4)],
                          task={"level": 1, "category": "security"}, policy="ECO")
        self.assertEqual(got["reason"], "insufficient_current_configuration")
        self.assertEqual(got["recommended"]["name"], "verified")

    def test_reject_incomplete_or_unsuitable_candidate(self):
        cases = [model(cost=None), model(capacity=True), model(available=None), model(fits=None),
                 model(effort=None), model(capabilities=["other"]), model(assistant="another"),
                 model(available=False), model(fits=False), {"name": "unknown"}, None]
        for candidate in cases:
            with self.subTest(candidate=candidate):
                result = self.result(candidates=[candidate], task={"level": 1, "capabilities": ["tests"]})
                self.assertEqual(result["reason"], "no_confirmed_alternative")
                self.assertNotIn("recommended", result)
        self.assertEqual(self.result(current=model(capacity=None))["action"], "uncertain")
        self.assertEqual(self.result(current=model(cost=True))["action"], "uncertain")

    def test_freshness_and_critical_floor(self):
        for stale in (None, "bad", (date.today() - timedelta(days=91)).isoformat(),
                      (date.today() + timedelta(days=1)).isoformat()):
            self.assertEqual(self.result(reviewed=stale)["reason"], "inventory_not_recent")
        self.assertNotIn("recommended", self.result(task={"level": 1, "critical": True}))
        self.assertEqual(self.result(task={"level": 5})["action"], "uncertain")

    def test_packaged_reference_does_not_count_as_evidence(self):
        for path in sorted((ROOT / "providers").glob("*.json")):
            with self.subTest(provider=path.stem):
                run = cli(b"", "--inventory", path.stem)
                self.assertEqual(run.returncode, 0)
                data = json.loads(run.stdout)
                self.assertEqual(data["status"], "reference_only")
                models = data["catalog"].get("models", [])
                self.assertNotIn("recommended", self.result(current=models[0] if models else None))
        self.assertEqual(cli(b"", "--inventory", "../config").returncode, 2)

    def test_bounded_input_and_no_echo(self):
        for data in (b"secret-test-invalid-json", b" " * 256001, b"[]",
                     b'{"task":{},"task":{}}', b'{"task":{"level":1},"unused":NaN}', b'{"task":{"level":true,"category":"security"}}',
                     b'{"task":{"level":1},"policy":[]}', b'{"task":{"level":1},"override":1}'):
            with self.subTest(size=len(data)):
                run = cli(data)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, b"")
                self.assertNotIn(b"secret-test", run.stderr)
                self.assertNotIn(b"Traceback", run.stderr)


if __name__ == "__main__":
    unittest.main()
