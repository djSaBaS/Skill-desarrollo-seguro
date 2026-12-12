"""Pruebas deterministas de perfiles, fases y compatibilidad."""
import sys
# Importa módulos para comprobar las entradas CLI en una copia limpia.
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/sabas-secure-qa/scripts"))
from security_policy import configure, resolve_policy, read_config
from security_score import evaluate, WEIGHTS


class AdaptivePolicyTest(unittest.TestCase):
    def setUp(self):
        # Crea un proyecto aislado.
        folder = tempfile.TemporaryDirectory()
        # Limpia el fixture al finalizar.
        self.addCleanup(folder.cleanup)
        # Conserva su ruta.
        self.repo = Path(folder.name)

    def policy(self, profile, sonar=False, codex=False, stage="pre_merge", other=None):
        # Guarda una configuración confirmada.
        configure(self.repo, profile, False, sonar, codex, other or [], True)
        # Lee la fase efectiva.
        return resolve_policy(self.repo, stage)

    def report(self, policy, risk="R2"):
        # Simula un ámbito completo y una huella conocida.
        context = {"policy": policy, "gate_fingerprint": "a" * 64, "risk": {"risk": risk},
                   "change_scope": {"status": "CHANGES"}, "truncated": False}
        # Registra el mismo proyecto y una mejora no bloqueante.
        criteria = {name: {"status": "pass", "reason": "Evidencia de prueba"}
                    for name in ("secrets", "inputs", "dependencies", "errors", "tests",
                                 "architecture", "sonar", "codex_security")}
        # Introduce una incidencia no bloqueante.
        criteria["errors"] = {"status": "advisory", "reason": "Mejorar el registro"}
        # Vincula el informe a la política.
        report = {"gate_fingerprint": context["gate_fingerprint"],
                  "policy_fingerprint": policy["policy_fingerprint"], "stage": policy["stage"],
                  "criteria": criteria, "blocking_findings": []}
        # Devuelve datos de prueba.
        return context, report

    def test_missing_and_migration(self):
        # Comprueba que ausencia no es desactivación.
        self.assertEqual(resolve_policy(self.repo)["status"], "missing")
        # Conserva el esquema heredado y sus valores.
        config = self.repo / ".sabas-security.yml"
        # Escribe una configuración v1.
        config.write_text("version: 1\nproject:\n  threat_model: SECURITY-THREAT-MODEL.md\n", encoding="utf-8")
        # Verifica la política antigua.
        self.assertTrue(resolve_policy(self.repo)["strict"])
        # Migra tras confirmación.
        self.policy("personal")
        # Verifica que el valor se conserva.
        self.assertEqual(read_config(config)["project"]["threat_model"], "SECURITY-THREAT-MODEL.md")

    def test_confirmation_and_invalid_config(self):
        # Rechaza escrituras sin autorización.
        with self.assertRaises(ValueError):
            configure(self.repo, "personal", False, False, False, [], False)
        # Introduce una clave duplicada.
        path = self.repo / ".sabas-security.yml"
        # Escribe la configuración inválida.
        path.write_text('{"version":1,"version":2}', encoding="utf-8")
        # No interpreta la configuración como perfil válido.
        with self.assertRaises(ValueError):
            resolve_policy(self.repo)

    def test_stage_and_disabled_tools(self):
        # Verifica cada momento de revisión.
        for stage in ("development", "pre_pr", "pre_merge", "release"):
            # Configura solo Sonar.
            policy = self.policy("internal", True, stage=stage)
            # Diferencia desactivación de aplazamiento.
            self.assertEqual(policy["external_tools"]["codex_security"], "not_applicable")
            # Limita la obligación a fases finales.
            self.assertEqual(policy["external_tools"]["sonar"],
                             "required" if stage in ("pre_merge", "release") else "deferred")

    def test_scores_and_blockers(self):
        # Comprueba que los pesos suman cien.
        self.assertTrue(all(sum(weights) == 100 for weights in WEIGHTS.values()))
        # Compara el mismo proyecto con perfiles y herramientas distintas.
        cases = [("personal", False, False, 8.42), ("internal", False, False, 8.89),
                 ("public", False, False, 8.82), ("public", True, False, 8.91),
                 ("public", True, True, 9.0)]
        # Comprueba cada caso de normalización.
        for profile, sonar, codex, expected in cases:
            # Genera la política y evidencia.
            context, report = self.report(self.policy(profile, sonar, codex))
            # Verifica la nota y el aviso.
            result = evaluate(context, report)
            # Compara el resultado exacto.
            self.assertEqual(result["score"], expected)
            # Mantiene el código histórico.
            self.assertEqual(result["legacy_verdict"], "PASS WITH WARNINGS")
        # Una herramienta activada sin evidencia bloquea.
        report["criteria"]["codex_security"]["status"] = "not_verified"
        # Verifica la nota sin eludir el gate.
        self.assertEqual(evaluate(context, report)["score"], 8.2)
        # Comprueba el veredicto.
        self.assertEqual(evaluate(context, report)["verdict"], "blocked")

    def test_other_tools_and_critical_exclusions(self):
        # Rechaza una herramienta que intente sustituir un control interno.
        with self.assertRaises(ValueError):
            self.policy("personal", other=["secrets"])
        # Exige evidencia de herramientas adicionales seleccionadas.
        context, report = self.report(self.policy("internal", other=["Semgrep"]))
        # Bloquea si falta la evidencia.
        self.assertEqual(evaluate(context, report)["verdict"], "blocked")
        # La herramienta adicional no altera los pesos.
        report["criteria"]["Semgrep"] = {"status": "pass", "reason": "Informe de prueba"}
        # Comprueba que se mantiene la nota del perfil.
        self.assertEqual(evaluate(context, report)["score"], 8.89)
        # Una exclusión no puede ocultar un control crítico.
        context, report = self.report(self.policy("personal"), "R4")
        # Declara no aplicable una arquitectura de riesgo alto.
        report["criteria"]["architecture"]["status"] = "not_applicable"
        # Exige revisión del control.
        self.assertEqual(evaluate(context, report)["verdict"], "blocked")

    def test_required_tool_cannot_inflate_score(self):
        # Prepara un perfil público con ambas herramientas seleccionadas.
        context, report = self.report(self.policy("public", True, True))
        # Intenta excluir una comprobación que la política exige.
        report["criteria"]["codex_security"]["status"] = "not_applicable"
        # Evalúa sin eliminar el peso de Codex Security.
        result = evaluate(context, report)
        # Conserva el denominador completo y el bloqueo.
        self.assertEqual(result["applicable_weight"], 100)
        # Verifica que la puntuación no se infla.
        self.assertEqual(result["score"], 8.2)
        # Comprueba el veredicto bloqueante.
        self.assertEqual(result["verdict"], "blocked")

    def test_cli_does_not_pollute_bundle(self):
        # Copia únicamente los scripts ejecutables a un directorio aislado.
        scripts = self.repo / "portable-scripts"
        # Crea el directorio de prueba.
        scripts.mkdir()
        # Localiza la copia original de la skill.
        source = Path(__file__).resolve().parents[1] / "skills/sabas-secure-qa/scripts"
        # Prepara cada dependencia directa de las interfaces CLI.
        for name in ("security_context.py", "security_policy.py", "security_score.py"):
            # Conserva los bytes originales.
            shutil.copyfile(source / name, scripts / name)
        # Simula un Python lanzado sin -B ni variables que impidan el bytecode.
        environment = dict(os.environ)
        # Elimina la protección heredada del entorno de pruebas.
        environment.pop("PYTHONDONTWRITEBYTECODE", None)
        # Fuerza el uso de la ruta habitual de caché si hubiera imports.
        environment.pop("PYTHONPYCACHEPREFIX", None)
        # Ejecuta el clasificador y evaluador sin opciones globales de Python.
        for name, arguments in (("security_context.py", ["--repo", str(self.repo)]),
                                ("security_score.py", ["--help"])):
            # Exige una ejecución correcta y acotada.
            subprocess.run([sys.executable, str(scripts / name), *arguments],
                           env=environment, capture_output=True, check=True, timeout=30)
        # El manifiesto debe seguir describiendo exactamente los archivos originales.
        self.assertFalse(list(scripts.rglob("*.pyc")))
        # Comprueba también que no se creó el directorio de caché.
        self.assertFalse((scripts / "__pycache__").exists())

    def test_core_and_policy_binding(self):
        # Usa un proyecto personal con riesgo alto.
        context, report = self.report(self.policy("personal"), "R4")
        # Los permisos críticos tienen peso cero pero bloquean.
        report["criteria"]["architecture"]["status"] = "fail"
        # Comprueba el bloqueo.
        self.assertEqual(evaluate(context, report)["verdict"], "blocked")
        # Intenta usar una huella de otra política.
        report["policy_fingerprint"] = "b" * 64
        # Rechaza la evidencia obsoleta.
        with self.assertRaises(ValueError):
            evaluate(context, report)


if __name__ == "__main__":
    # Ejecuta los casos sin dependencias externas.
    unittest.main()
