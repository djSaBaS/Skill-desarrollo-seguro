"""Pruebas deterministas de perfiles, fases y compatibilidad."""
import sys
# Importa módulos para comprobar las entradas CLI en una copia limpia.
import os
# Importa JSON para probar el contrato CLI con un repositorio real.
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/sabas-secure-qa/scripts"))
from security_policy import configure, resolve_policy, read_config
from security_score import evaluate, read_evidence, WEIGHTS
# Importa el clasificador real para reconstruir las huellas en la prueba de integración.
from security_context import build_context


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
        criteria = {name: {"status": "pass", "reason": "Evidencia de prueba", "evidence": ["fixture:passed"]}
                    for name in ("secrets", "inputs", "dependencies", "errors", "tests",
                                 "architecture", "sonar", "codex_security")}
        # Introduce una incidencia no bloqueante.
        criteria["errors"] = {"status": "advisory", "reason": "Mejorar el registro", "evidence": ["fixture:log-check"]}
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
        report["criteria"]["Semgrep"] = {"status": "pass", "reason": "Informe de prueba", "evidence": ["fixture:semgrep"]}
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

    def test_required_controls_cannot_be_excluded(self):
        # Cubre mínimos, pruebas y arquitectura en todos los perfiles y fases.
        for profile in ("personal", "internal", "public"):
            # Incluye el riesgo alto para controles de peso cero.
            for stage in ("development", "pre_pr", "pre_merge", "release"):
                # Recorre cada control obligatorio bajo R4.
                for name in ("secrets", "inputs", "dependencies", "errors", "tests", "architecture"):
                    # Identifica cada regresión de forma aislada.
                    with self.subTest(profile=profile, stage=stage, control=name):
                        # Construye una evidencia completa del perfil.
                        context, report = self.report(self.policy(profile, stage=stage), "R4")
                        # Obtiene el denominador antes de intentar excluir el control.
                        baseline = evaluate(context, report)["applicable_weight"]
                        # Simula una exclusión improcedente.
                        report["criteria"][name]["status"] = "not_applicable"
                        # Evalúa el informe.
                        result = evaluate(context, report)
                        # Mantiene el bloqueo y el denominador original.
                        self.assertEqual(result["verdict"], "blocked")
                        # Evita una nota artificialmente elevada.
                        self.assertEqual(result["applicable_weight"], baseline)
                        # Conserva el estado real de la evidencia.
                        row = next(item for item in result["criteria"] if item["criterion"] == name)
                        # Identifica la obligación aunque su peso sea cero.
                        self.assertTrue(row["required"])
                        # La exclusión no equivale a una revisión superada.
                        self.assertEqual(row["status"], "not_verified")

    def test_missing_and_invalid_evidence(self):
        # Prueba mínimos y herramientas seleccionadas antes de fusionar o publicar.
        for stage in ("pre_merge", "release"):
            # Evalúa todos los controles de un perfil público.
            for name in ("secrets", "inputs", "dependencies", "errors", "tests", "architecture", "sonar", "codex_security"):
                # Recorre ausencia total y ausencia de referencias en un supuesto aprobado.
                for mode in ("missing", "no_refs", "empty_refs"):
                    # Identifica el caso exacto.
                    with self.subTest(stage=stage, control=name, mode=mode):
                        # Construye la evidencia inicial.
                        context, report = self.report(self.policy("public", True, True, stage=stage))
                        # Elimina el resultado completo o sus referencias.
                        if mode == "missing":
                            del report["criteria"][name]
                        # Simula un aprobado sin referencias.
                        elif mode == "no_refs":
                            report["criteria"][name].pop("evidence")
                        # Simula una lista vacía.
                        else:
                            report["criteria"][name]["evidence"] = []
                        # Rechaza la evidencia insuficiente sin inflar la puntuación.
                        result = evaluate(context, report)
                        # Confirma el bloqueo.
                        self.assertEqual(result["verdict"], "blocked")
                        # Conserva todos los pesos activos.
                        self.assertEqual(result["applicable_weight"], 100)
        # Rechaza entradas estructuralmente inválidas en lugar de emitir un aprobado.
        for invalid in ("texto", [""], [1], ["a", " a "], ["x"] * 21):
            # Genera un caso nuevo.
            context, report = self.report(self.policy("public"))
            # Introduce una referencia inválida.
            report["criteria"]["secrets"]["evidence"] = invalid
            # Exige error de validación.
            with self.assertRaises(ValueError):
                evaluate(context, report)
        # Verifica que un hallazgo bloqueante prevalece sobre la nota.
        context, report = self.report(self.policy("public"))
        # Completa también el criterio de errores.
        report["criteria"]["errors"]["status"] = "pass"
        # Declara un hallazgo crítico de prueba.
        report["blocking_findings"] = ["fixture: critical finding"]
        # Evalúa todos los criterios con nota máxima.
        result = evaluate(context, report)
        # La nota no equivale a permiso de fusión.
        self.assertEqual(result["score"], 10)
        # Mantiene el bloqueo.
        self.assertEqual(result["verdict"], "blocked")
        # No declara una protección externa.
        self.assertEqual(result["github_branch_protection"], "not_verified")

    def test_scope_and_server_boundary(self):
        # Comprueba que ninguna fase local afirma conocer las reglas remotas.
        for stage in ("development", "pre_pr", "pre_merge", "release"):
            # Genera un informe suficiente.
            context, report = self.report(self.policy("internal", stage=stage))
            # Evalúa la fase.
            result = evaluate(context, report)
            # Solo pre_merge emite una recomendación de fusión.
            self.assertEqual(result["merge_recommendation"], "eligible" if stage == "pre_merge" else "not_evaluated")
            # No confunde un veredicto con una protección obligatoria.
            self.assertEqual(result["github_branch_protection"], "not_verified")
            # Las referencias declaradas no son una certificación externa.
            self.assertEqual(result["evidence_verification"], "declared_references_only")
        # Intenta utilizar evidencia de otro ámbito o fase.
        for key in ("gate_fingerprint", "policy_fingerprint", "stage"):
            # Crea un informe fresco.
            context, report = self.report(self.policy("public"))
            # Corrompe un vínculo.
            report[key] = "incorrecto"
            # Exige un rechazo.
            with self.assertRaises(ValueError):
                evaluate(context, report)
        # Rechaza un ámbito parcial incluso con informe aparentemente correcto.
        context, report = self.report(self.policy("public"))
        # Simula cobertura incompleta.
        context["truncated"] = True
        # Impide emitir nota.
        with self.assertRaises(ValueError):
            evaluate(context, report)

    def test_evidence_reader_and_git_cli(self):
        # Usa una carpeta de evidencia ajena al repositorio.
        evidence_path = self.repo / "report.json"
        # Rechaza JSON con claves duplicadas.
        evidence_path.write_text('{"stage":"pre_merge","stage":"release"}', encoding="utf-8")
        # Exige error de lectura.
        with self.assertRaises(ValueError):
            read_evidence(evidence_path)
        # Crea un repositorio aislado real para comprobar el CLI.
        root = self.repo / "project"
        # Inicializa su carpeta.
        root.mkdir()
        # Ejecuta Git sin shell, con identidad exclusiva del fixture.
        def git(*args):
            # Devuelve stdout y falla ante cualquier error.
            return subprocess.run(["git", "-C", str(root), *args], check=True,
                                  capture_output=True, timeout=30, text=True,
                                  encoding="utf-8", errors="replace").stdout.strip()
        # Inicializa un repositorio local sin red.
        git("init", "-q")
        # Configura una identidad sintética.
        git("config", "user.name", "Sabas test")
        # Define el correo sintético.
        git("config", "user.email", "test@example.invalid")
        # Desactiva firma heredada para el fixture.
        git("config", "commit.gpgsign", "false")
        # Persiste una política confirmada.
        configure(root, "internal", False, False, False, [], True)
        # Crea el archivo de prueba.
        source = root / "example.py"
        # Escribe la versión base.
        source.write_text("value = 1\n", encoding="utf-8")
        # Prepara y confirma la base.
        git("add", ".")
        # Crea el commit base.
        git("commit", "-qm", "base")
        # Guarda su SHA real.
        base = git("rev-parse", "HEAD")
        # Introduce un cambio evaluable.
        source.write_text("value = 2\n", encoding="utf-8")
        # Confirma el nuevo estado.
        git("add", ".")
        # Genera el HEAD del PR simulado.
        git("commit", "-qm", "change")
        # Reconstruye la huella a partir de Git.
        context = build_context(root, base=base, stage="pre_merge")
        # Usa referencias sintéticas solo para esta prueba.
        _, report = self.report(context["policy"])
        # Vincula el informe al contexto real.
        report["gate_fingerprint"] = context["gate_fingerprint"]
        # Persiste el informe fuera del árbol evaluado.
        evidence_path.write_text(json.dumps(report), encoding="utf-8")
        # Localiza el CLI distribuible.
        script = Path(__file__).resolve().parents[1] / "skills/sabas-secure-qa/scripts/security_score.py"
        # Construye la invocación con base explícita.
        command = [sys.executable, str(script), "--repo", str(root), "--stage", "pre_merge",
                   "--base", base, "--evidence", str(evidence_path)]
        # Comprueba el camino válido.
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", timeout=30)
        # Exige un aprobado del informe sintético.
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # La recomendación local no prueba protección de GitHub.
        self.assertEqual(json.loads(result.stdout)["github_branch_protection"], "not_verified")
        # Cambia el árbol sin confirmar.
        source.write_text("value = 3\n", encoding="utf-8")
        # Repite la invocación con evidencia antigua.
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", timeout=30)
        # Exige rechazo del árbol sucio.
        self.assertEqual(result.returncode, 2)
        # Confirma el estado bloqueado.
        self.assertEqual(json.loads(result.stdout)["merge_recommendation"], "blocked")
        # Confirma el cambio para comprobar que la evidencia anterior tampoco se reutiliza.
        git("add", ".")
        # Genera un nuevo HEAD.
        git("commit", "-qm", "new head")
        # Repite la evaluación con la huella anterior.
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", timeout=30)
        # Exige rechazo de evidencia obsoleta aun con árbol limpio.
        self.assertEqual(result.returncode, 2)

    def test_auxiliary_metadata(self):
        # Localiza el bundle y comprueba sus módulos distribuidos.
        root = Path(__file__).resolve().parents[1]
        # Incluye módulos estables, opcionales y de soporte.
        for group in ("skills", "optional-skills", "support-skills"):
            # Recorre los metadatos de cada skill del paquete.
            for path in (root / group).glob("*/SKILL.md"):
                # Extrae únicamente la cabecera YAML.
                header = path.read_text(encoding="utf-8").split("---", 2)[1]
                # Comprueba que Copilot y Claude se declaran de forma explícita.
                with self.subTest(skill=path.parent.name):
                    # Exige metadatos de compatibilidad.
                    self.assertIn("compatibility:", header)
                    # Verifica ambos clientes.
                    self.assertIn("GitHub Copilot", header)
                    # Verifica Claude Code.
                    self.assertIn("Claude Code", header)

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
