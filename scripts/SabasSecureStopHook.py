# Importa anotaciones diferidas para mantener tipos modernos sin efectos en runtime.
from __future__ import annotations

# Importa json para leer el evento de hook y emitir la respuesta esperada por Codex.
import hashlib
import itertools
import json
# Importa os para resolver la ubicación instalada de las skills personales.
import os
# Importa re para validar marcadores machine-readable sin aceptar coincidencias ambiguas.
import re
# Importa subprocess para ejecutar el clasificador determinista del bundle.
import subprocess
# Importa sys para leer stdin y devolver la respuesta del hook.
import sys
import time
# Importa Path para construir rutas de forma portable.
from pathlib import Path

# Define los niveles que justifican una verificación de cierre automática.
REVIEW_RISKS = {"R2", "R3", "R4"}
# Define el marcador explícito del veredicto de seguridad.
VERDICT_MARKER = "SABAS_SECURITY_VERDICT:"
# Define el marcador que liga ese veredicto al estado actual del cambio.
FINGERPRINT_MARKER = "SABAS_SECURITY_FINGERPRINT:"
# Define los únicos valores de veredicto que el hook acepta como recibo machine-readable.
VERDICT_VALUES = ("PASS", "PASS WITH WARNINGS", "BLOCKED")

# Localiza el clasificador instalado dentro de la skill personal.
def resolve_classifier() -> Path:
    # Obtiene el HOME de forma portable y sin asumir una letra de unidad de Windows.
    home = Path.home()
    # Construye la ruta documentada para skills personales de Codex.
    return home / ".agents" / "skills" / "sabas-secure-qa" / "scripts" / "security_context.py"

# Ejecuta el clasificador y devuelve su JSON cuando está disponible.
def classify_repository(cwd: str, base: str | None = None) -> dict | None:
    # Resuelve la ruta del script de clasificación.
    classifier = resolve_classifier()
    # Continúa de forma no bloqueante cuando la skill no está correctamente instalada.
    if not classifier.is_file():
        # Devuelve ausencia de evidencia para no crear un bucle de hook.
        return None
    # Ejecuta el mismo intérprete de Python que está ejecutando este hook.
    try:
        # Lanza el clasificador sin shell y con límite temporal.
        command = [sys.executable, str(classifier), "--repo", cwd]
        if base:
            command.extend(("--base", base))
        result = subprocess.run(
            command,
            # Captura stdout para interpretar el contexto sin ensuciar la salida del hook.
            capture_output=True,
            # Solicita texto UTF-8 manejado por Python.
            text=True,
            # Limita la ejecución para que el hook no pueda bloquear indefinidamente el cierre.
            timeout=20,
            # No lanza excepción automática por un código de salida no cero.
            check=False,
        )
    # Captura timeout o error del sistema para que un fallo del guardrail no cree un bucle de cierre.
    except (subprocess.TimeoutExpired, OSError):
        # Devuelve ausencia de evidencia y deja la decisión al gate conversacional normal.
        return None
    # Ignora la clasificación cuando el comando no pudo completarse correctamente.
    if result.returncode != 0:
        # Devuelve ausencia de evidencia y deja actuar al gate conversacional normal.
        return None
    # Intenta interpretar la salida como JSON.
    try:
        # Devuelve el objeto de contexto generado por la skill.
        payload = json.loads(result.stdout)
        return payload if isinstance(payload, dict) else None
    # Captura únicamente errores de formato JSON esperables.
    except json.JSONDecodeError:
        # Devuelve ausencia de evidencia para evitar falsos bloqueos.
        return None

# Extrae el máximo nivel de riesgo indicado por el clasificador.
def extract_risk(context: dict) -> str:
    # Prueba primero la clave de riesgo final si existe.
    direct = context.get("risk")
    # Devuelve el valor cuando ya usa el formato R0-R4.
    if isinstance(direct, str) and direct in {"R0", "R1", "R2", "R3", "R4"}:
        # Conserva la clasificación directa.
        return direct
    # Admite el objeto estructurado producido por security_context.py en V0.5.4.
    if isinstance(direct, dict):
        # Obtiene el nivel anidado sin confiar en otras claves del objeto.
        nested = direct.get("risk")
        # Valida que el valor anidado sea uno de los niveles conocidos.
        if isinstance(nested, str) and nested in {"R0", "R1", "R2", "R3", "R4"}:
            # Devuelve la clasificación determinista del script.
            return nested
    # Obtiene candidatos de riesgo cuando el script expone el detalle en lugar de un valor final.
    candidates = context.get("risk_candidates", [])
    # Inicializa el máximo como el nivel más bajo.
    maximum = 0
    # Recorre únicamente una lista válida.
    if isinstance(candidates, list):
        # Evalúa cada candidato de manera defensiva.
        for candidate in candidates:
            # Convierte a texto para tolerar una representación simple o estructurada.
            text = json.dumps(candidate, ensure_ascii=False) if isinstance(candidate, dict) else str(candidate)
            # Busca todos los niveles R0-R4 presentes en el candidato.
            for level in range(5):
                # Eleva el máximo cuando encuentra una señal superior.
                if f"R{level}" in text:
                    # Conserva el mayor nivel observado.
                    maximum = max(maximum, level)
    # Devuelve la clasificación construida.
    return f"R{maximum}"

# Comprueba que el último mensaje contenga un recibo válido ligado a la huella actual.
def has_valid_security_receipt(last_message: str, expected_fingerprint: str) -> bool:
    # Rechaza una huella vacía porque no puede demostrar correspondencia con el cambio actual.
    if not expected_fingerprint:
        # Obliga a una nueva pasada del gate cuando falta la evidencia determinista.
        return False
    # Escapa los valores permitidos antes de construir la expresión regular.
    allowed_verdicts = "|".join(re.escape(value) for value in VERDICT_VALUES)
    # Construye una expresión que acepta únicamente los tres veredictos documentados.
    verdict_pattern = re.compile(
        # Exige el prefijo exacto seguido de un valor permitido y fin de línea.
        rf"(?m)^{re.escape(VERDICT_MARKER)}\s*({allowed_verdicts})\s*$"
    )
    # Comprueba que exista exactamente un veredicto estructurado en una línea propia.
    if verdict_pattern.search(last_message) is None:
        # Rechaza menciones narrativas o ejemplos que contengan solo el texto del marcador.
        return False
    # Escapa la huella porque se usa dentro de una expresión regular.
    escaped_fingerprint = re.escape(expected_fingerprint)
    # Construye el patrón de huella exacta para el estado actual.
    fingerprint_pattern = re.compile(
        # Exige una línea propia para reducir coincidencias accidentales en prosa.
        rf"(?m)^{re.escape(FINGERPRINT_MARKER)}\s*{escaped_fingerprint}\s*$"
    )
    # Devuelve verdadero únicamente cuando la huella coincide exactamente.
    return fingerprint_pattern.search(last_message) is not None

# Determina si existe superficie ejecutable cambiada suficiente para aplicar el gate.
def has_changed_surface(context: dict) -> bool:
    # Revisa claves habituales producidas por el clasificador actual.
    for key in ("changed_files", "files", "changed"):
        # Obtiene el valor sin asumir su forma exacta.
        value = context.get(key)
        # Considera que una colección no vacía representa cambios detectados.
        if isinstance(value, (list, dict)) and bool(value):
            # Confirma que hay superficie que merece evaluación.
            return True
    # Usa el riesgo como respaldo porque R2+ ya implica señales de cambio relevantes.
    return extract_risk(context) in REVIEW_RISKS

# Only hook metadata is used. Prompts, transcripts and source code are never stored.
BASE_TTL = 24 * 60 * 60
COMMIT = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}")


def git_metadata(cwd: str, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "-C", cwd, *args],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=2, check=False,
        )
        return os.fsdecode(result.stdout).rstrip("\r\n") if result.returncode == 0 else ""
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return ""


def turn_state_path(event: dict, cwd: str) -> Path | None:
    session, turn = event.get("session_id"), event.get("turn_id")
    if not all(isinstance(value, str) and 0 < len(value) <= 256 for value in (session, turn)):
        return None
    root = git_metadata(cwd, "rev-parse", "--show-toplevel")
    if not root:
        return None
    # Fixed-length filename; identifiers or paths never become filesystem components.
    key = hashlib.sha256(json.dumps([session, turn, os.path.normcase(os.path.realpath(root))]).encode("ascii")).hexdigest()
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    if not home.is_absolute():
        return None
    return home / "sabas-turn-bases" / (key + ".sha")


def read_turn_head(path: Path | None) -> str | None:
    try:
        if path is None or path.parent.is_symlink() or path.is_symlink() or not path.is_file():
            return None
        age = time.time() - path.stat().st_mtime
        if not 0 <= age < BASE_TTL:
            return None
        with path.open("rb") as stream:
            value = stream.read(80).decode("ascii").strip()
        return value if COMMIT.fullmatch(value) else None
    except (OSError, UnicodeError):
        return None


def capture_turn_head(path: Path | None, cwd: str) -> None:
    if path is None:
        return
    head = git_metadata(cwd, "rev-parse", "--verify", "HEAD^{commit}")
    if not COMMIT.fullmatch(head):
        return
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if path.parent.is_symlink():
            return
        # Exclusive creation preserves the first snapshot even on a repeated prompt event.
        with open(path, "xb", opener=_open_private) as stream:
            stream.write((head + "\n").encode("ascii"))
        # Bounded, best-effort cleanup; old snapshots are never accepted.
        with os.scandir(path.parent) as entries:
            for entry in itertools.islice(entries, 128):
                if (re.fullmatch(r"[a-f0-9]{64}\.sha", entry.name)
                        and entry.is_file(follow_symlinks=False)
                        and time.time() - entry.stat(follow_symlinks=False).st_mtime >= BASE_TTL):
                    Path(entry.path).unlink(missing_ok=True)
    except OSError:
        return


def _open_private(path, flags):
    return os.open(path, flags, 0o600)


def stop_result(event: dict, cwd: str, snapshot: Path | None) -> dict:
    last_message = str(event.get("last_assistant_message") or "")
    baseline = read_turn_head(snapshot)
    # Keep the ordinary worktree fingerprint unchanged when HEAD has not moved.
    base = baseline if baseline and baseline != git_metadata(cwd, "rev-parse", "--verify", "HEAD^{commit}") else None
    context = classify_repository(cwd, base)
    if not context:
        return {"systemMessage": "Sabas: clasificador no disponible. Revisión NOT_VERIFIED; no se ha emitido PASS."}
    scope = context.get("change_scope")
    status = scope.get("status") if isinstance(scope, dict) else None
    if status == "NO_CHANGES":
        if snapshot is not None and not baseline:
            return {"systemMessage": "Sabas: no hay base del inicio del turno. Los commits previos al cierre quedan NOT_VERIFIED."}
        return {}
    risk = extract_risk(context)
    if risk not in REVIEW_RISKS or not has_changed_surface(context):
        return {}
    fingerprint = str(context.get("gate_fingerprint") or "")
    # Without a verified scope, a single explicit BLOCKED can report failure, never success.
    if status == "NOT_VERIFIED":
        verdicts = re.findall(r"(?m)^SABAS_SECURITY_VERDICT:[ \t]*([^\r\n]*)", last_message)
        if [item.strip() for item in verdicts] == ["BLOCKED"]:
            return {"systemMessage": "Sabas: revisión BLOCKED sin huella porque el alcance sigue NOT_VERIFIED."}
    elif has_valid_security_receipt(last_message, fingerprint):
        return {}
    # Do not keep the conversation open in a loop; report the missing receipt visibly.
    if event.get("stop_hook_active") is True:
        return {"systemMessage": "Sabas: cierre tras un recordatorio sin recibo válido. Revisión NOT_VERIFIED."}
    detail = (
        "Git no pudo verificar el alcance; comunica BLOCKED sin huella si no puedes resolverlo."
        if status == "NOT_VERIFIED"
        else (
            f"Usa --base {base} con security_context.py para incluir los commits del turno. " if base else ""
        ) + "Ejecuta los controles aplicables; emite veredicto y la huella exacta del ámbito revisado."
    )
    return {"decision": "block", "reason": f"Sabas pide revisar el ámbito {risk}. {detail}"}


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeError):
        event = None
    if not isinstance(event, dict):
        print("{}")
        return 0
    kind = event.get("hook_event_name", "Stop")
    cwd = str(event.get("cwd") or os.getcwd())
    path = turn_state_path(event, cwd) if kind in ("UserPromptSubmit", "Stop") else None
    if kind == "UserPromptSubmit":
        capture_turn_head(path, cwd)
        result = {}
    elif kind == "Stop":
        result = stop_result(event, cwd, path)
    else:
        result = {}
    print(json.dumps(result, ensure_ascii=False))
    return 0


# Ejecuta main únicamente cuando el fichero se usa como programa.
if __name__ == "__main__":
    # Propaga el código de salida al proceso del hook.
    raise SystemExit(main())
