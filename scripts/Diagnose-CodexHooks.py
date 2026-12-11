"""Consulta la confianza efectiva de Codex sin crear un turno ni escribir confianza."""
from __future__ import annotations

# Usa solo biblioteca estándar y el app-server local instalado por el usuario.
import argparse
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

# Fija los dos eventos esperados y limita la espera del protocolo.
EVENTS = ("userPromptSubmit", "stop")
TIMEOUT = 15
MAX_LINE = 1024 * 1024


# Compara rutas resueltas sin depender de mayúsculas en Windows.
def same_path(value, expected):
    if not isinstance(value, str):
        return False
    return os.path.normcase(os.path.realpath(value)) == os.path.normcase(os.path.realpath(expected))


# Resume únicamente nuestros hooks; no imprime comandos, rutas, config ni hashes de terceros.
def summarize(result, home, cwd, bundle_runtime):
    # Exige una respuesta inequívoca para el directorio solicitado.
    entries = result.get("data") if isinstance(result, dict) else None
    if not isinstance(entries, list):
        raise ValueError("invalid hooks/list response")
    matches = [entry for entry in entries if isinstance(entry, dict) and same_path(entry.get("cwd"), cwd)]
    if len(matches) != 1:
        raise ValueError("ambiguous working directory")
    entry = matches[0]
    hooks = entry.get("hooks")
    warnings = entry.get("warnings")
    errors = entry.get("errors")
    if not all(isinstance(value, list) for value in (hooks, warnings, errors)):
        raise ValueError("invalid hooks/list entry")
    # Comprueba que el script instalado coincide con los bytes del bundle auditado.
    runtime = home / "hooks" / "sabas_secure_stop.py"
    runtime_ok = runtime.is_file() and runtime.read_bytes() == bundle_runtime.read_bytes()
    # La identidad abreviada permite comparar dos procesos sin divulgar la ruta.
    profile_id = hashlib.sha256(os.path.normcase(str(home.resolve())).encode()).hexdigest()[:16]
    report = {
        "profile_id": profile_id,
        "runtime_matches_bundle": runtime_ok,
        "discovery_warnings": len(warnings),
        "discovery_errors": len(errors),
        "events": {},
        "native_execution": "NOT_VERIFIED",
        "client_warning_display": "NOT_VERIFIED",
    }
    # Confirma origen, evento, tipo, habilitación y confianza comunicada por el cliente.
    for event in EVENTS:
        candidates = [
            hook for hook in hooks
            if isinstance(hook, dict)
            and hook.get("eventName") == event
            and hook.get("handlerType") == "command"
            and same_path(hook.get("sourcePath"), home / "hooks.json")
            and isinstance(hook.get("command"), str)
            and "sabas_secure_stop.py" in hook["command"]
        ]
        if len(candidates) != 1:
            report["events"][event] = {"count": len(candidates), "status": "NOT_VERIFIED"}
            continue
        # No se confunde Enabled con Trusted; tampoco se concede confianza.
        hook = candidates[0]
        trust = hook.get("trustStatus")
        if trust not in ("trusted", "untrusted", "modified", "managed"):
            trust = "unknown"
        report["events"][event] = {
            "count": 1,
            "enabled": hook.get("enabled") is True,
            "trust": trust,
            "status": "PASS" if hook.get("enabled") is True and trust == "trusted" else "NOT_VERIFIED",
        }
    # El PASS solo acredita descubrimiento y confianza en un proceso nuevo.
    report["discovery_and_trust"] = (
        "PASS" if runtime_ok and not errors
        and all(value["status"] == "PASS" for value in report["events"].values())
        else "NOT_VERIFIED"
    )
    return report


# Lee JSONL en un hilo para que una respuesta incompleta nunca bloquee la prueba.
def collect_lines(stream, inbox):
    try:
        while True:
            # Limita una línea antes de interpretarla.
            raw = stream.readline(MAX_LINE + 1)
            if not raw:
                break
            if len(raw) > MAX_LINE:
                break
            try:
                value = json.loads(raw)
            except (ValueError, UnicodeError):
                continue
            if isinstance(value, dict):
                inbox.put(value, timeout=1)
    except (OSError, queue.Full):
        pass
    finally:
        try:
            inbox.put(None, timeout=1)
        except queue.Full:
            pass


# Espera solo la respuesta correspondiente al id solicitado.
def receive(inbox, request_id, deadline):
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("app-server timeout")
        try:
            message = inbox.get(timeout=remaining)
        except queue.Empty as exc:
            raise TimeoutError("app-server timeout") from exc
        if message is None:
            raise ValueError("app-server closed before reply")
        if message.get("id") != request_id:
            continue
        if "error" in message or "result" not in message:
            raise ValueError("app-server rejected request")
        return message["result"]


# Solo envía initialize, initialized y hooks/list, sin operaciones de escritura.
def query(command, home, cwd):
    # El mismo perfil debe conservarse entre la revisión interactiva y este proceso.
    environment = os.environ.copy()
    environment["CODEX_HOME"] = str(home)
    # No se necesita una clave de modelo para el catálogo local de hooks.
    for name in ("OPENAI_API_KEY", "CODEX_API_KEY", "CHATGPT_ACCESS_TOKEN", "ACCESS_TOKEN"):
        environment.pop(name, None)
    # No usa shell, no recibe prompts y no transmite contenido del repositorio.
    process = subprocess.Popen(
        command, cwd=cwd, env=environment, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    inbox = queue.Queue(maxsize=128)
    reader = threading.Thread(target=collect_lines, args=(process.stdout, inbox), daemon=True)
    reader.start()
    deadline = time.monotonic() + TIMEOUT
    try:
        def send(message):
            process.stdin.write((json.dumps(message) + "\n").encode())
            process.stdin.flush()
        # Espera el handshake antes de consultar el catálogo.
        send({"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "sabas-hook-diagnostic", "title": "Sabas hook diagnostic", "version": "0.6.14"}
        }})
        receive(inbox, 1, deadline)
        send({"method": "initialized"})
        send({"id": 2, "method": "hooks/list", "params": {"cwds": [str(cwd)]}})
        return receive(inbox, 2, deadline)
    finally:
        # Termina el proceso local aunque el protocolo o el cliente fallen.
        process.kill()
        process.wait(timeout=5)
        process.stdin.close()
        reader.join(timeout=1)
        process.stdout.close()


# Requiere un perfil de prueba explícito para no abrir el perfil productivo por accidente.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", required=True, type=Path, help="CODEX_HOME aislado ya revisado")
    parser.add_argument("--cwd", required=True, type=Path, help="repositorio ficticio de la prueba")
    parser.add_argument("--codex", type=Path, help="ruta del ejecutable nativo de Codex")
    args = parser.parse_args()
    try:
        home = args.home.resolve(strict=True)
        cwd = args.cwd.resolve(strict=True)
        # Exige el perfil explícito y la configuración instalada antes de iniciar el cliente.
        if not (home / "hooks.json").is_file() or not cwd.is_dir():
            raise ValueError("missing isolated profile or working directory")
        # En Windows requiere el binario nativo, no un archivo .cmd/.ps1 ejecutado por shell.
        executable = args.codex or shutil.which("codex.exe" if os.name == "nt" else "codex")
        if not executable:
            raise ValueError("Codex native executable unavailable")
        executable = Path(executable).resolve(strict=True)
        if os.name == "nt" and executable.suffix.lower() != ".exe":
            raise ValueError("pass native codex.exe")
        # El catálogo local no inicia ningún thread/start o turn/start.
        result = query([str(executable), "app-server", "--listen", "stdio://"], home, cwd)
        report = summarize(result, home, cwd, Path(__file__).with_name("SabasSecureStopHook.py"))
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0 if report["discovery_and_trust"] == "PASS" else 1
    except (OSError, ValueError, TimeoutError, subprocess.SubprocessError):
        # No revela logs crudos que pudieran incluir rutas o datos del perfil.
        print(json.dumps({
            "discovery_and_trust": "NOT_VERIFIED",
            "native_execution": "NOT_VERIFIED",
            "client_warning_display": "NOT_VERIFIED",
            "reason": "profile, native executable or app-server protocol unavailable",
        }))
        return 1


if __name__ == "__main__":
    sys.exit(main())
