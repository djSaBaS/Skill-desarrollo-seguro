"""Aviso voluntario de releases: metadatos públicos, nunca actualizaciones."""
from __future__ import annotations

# Importa exclusivamente módulos de la biblioteca estándar.
import argparse
import hashlib
import json
import os
import re
import socket
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

# Fija la ventana de intentos y avisos en segundos UTC.
WEEK = 7 * 24 * 60 * 60
# Limita el origen remoto y el tamaño de respuesta.
REPOSITORY = "djSaBaS/Skill-desarrollo-seguro"
API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
RELEASES = f"https://github.com/{REPOSITORY}/releases"
MAX_RESPONSE = 65536
# Limita el tiempo de socket y el tiempo total del lanzador por separado.
HTTP_TIMEOUT = 2
STARTUP_TIMEOUT = 4
# Identifica destinos y directorios de skills propias, no módulos externos.
TARGETS = ("Codex", "Hermes", "Antigravity", "Copilot", "Claude")
SKILLS = (
    "sabas-secure-qa", "sabas-threat-model", "sabas-security-bootstrap",
    "sabas-efficient-development", "sabas-release-compliance",
    "sabas-model-advisor", "sabas-ai-threat-model",
)
SEMVER = re.compile(
    r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
)


# Compara SemVer numéricamente, incluyendo precedencia de prereleases.
def version_key(value):
    # Rechaza datos ajenos a SemVer y limita entradas externas.
    match = SEMVER.fullmatch(value) if isinstance(value, str) and len(value) <= 100 else None
    if not match:
        return None
    # Separa los identificadores de prerelease; build metadata no afecta precedencia.
    pre = match.group(4)
    parts = pre.split(".") if pre else []
    # SemVer prohíbe ceros iniciales en identificadores numéricos de prerelease.
    if any(p.isdigit() and len(p) > 1 and p.startswith("0") for p in parts):
        return None
    # Los identificadores numéricos preceden a los alfanuméricos.
    identifiers = tuple((0, int(p)) if p.isdigit() else (1, p) for p in parts)
    return (int(match[1]), int(match[2]), int(match[3]), not pre, identifiers)


# Evita seguir redirecciones a otros orígenes.
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# Lee solo el endpoint público, sin tokens, cookies, proxies heredados ni ZIP.
def fetch_latest():
    # Construye una petición sin datos del equipo o del proyecto.
    request = Request(API, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "Sabas-Update-Notice",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    # Evita autenticación implícita de proxies y redirecciones adicionales.
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        # Limita el tiempo de espera del socket y los bytes leídos.
        with opener.open(request, timeout=HTTP_TIMEOUT) as response:
            raw = response.read(MAX_RESPONSE + 1)
    except HTTPError as exc:
        # GitHub devuelve 404 si no existe una release pública accesible.
        return ("none", None) if exc.code == 404 else ("error", None)
    except (OSError, URLError):
        # No revela rutas, credenciales ni detalles de la excepción.
        return ("error", None)
    # Rechaza respuestas demasiado grandes o inválidas.
    if len(raw) > MAX_RESPONSE:
        return ("error", None)
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeError):
        return ("error", None)
    # Acepta únicamente releases publicadas y estables con tag SemVer.
    if not isinstance(payload, dict) or payload.get("draft") is not False or payload.get("prerelease") is not False:
        return ("error", None)
    tag = payload.get("tag_name")
    key = version_key(tag)
    # No interpreta notas de release ni URLs proporcionadas por terceros.
    if key is None or not key[3]:
        return ("error", None)
    return ("ok", tag)


# Usa un identificador local estable cuando está disponible; nunca se envía.
def machine_key():
    # Windows ofrece un identificador de instalación independiente del hostname.
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as key:
                identity = str(winreg.QueryValueEx(key, "MachineGuid")[0])
        except OSError:
            identity = socket.gethostname()
    else:
        # Linux usa machine-id; otros sistemas pueden usar el hostname.
        try:
            identity = Path("/etc/machine-id").read_text(encoding="ascii").strip()
        except (OSError, UnicodeError):
            identity = socket.gethostname()
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


# Publica archivos completos mediante reemplazo atómico en el mismo directorio.
def atomic_write(path, data):
    # Reserva un fichero temporal privado en el directorio de destino.
    fd, name = tempfile.mkstemp(prefix=".sabas-", dir=path.parent)
    try:
        # Persiste primero los bytes antes de publicar el nuevo estado.
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        # No deja estados JSON parcialmente escritos.
        os.replace(name, path)
    finally:
        # Limpia el temporal si la operación no llegó a completarse.
        Path(name).unlink(missing_ok=True)


# Mantiene un lock de sistema no bloqueante; el SO lo libera si muere el proceso.
@contextmanager
def locked(directory):
    # Crea el directorio privado de estado; no usa archivos del proyecto.
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory / "state.lock").open("a+b") as handle:
        # Windows necesita un byte bloqueable; todos los procesos usan byte cero.
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        try:
            # Usa el mecanismo de bloqueo nativo de cada plataforma.
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            # Si otra sesión está comprobando, no espera ni consulta.
            yield False
            return
        try:
            yield True
        finally:
            # Libera siempre el lock, incluida la ruta de error.
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


# No sigue enlaces o reparse points al inventariar las skills instaladas.
def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


# Calcula una huella determinista de los archivos distribuidos de una skill.
def tree_digest(directory):
    if is_link(directory) or not directory.is_dir():
        raise ValueError("unverified skill directory")
    # Incluye rutas relativas y hashes para detectar sustituciones o eliminaciones.
    inventory = {}
    for path in sorted(directory.rglob("*")):
        relative = path.relative_to(directory)
        # Excluye únicamente cachés de bytecode generadas en ejecución.
        if "__pycache__" in relative.parts:
            continue
        if is_link(path):
            raise ValueError("unverified skill entry")
        if path.is_file():
            inventory[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        elif not path.is_dir():
            raise ValueError("unverified skill entry")
    # No acredita un directorio que no contiene una skill.
    if "SKILL.md" not in inventory:
        raise ValueError("missing skill")
    return hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()


# Inventaría únicamente las siete skills gestionadas, no proyectos ni datos externos.
def snapshot(root):
    result = {}
    for name in SKILLS:
        path = root / name
        if path.exists() or path.is_symlink():
            result[name] = tree_digest(path)
    return result


# Administra una única caché por usuario/equipo, compartida entre destinos.
class NoticeStore:
    def __init__(self, directory, clock=time.time, http=fetch_latest):
        self.directory = directory
        self.clock = clock
        self.http = http

    # No reinicia silenciosamente un estado corrupto: podría repetir peticiones.
    def read(self):
        path = self.directory / "state.json"
        if not path.exists():
            return {"enabled": False, "receipts": {}}
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict) or type(value.get("enabled")) is not bool:
            raise ValueError("invalid state")
        if not isinstance(value.get("receipts"), dict):
            raise ValueError("invalid receipts")
        for field in ("last_attempt", "last_notice"):
            if field in value and (type(value[field]) not in (int, float) or not 0 <= value[field] < float("inf")):
                raise ValueError("invalid timestamp")
        return value

    # Guarda preferencias, intentos, avisos y recibos sin perder otros destinos.
    def save(self, state):
        atomic_write(self.directory / "state.json", json.dumps(state, sort_keys=True).encode())

    # Conserva el último intento al activar, desactivar o posponer.
    def configure(self, action):
        with locked(self.directory) as acquired:
            if not acquired:
                return False
            state = self.read()
            if action == "postpone":
                # Silencia todos los destinos durante siete días desde el descarte.
                state["last_notice"] = self.clock()
            else:
                state["enabled"] = action == "enable"
            self.save(state)
            return True

    # Registra el paquete aplicado por el setup, no la versión de un módulo.
    def record(self, target, root, bundle):
        with locked(self.directory) as acquired:
            if not acquired:
                return False
            state = self.read()
            # Lee la versión única del paquete que el setup acaba de validar.
            version = json.loads((bundle / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
            if version_key(version) is None:
                raise ValueError("invalid bundle version")
            # Las instalaciones parciales pueden mezclar contenidos de distintos bundles.
            actual = snapshot(root)
            expected = snapshot(bundle / "skills") | snapshot(bundle / "optional-skills")
            verified = bool(actual) and all(expected.get(name) == digest for name, digest in actual.items())
            # Si falta evidencia, no deduce una versión desde un nombre o módulo.
            state["receipts"][target] = {
                "version": version if verified else None, "root": str(root.resolve()), "skills": actual,
            }
            self.save(state)
            return True

    # Comprueba que los archivos instalados siguen correspondiendo al recibo.
    def installed(self, state, target):
        receipt = state["receipts"].get(target)
        if not isinstance(receipt, dict) or version_key(receipt.get("version")) is None:
            return None
        try:
            actual = snapshot(Path(receipt["root"]))
        except (OSError, ValueError, KeyError, TypeError):
            return None
        # Una desinstalación parcial no cambia la versión de los archivos restantes.
        expected = receipt.get("skills")
        if not isinstance(expected, dict) or not actual:
            return None
        if all(expected.get(name) == digest for name, digest in actual.items()):
            return receipt["version"]
        return None

    # Devuelve un estado explícito; nunca afirma estar al día sin evidencia.
    def check(self, target):
        with locked(self.directory) as acquired:
            if not acquired:
                return ("busy", None, None)
            state = self.read()
            if not state["enabled"]:
                return ("disabled", None, None)
            # Un reloj atrasado no abre una nueva ventana de consulta.
            now = self.clock()
            last = state.get("last_attempt")
            if last is None or now - last >= WEEK:
                # Persiste el intento ANTES de la red, incluso si hay corte o timeout.
                state.update(last_attempt=now, status="error", latest=None)
                self.save(state)
                try:
                    status, latest = self.http()
                except (OSError, ValueError, URLError):
                    status, latest = "error", None
                # Nunca reutiliza una release antigua después de un intento fallido.
                key = version_key(latest)
                if status == "ok" and (key is None or not key[3]):
                    status, latest = "error", None
                state.update(status=status, latest=latest if status == "ok" else None)
                self.save(state)
            # Verifica localmente la versión del destino sin consultar otra vez.
            installed = self.installed(state, target)
            if installed is None:
                return ("unknown", None, None)
            status = state.get("status", "error")
            latest = state.get("latest")
            available = version_key(latest)
            if status != "ok" or available is None or not available[3]:
                return ("none" if status == "none" else "error", installed, None)
            if available <= version_key(installed):
                return ("current", installed, latest)
            # El aviso tiene una ventana independiente del intento HTTP.
            notice = state.get("last_notice")
            if notice is not None and now - notice < WEEK:
                return ("postponed", installed, latest)
            # Mostrar una vez equivale a «Ahora no» por defecto: no acosa cada sesión.
            state["last_notice"] = now
            self.save(state)
            return ("update", installed, latest)


# Define un lanzador local que limita el tiempo total, incluso si DNS se atasca.
def startup(home, target):
    command = [sys.executable, "-B", str(Path(__file__).resolve()), "--home", str(home), "check", target, "--quiet"]
    try:
        # No utiliza shell ni bloquea el agente indefinidamente.
        subprocess.run(command, timeout=STARTUP_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired):
        pass


# Muestra exclusivamente valores validados y enlaces construidos localmente.
def display(result, quiet):
    status, installed, latest = result
    if status == "update":
        print(f"Sabas: instalada {installed}; disponible {latest}.")
        print(f"Release oficial: {RELEASES}/tag/{quote(latest, safe='')}")
        print("Ahora no: aviso pospuesto 7 días. Para renovar la pausa, usa postpone.")
        print("Actualización voluntaria: usa Update-SabasSecureDev.ps1 y sus verificaciones.")
    elif not quiet:
        messages = {
            "busy": "Otra sesión está comprobando; no se ha hecho otra consulta.",
            "disabled": "Avisos desactivados.",
            "unknown": "Versión instalada NOT_VERIFIED; no se deduce una versión.",
            "none": "No hay una release estable pública accesible.",
            "error": "No se pudo verificar la release disponible.",
            "current": "No se detectó una versión estable superior en la última comprobación.",
            "postponed": "Aviso pospuesto; no se hará una consulta adicional.",
        }
        print("Sabas: " + messages[status])


# Ofrece un CLI local, independiente del actualizador y de los hooks.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home())
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("enable", "disable", "postpone"):
        actions.add_parser(action)
    for action in ("check", "startup", "record"):
        sub = actions.add_parser(action)
        sub.add_argument("target", choices=TARGETS)
        if action == "check":
            sub.add_argument("--quiet", action="store_true")
        if action == "record":
            sub.add_argument("--root", type=Path, required=True)
            sub.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args()
    base = args.home / ".sabas-secure-development" / "update-notices"
    store = NoticeStore(base / machine_key())
    try:
        if args.action == "startup":
            startup(args.home, args.target)
        elif args.action == "check":
            display(store.check(args.target), args.quiet)
        elif args.action == "record":
            # Solo el setup validado instala las herramientas auxiliares, nunca el comprobador HTTP.
            if not store.record(args.target, args.root, args.bundle):
                return 1
            for name in ("sabas_update_notice.py", "Start-SabasCodex.ps1"):
                atomic_write(base / name, (args.bundle / "scripts" / name).read_bytes())
        else:
            if not store.configure(args.action):
                print("Sabas: estado ocupado; repite la operación.")
                return 1
            print("Sabas: preferencia guardada.")
    except (OSError, ValueError, KeyError, TypeError):
        # Fallo local: conserva el estado y no intenta una nueva consulta.
        if args.action != "startup" and not getattr(args, "quiet", False):
            print("Sabas: estado o versión no verificable; no se modifica la instalación.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
