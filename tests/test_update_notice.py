"""Pruebas deterministas del aviso, sin acceder a GitHub."""
import io
import json
import multiprocessing
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

# Importa la herramienta distribuida sin generar bytecode.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sabas_update_notice as notice


# Simula un proceso de arranque que mantiene ocupado el lock durante HTTP.
def parallel_check(directory, started, release, queue):
    def http():
        started.set()
        if not release.wait(10):
            raise OSError("test timeout")
        return "ok", "v0.7.0"

    store = notice.NoticeStore(Path(directory), clock=lambda: 100, http=http)
    queue.put(store.check("Codex")[0])


class NoticeTests(unittest.TestCase):
    def setUp(self):
        # Prepara un bundle sintético y dos destinos con el mismo paquete.
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.bundle = self.root / "bundle"
        metadata = self.bundle / ".codex-plugin"
        metadata.mkdir(parents=True)
        (metadata / "plugin.json").write_text('{"version":"0.6.13"}', encoding="utf-8")
        source = self.bundle / "skills/sabas-efficient-development"
        source.mkdir(parents=True)
        (source / "SKILL.md").write_text("fixture", encoding="utf-8")
        self.roots = {}
        for target in ("Codex", "Hermes"):
            root = self.root / target
            skill = root / source.name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("fixture", encoding="utf-8")
            self.roots[target] = root
        # Inyecta reloj y transporte; jamás realiza tráfico externo.
        self.now = 100
        self.calls = 0
        self.answer = ("ok", "v0.7.0")
        self.store = notice.NoticeStore(self.root / "state", lambda: self.now, self.http)
        for target, root in self.roots.items():
            self.assertTrue(self.store.record(target, root, self.bundle))

    def tearDown(self):
        self.temp.cleanup()

    def http(self):
        self.calls += 1
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def test_disabled_default_and_reenable(self):
        self.assertEqual(self.store.check("Codex")[0], "disabled")
        self.assertEqual(self.calls, 0)
        self.store.configure("enable")
        self.store.check("Codex")
        self.store.configure("disable")
        self.now += notice.WEEK
        self.assertEqual(self.store.check("Hermes")[0], "disabled")
        self.assertEqual(self.calls, 1)
        self.store.configure("enable")
        self.store.check("Hermes")
        self.assertEqual(self.calls, 2)

    def test_week_and_shared_cache(self):
        self.store.configure("enable")
        self.assertEqual(self.store.check("Codex")[0], "update")
        self.now += notice.WEEK - 1
        self.assertEqual(self.store.check("Hermes")[0], "postponed")
        self.assertEqual(self.calls, 1)
        self.now += 1
        self.assertEqual(self.store.check("Hermes")[0], "update")
        self.assertEqual(self.calls, 2)

    def test_postpone_same_release_independent_of_http(self):
        self.store.configure("enable")
        self.store.check("Codex")
        self.now += 100
        self.store.configure("postpone")
        self.now += notice.WEEK - 100
        self.assertEqual(self.store.check("Codex")[0], "postponed")
        self.assertEqual(self.calls, 2)
        self.now += 100
        self.assertEqual(self.store.check("Codex"), ("update", "0.6.13", "v0.7.0"))
        self.assertEqual(self.calls, 2)

    def test_update_installed_and_semver(self):
        self.store.configure("enable")
        self.store.check("Codex")
        (self.bundle / ".codex-plugin/plugin.json").write_text('{"version":"0.7.0"}', encoding="utf-8")
        self.store.record("Codex", self.roots["Codex"], self.bundle)
        self.assertEqual(self.store.check("Codex")[0], "current")
        self.assertEqual(self.calls, 1)
        self.assertGreater(notice.version_key("v0.10.0"), notice.version_key("0.9.9"))
        self.assertGreater(notice.version_key("1.0.0"), notice.version_key("1.0.0-rc.2"))
        self.assertEqual(notice.version_key("1.0.0+build"), notice.version_key("1.0.0"))

    def test_unknown_legacy_modified_and_mixed(self):
        self.store.configure("enable")
        self.assertEqual(self.store.check("Antigravity")[0], "unknown")
        skill = self.roots["Codex"] / "sabas-efficient-development/SKILL.md"
        skill.write_text("changed", encoding="utf-8")
        self.assertEqual(self.store.check("Codex")[0], "unknown")
        self.store.record("Codex", self.roots["Codex"], self.bundle)
        self.assertEqual(self.store.check("Codex")[0], "unknown")
        self.assertEqual(self.calls, 1)

    def test_failures_record_attempt_and_do_not_claim_current(self):
        self.store.configure("enable")
        for answer, expected in [
            (OSError("offline"), "error"), (("none", None), "none"),
            (("ok", "invalid"), "error"), (("ok", "v1.0.0-rc.1"), "error"),
        ]:
            self.answer = answer
            before = self.calls
            self.assertEqual(self.store.check("Codex")[0], expected)
            self.assertEqual(self.store.check("Hermes")[0], expected)
            self.assertEqual(self.calls, before + 1)
            self.now += notice.WEEK
        # Un reloj atrasado nunca abre otra ventana de consulta.
        self.now -= notice.WEEK + 1
        before = self.calls
        self.store.check("Codex")
        self.assertEqual(self.calls, before)

    def test_failed_refresh_drops_stale_release(self):
        self.store.configure("enable")
        self.store.check("Codex")
        self.now += notice.WEEK
        self.answer = OSError("offline")
        self.assertEqual(self.store.check("Codex"), ("error", "0.6.13", None))

    def test_parallel_processes_only_one_attempt(self):
        self.store.configure("enable")
        ctx = multiprocessing.get_context("spawn")
        started, release, queue = ctx.Event(), ctx.Event(), ctx.Queue()
        process = ctx.Process(target=parallel_check, args=(self.store.directory, started, release, queue))
        process.start()
        try:
            self.assertTrue(started.wait(10))
            self.assertEqual(self.store.check("Hermes")[0], "busy")
            self.assertEqual(self.calls, 0)
            release.set()
            self.assertEqual(queue.get(timeout=10), "update")
            process.join(10)
            self.assertEqual(process.exitcode, 0)
            self.assertEqual(self.store.check("Hermes")[0], "postponed")
            self.assertEqual(self.calls, 0)
        finally:
            release.set()
            if process.is_alive():
                process.terminate()
            process.join(10)
            queue.close()

    def test_corrupt_state_fails_closed(self):
        self.store.configure("enable")
        (self.store.directory / "state.json").write_text("{broken", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.store.check("Codex")
        self.assertEqual(self.calls, 0)

    def test_http_metadata_validation(self):
        payloads = [
            ({"draft": False, "prerelease": False, "tag_name": "v0.7.0"}, ("ok", "v0.7.0")),
            ({"draft": True, "prerelease": False, "tag_name": "v0.7.0"}, ("error", None)),
            ({"draft": False, "prerelease": True, "tag_name": "v0.7.0"}, ("error", None)),
            ({"draft": False, "prerelease": False, "tag_name": "invalid"}, ("error", None)),
        ]
        for data, expected in payloads:
            with patch.object(notice, "build_opener") as build:
                build.return_value.open.return_value = io.BytesIO(json.dumps(data).encode())
                self.assertEqual(notice.fetch_latest(), expected)
                request = build.return_value.open.call_args.args[0]
                self.assertEqual(request.full_url, notice.API)
                self.assertIsNone(request.get_header("Authorization"))
        with patch.object(notice, "build_opener") as build:
            build.return_value.open.side_effect = HTTPError(notice.API, 404, "missing", {}, None)
            self.assertEqual(notice.fetch_latest(), ("none", None))
        with patch.object(notice, "build_opener") as build:
            build.return_value.open.return_value = io.BytesIO(b"not json")
            self.assertEqual(notice.fetch_latest(), ("error", None))


if __name__ == "__main__":
    unittest.main()
