"""Calcula el cumplimiento del perfil sin sustituir el gate de seguridad."""
import argparse
import json
# Importa sys para mantener limpio el paquete distribuible.
import sys
from pathlib import Path

# Evita crear __pycache__ al ejecutar el evaluador desde una skill instalada.
sys.dont_write_bytecode = True

from security_context import build_context, read_git, GitEvidenceError
from security_policy import STAGES, unique_object

CRITERIA = ("secrets", "inputs", "dependencies", "errors", "tests", "architecture", "sonar", "codex_security")
WEIGHTS = {
    "personal": (25, 25, 15, 15, 15, 0, 3, 2),
    "internal": (20, 20, 15, 10, 15, 10, 5, 5),
    "public": (15, 15, 15, 10, 15, 15, 7, 8),
}
STATES = {"pass", "advisory", "fail", "not_verified", "not_applicable"}
LABELS = {"pass": "APTO", "pass_with_warning": "APTO CON AVISOS", "blocked": "BLOQUEADO"}
MARKERS = {"pass": "PASS", "pass_with_warning": "PASS WITH WARNINGS", "blocked": "BLOCKED"}
MAX_EVIDENCE_BYTES = 262144


def read_evidence(path):
    """Carga un informe acotado y sin claves duplicadas."""
    # Rechaza enlaces y archivos no regulares.
    if path.is_symlink() or not path.is_file():
        raise ValueError("El informe debe ser un archivo regular.")
    # Limita su tamaño antes de decodificar.
    with path.open("rb") as stream:
        raw = stream.read(MAX_EVIDENCE_BYTES + 1)
    # Impide cargas ilimitadas.
    if len(raw) > MAX_EVIDENCE_BYTES:
        raise ValueError("Informe demasiado grande.")
    # Conserva un único valor por clave.
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)


def mandatory_controls(profile, strict, risk, stage):
    """Calcula requisitos independientes de la nota."""
    # Conserva los mínimos en cualquier perfil.
    required = {"secrets", "inputs", "dependencies", "errors"}
    # Exige pruebas para proyectos con usuarios o riesgo significativo.
    if profile != "personal" or strict or risk in ("R2", "R3", "R4"):
        required.add("tests")
    # Refuerza fronteras críticas aunque el peso personal sea cero.
    if profile == "public" or strict or risk in ("R3", "R4"):
        required.add("architecture")
    # Mantiene las pruebas aplicables antes de publicar o fusionar.
    if stage in ("pre_merge", "release") and profile != "personal":
        required.add("tests")
    # Devuelve requisitos, no resultados.
    return required


def evidence_state(results, name):
    """Valida un estado y su explicación."""
    # Una comprobación ausente nunca se da por superada.
    if name not in results:
        return "not_verified", "Sin evidencia registrada.", []
    # Obtiene el resultado declarado.
    item = results[name]
    # Exige estado reconocido y evidencia o justificación no vacía.
    if not isinstance(item, dict) or item.get("status") not in STATES:
        raise ValueError(f"Estado inválido: {name}")
    # Lee la referencia sin ejecutar su contenido.
    reason = item.get("reason")
    # Exige explicación para todos los estados.
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
        raise ValueError(f"Falta evidencia o motivo: {name}")
    # Separa las referencias verificables de la explicación narrativa.
    evidence = item.get("evidence", [])
    # Rechaza referencias mal formadas, vacías, duplicadas o desproporcionadas.
    if not isinstance(evidence, list) or len(evidence) > 20 or any(
        not isinstance(ref, str) or not ref.strip() or len(ref) > 2000 for ref in evidence
    ):
        raise ValueError(f"Referencias de evidencia inválidas: {name}")
    # Normaliza sin ejecutar ni consultar las referencias declaradas.
    evidence = [ref.strip() for ref in evidence]
    # Impide duplicados que aparenten múltiples comprobaciones.
    if len(set(evidence)) != len(evidence):
        raise ValueError(f"Referencias de evidencia duplicadas: {name}")
    # Un aprobado o aviso sin referencia no demuestra una comprobación.
    if item["status"] in ("pass", "advisory") and not evidence:
        return "not_verified", f"Falta referencia de evidencia: {reason.strip()}", []
    # Devuelve datos normalizados; las referencias aún necesitan verificación independiente.
    return item["status"], reason.strip(), evidence


def evaluate(context, report):
    """Evalúa un informe vinculado al ámbito actual."""
    # Obtiene la política y la fase reales.
    policy = context["policy"]
    # Rechaza un ámbito sin cambios verificables.
    if context.get("truncated") or context.get("change_scope", {}).get("status") != "CHANGES":
        raise ValueError("No hay un ámbito completo de cambios verificable.")
    # Exige una política confirmada para calcular la nota.
    if policy.get("status") != "configured":
        raise ValueError("Configura el perfil antes de calcular una nota.")
    # Rechaza informes ajenos a la huella, política o fase.
    if not isinstance(report, dict) or any(
        report.get(key) != value for key, value in {
            "gate_fingerprint": context.get("gate_fingerprint"),
            "policy_fingerprint": policy["policy_fingerprint"],
            "stage": policy["stage"],
        }.items()
    ):
        raise ValueError("Informe obsoleto o de otro ámbito, política o fase.")
    # Evita aceptar una huella ausente.
    if not context.get("gate_fingerprint"):
        raise ValueError("Falta huella de seguridad verificable.")
    # Lee los resultados y hallazgos explícitos.
    results = report.get("criteria")
    # Exige un mapa de controles.
    if not isinstance(results, dict):
        raise ValueError("Falta el mapa de criterios.")
    # Obtiene los hallazgos bloqueantes declarados por la revisión.
    findings = report.get("blocking_findings")
    # No interpreta un campo omitido como ausencia de hallazgos.
    if not isinstance(findings, list) or len(findings) > 100 or any(
        not isinstance(item, str) or not item.strip() or len(item) > 2000 for item in findings
    ):
        raise ValueError("Lista de hallazgos bloqueantes inválida.")
    # Obtiene el nivel de riesgo del clasificador.
    risk = context["risk"]["risk"]
    # Calcula los requisitos de la política efectiva.
    profile, stage = policy["profile"], policy["stage"]
    # Conserva los controles obligatorios aunque tengan peso cero.
    required = mandatory_controls(profile, policy["strict"], risk, stage)
    # Separa los bloqueos de la nota.
    blockers = list(findings)
    # Recoge avisos, estados y pesos.
    warnings, rows = [], []
    # Inicializa el numerador y denominador.
    earned = possible = 0
    # Lee las herramientas activadas y diferidas.
    external = policy["external_tools"]
    # Evita que una herramienta desconocida se considere superada sin evidencia.
    if set(results) - (set(CRITERIA) | set(external)):
        raise ValueError("El informe contiene criterios desconocidos.")
    # Evalúa los criterios ponderados y las herramientas adicionales.
    weighted = dict(zip(CRITERIA, WEIGHTS[profile]))
    # Las herramientas adicionales aportan evidencia sin duplicar puntuación.
    weighted.update({name: 0 for name in external if name not in weighted})
    # Recorre los criterios en orden estable.
    for name, weight in weighted.items():
        # Determina si el criterio representa una herramienta.
        external_state = external.get(name)
        # Excluye herramientas desactivadas o de fases futuras.
        if external_state in ("not_applicable", "deferred"):
            state, reason, evidence = external_state, "No seleccionada." if external_state == "not_applicable" else "Pendiente de fase final.", []
        # Evalúa el resto desde el informe.
        else:
            state, reason, evidence = evidence_state(results, name)
        # Ningún control obligatorio puede desaparecer del denominador, aunque tenga peso cero.
        if state == "not_applicable" and (name in required or external_state == "required"):
            # Registra la exclusión incorrecta como falta de evidencia y conserva el motivo.
            state = "not_verified"
            # La ausencia de una superficie debe demostrarse como comprobación superada.
            reason = f"Control obligatorio: {reason}"
            # Bloquea el intento de exclusión en cualquier fase.
            blockers.append(f"{name}: {reason}")
        # Una herramienta requerida no puede declararse no aplicable.
        if external_state == "required" and state != "pass":
            blockers.append(f"{name}: {reason}")
        # Los mínimos no admiten una exclusión manual ni una incidencia de seguridad sin corregir.
        if name in ("secrets", "inputs") and state != "pass":
            blockers.append(f"{name}: {reason}")
        # Un fallo en un control obligatorio bloquea independientemente de su peso.
        if name in required and state == "fail":
            blockers.append(f"{name}: {reason}")
        # Los controles obligatorios no verificados impiden la fase final.
        if name in required and state == "not_verified" and stage in ("pre_merge", "release"):
            blockers.append(f"{name}: {reason}")
        # Una revisión parcial o una mejora no bloqueante se muestra como aviso.
        if state in ("advisory", "fail", "not_verified"):
            warnings.append(f"{name}: {reason}")
        # Solo los criterios aplicables y de la fase actual forman el denominador.
        if state not in ("not_applicable", "deferred"):
            possible += weight
            # Solo una comprobación superada suma puntos.
            if state == "pass":
                earned += weight
        # Conserva cada evidencia, incluso si su peso es cero.
        rows.append({"criterion": name, "status": state, "weight": weight, "reason": reason,
                     "required": name in required or external_state == "required", "evidence": evidence})
    # Impide divisiones por cero y notas ficticias.
    if possible == 0:
        raise ValueError("No existen criterios ponderados aplicables.")
    # Elimina avisos y bloqueos repetidos sin perder el orden.
    blockers = list(dict.fromkeys(blockers))
    # Deriva el veredicto independientemente de la puntuación.
    verdict = "blocked" if blockers else "pass_with_warning" if warnings else "pass"
    # Resume la causa sin confundir nota con seguridad absoluta.
    explanation = ("Resuelve los controles bloqueantes antes de continuar." if blockers else
                   "Revisa las mejoras recomendadas." if warnings else
                   "Controles aplicables de esta fase superados según la evidencia registrada.")
    # Limita la recomendación de fusión a la fase explícita pre_merge.
    merge_recommendation = ("blocked" if blockers else "eligible") if stage == "pre_merge" else "not_evaluated"
    # Nunca infiere reglas de servidor ni autorización real desde evidencia local.
    return {"profile": profile, "strict": policy["strict"], "stage": stage,
            "score": round(10 * earned / possible, 2), "earned_weight": earned, "applicable_weight": possible,
            "provisional": stage not in ("pre_merge", "release"), "risk": risk,
            "external_tools": external, "criteria": rows, "blockers": blockers,
            "warnings": warnings, "verdict": verdict, "label_es": LABELS[verdict],
            "merge_recommendation": merge_recommendation, "github_branch_protection": "not_verified",
            "evidence_verification": "declared_references_only",
            "explanation_es": explanation, "legacy_verdict": MARKERS[verdict],
            "gate_fingerprint": context["gate_fingerprint"], "policy_fingerprint": policy["policy_fingerprint"]}


def main():
    """Evalúa los estados registrados, sin ejecutar escáneres."""
    # Define la interfaz explícita.
    parser = argparse.ArgumentParser(description="Puntuación adaptable de Sabas.")
    # Selecciona repositorio y base real.
    parser.add_argument("--repo", default=".")
    # Permite una base aprobada.
    parser.add_argument("--base")
    # Selecciona la fase de trabajo.
    parser.add_argument("--stage", choices=STAGES, default="development")
    # Lee un informe de revisión.
    parser.add_argument("--evidence", required=True, type=Path)
    # Procesa las opciones.
    args = parser.parse_args()
    # Comunica fallos de alcance o evidencia sin inventar una nota.
    try:
        # Antes de un PR exige la base explícita.
        if args.stage in ("pre_pr", "pre_merge", "release") and not args.base:
            raise ValueError("Indica la base real y aprobada del cambio con --base.")
        # Reconstruye el contexto sin confiar en una huella proporcionada por el informe.
        context = build_context(Path(args.repo), base=args.base, stage=args.stage)
        # La fusión debe evaluar el HEAD confirmado, no una copia con cambios locales.
        if args.stage == "pre_merge" and read_git(Path(context["repo_root"]), "status", "--porcelain=v1", "--untracked-files=all"):
            raise ValueError("La fusión exige un árbol limpio y el HEAD real del PR.")
        # Calcula la evaluación de la evidencia declarada.
        result = evaluate(context, read_evidence(args.evidence))
        # Emite JSON legible y estable.
        # Mantiene la salida JSON ASCII para que el CLI sea estable en locales Windows no UTF-8.
        print(json.dumps(result, ensure_ascii=True, indent=2))
    # Los errores de configuración, datos o disco no se convierten en un aprobado.
    except (ValueError, KeyError, TypeError, OSError, GitEvidenceError) as exc:
        # Explica el fallo en español sin emitir recibos.
        # Mantiene también los errores JSON ASCII para que los consumidores puedan decodificarlos de forma determinista.
        print(json.dumps({"verdict": "blocked", "label_es": "BLOQUEADO", "error": str(exc),
                          "merge_recommendation": "blocked" if args.stage == "pre_merge" else "not_evaluated",
                          "github_branch_protection": "not_verified",
                          "evidence_verification": "not_verified"}, ensure_ascii=True))
        # Indica que no existe nota verificable.
        return 2
    # Diferencia el resultado bloqueante del éxito.
    return 1 if result["verdict"] == "blocked" else 0


if __name__ == "__main__":
    # Propaga el estado de evaluación al llamador.
    raise SystemExit(main())
