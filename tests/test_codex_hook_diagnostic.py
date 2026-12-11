"""Prueba el diagnóstico mediante un app-server sintético, sin modelo ni red."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Carga el script con su nombre de archivo distribuido.
SCRIPT = Path(__file__).resolve().parents[1] / "scripts/Diagnose-CodexHooks.py"
SPEC = importlib.util.spec_from_file_location("diagnose_codex_hooks", SCRIPT)
diagnostic = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(diagnostic)


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        # Prepara un perfil ficticio y un runtime idéntico al bundle.
        self.temp = tempfile.TemporaryDirectory()
        # Usa la ruta física que devolverá os.getcwd() al proceso hijo.
        self.root = Path(self.temp.name).resolve()
        self.home = self.root / "profile"
        self.cwd = self.root / "repository"
        self.cwd.mkdir()
        (self.home / "hooks").mkdir(parents=True)
        self.runtime = self.home / "hooks/sabas_secure_stop.py"
        self.expected = self.root / "bundle.py"
        self.expected.write_bytes(b"fixture")
        self.runtime.write_bytes(b"fixture")
        self.entries = [
            {
                "eventName": event, "handlerType": "command",
                "sourcePath": str(self.home / "hooks.json"),
                "command": "python sabas_secure_stop.py",
                "enabled": True, "trustStatus": "trusted",
            }
            for event in diagnostic.EVENTS
        ]
        self.response = {"data": [{
            "cwd": str(self.cwd), "hooks": self.entries, "warnings": [], "errors": [],
        }]}

    def tearDown(self):
        self.temp.cleanup()

    def report(self):
        return diagnostic.summarize(self.response, self.home, self.cwd, self.expected)

    def test_trust_does_not_claim_native_execution(self):
        report = self.report()
        self.assertEqual(report["discovery_and_trust"], "PASS")
        self.assertEqual(report["native_execution"], "NOT_VERIFIED")
        self.assertEqual(report["client_warning_display"], "NOT_VERIFIED")
        self.assertNotIn(str(self.home), json.dumps(report))

    def test_untrusted_or_modified_and_disabled(self):
        self.entries[0]["trustStatus"] = "modified"
        self.entries[1]["enabled"] = False
        report = self.report()
        self.assertEqual(report["discovery_and_trust"], "NOT_VERIFIED")
        self.assertEqual(report["events"]["userPromptSubmit"]["trust"], "modified")
        self.assertFalse(report["events"]["stop"]["enabled"])

    def test_foreign_source_or_duplicate_not_credited(self):
        self.entries[0]["sourcePath"] = str(self.root / "other.json")
        self.entries.append(dict(self.entries[1]))
        report = self.report()
        self.assertEqual(report["events"]["userPromptSubmit"]["count"], 0)
        self.assertEqual(report["events"]["stop"]["count"], 2)
        self.assertEqual(report["discovery_and_trust"], "NOT_VERIFIED")

    def test_runtime_mismatch_not_credited(self):
        self.runtime.write_bytes(b"changed")
        self.assertFalse(self.report()["runtime_matches_bundle"])
        self.assertEqual(self.report()["discovery_and_trust"], "NOT_VERIFIED")

    def test_only_read_only_rpc_methods(self):
        # El servidor de prueba rechaza cualquier método no previsto.
        server = self.root / "server.py"
        server.write_text(
            "import json, os, sys\n"
            "for method in ('initialize', 'initialized', 'hooks/list'):\n"
            "    req = json.loads(sys.stdin.readline())\n"
            "    assert req['method'] == method\n"
            "    if method == 'initialize':\n"
            "        print(json.dumps({'id': req['id'], 'result': {}}), flush=True)\n"
            "    if method == 'hooks/list':\n"
            "        assert req['params']['cwds'] == [os.getcwd()]\n"
            "        print(json.dumps({'id': req['id'], 'result': {'data': []}}), flush=True)\n",
            encoding="utf-8",
        )
        self.assertEqual(
            diagnostic.query([sys.executable, "-B", str(server)], self.home, self.cwd),
            {"data": []},
        )

    @unittest.skipUnless(os.name == "posix", "El caso cubre enlaces simbólicos en POSIX")
    def test_rpc_accepts_symlinked_temporary_directory(self):
        # Crea el alias dentro del espacio temporal desechable de la prueba.
        alias = self.root / "tmp-alias"
        alias.symlink_to(self.root, target_is_directory=True)
        # Fuerza a un intérprete nuevo a elegir el alias como ruta temporal.
        env = dict(os.environ, TMPDIR=str(alias), TMP=str(alias), TEMP=str(alias))
        # Ejecuta solo la autoprueba afectada, sin recursión ni red.
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()),
             "DiagnosticTests.test_only_read_only_rpc_methods"],
            env=env, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
