# Importa anotaciones diferidas para mantener tipos modernos sin acoplar la ejecución.
from __future__ import annotations

# Importa argparse para procesar los argumentos de línea de comandos de forma segura.
import argparse
# Importa hashlib para ligar el veredicto de seguridad al estado exacto del cambio.
import hashlib
# Importa json para emitir un resultado estructurado consumible por Codex.
import json
# Importa os para conservar exactamente los nombres de ruta que entrega Git.
import os
# Importa re para clasificar señales de riesgo sin ejecutar contenido del repositorio.
import re
# Importa shutil para detectar herramientas instaladas sin invocarlas.
import shutil
# Importa subprocess para consultar Git de forma controlada.
import subprocess
# Importa Path para manejar rutas sin concatenaciones frágiles.
from pathlib import Path
# Importa Any para tipar estructuras JSON heterogéneas.
from typing import Any, NamedTuple

# Importa la política portable desde la carpeta de la skill.
import sys

# Evita generar bytecode dentro del paquete distribuible al invocar el clasificador sin -B.
sys.dont_write_bytecode = True

# Permite cargar el módulo también desde importlib en pruebas existentes.
if str(Path(__file__).resolve().parent) not in sys.path:
    # Añade únicamente la carpeta instalada del clasificador.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

# Comparte la configuración entre asistentes.
from security_policy import STAGES, resolve_policy

# Define extensiones que normalmente representan código ejecutable o configuración relevante.
CODE_SUFFIXES = {".php", ".phtml", ".inc", ".ino", ".c", ".cpp", ".h", ".hpp", ".cmake", ".py",
                 ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".sql", ".sh", ".ps1", ".yml", ".yaml", ".json"}
# Estas entradas controlan la compilación, aunque .txt o su sufijo no lo indiquen.
BUILD_FILES = {"cmakelists.txt", "makefile", "gnumakefile", "meson.build", "build.ninja",
               "sconstruct", "wscript", "platformio.ini"}
# Define extensiones que normalmente representan documentación sin impacto ejecutable directo.
DOC_SUFFIXES = {".md", ".txt", ".rst", ".adoc"}
# Estos nombres son superficie real aunque su extensión parezca inocua.
DEPENDENCY_FILES = {
    "composer.json", "composer.lock", "package.json", "package-lock.json",
    "pnpm-lock.yaml", "yarn.lock", "poetry.lock", "pipfile", "pipfile.lock",
    "requirements.txt", "pyproject.toml", "uv.lock",
}
EDGE_FILES = {
    "_headers", "_redirects", ".htaccess", ".user.ini", "nginx.conf",
    "caddyfile", "wrangler.toml", "wrangler.json", "wrangler.jsonc",
}
# Los archivos de instrucciones activos también pueden cambiar decisiones de seguridad.
AGENT_FILES = {"claude.md", "gemini.md", "agents.md", "agents.override.md", "skill.md", ".hermes.md", ".mcp.json"}
AGENT_CONFIGS = (".codex/config.toml", ".claude/settings.json", ".claude/settings.local.json")
# Match complete directory segments, not incidental words in arbitrary paths.
AGENT_SURFACE_DIRS = {"prompts", "agents", "skills", "connectors"}
AGENT_REFERENCE_DIRS = {"docs", "documentation", "examples", "fixtures", "tests"}
AGENT_DOC_NAMES = {"readme", "changelog", "license", "notice", "contributing"}
AGENT_CONTENT_SUFFIXES = CODE_SUFFIXES | DOC_SUFFIXES | {".prompt", ".toml", ".jsonc", ".xml", ".j2", ".jinja", ".jinja2"}
# Evita activar fsmonitor, diffs externos o conversores durante el inventario.
GIT_READ = ["git", "-c", "core.fsmonitor=false", "--no-optional-locks"]
DIFF_SAFETY = ["--no-ext-diff", "--no-textconv", "--no-renames"]

# Define directorios que no deben influir en el inventario de código propio.
IGNORED_PARTS = {".git", "vendor", "node_modules", "coverage"}
# Una salida local no versionada queda fuera; una salida preparada o versionada entra en el diff.
LOCAL_BUILD_PARTS = {"dist", "build"}
# Define señales de alto riesgo que pueden aparecer en rutas o en líneas añadidas del diff.
HIGH_RISK_PATTERNS = {
    "authentication": re.compile(r"auth|login|logout|password|passwd|reset|mfa|session", re.IGNORECASE),
    "authorization": re.compile(r"permission|capabilit|authoriz|role|tenant|ownership|admin", re.IGNORECASE),
    # Eleva cambios de limitación por IP/identidad y atribución de proxy.
    "rate_limiting": re.compile(r"rate[_ -]?limit|throttl|x-forwarded-for|trusted[_ -]?proxy", re.IGNORECASE),
    # Eleva políticas RLS y predicados de pertenencia de usuario/tenant.
    "row_isolation": re.compile(r"row[_ -]?level[_ -]?(?:security|policy)|(?:^|[^a-z])rls(?:$|[^a-z])|tenant_id|owner_id", re.IGNORECASE),
    "files": re.compile(r"upload|download|import|export|attachment|file", re.IGNORECASE),
    "external_effects": re.compile(r"webhook|payment|checkout|mail|email|sms|publish", re.IGNORECASE),
    "tokens": re.compile(r"jwt|oauth|oidc|saml|token", re.IGNORECASE),
    "ci_cd": re.compile(r"\.github/workflows|pipeline|deploy|release", re.IGNORECASE),
    # Detecta superficies API/AJAX/REST que suelen ampliar el límite de confianza.
    "api_surface": re.compile(r"\bapi\b|\bajax\b|\brest\b|graphql|endpoint", re.IGNORECASE),
}
# Define señales críticas que exigen una revisión profunda aunque el cambio sea pequeño.
CRITICAL_RISK_PATTERNS = {
    # Mantiene Function sensible a mayúsculas y distingue las llamadas de un mero import.
    "code_execution": re.compile(
        r"(?<![\w:.>])(?i:eval|exec|shell_exec|system|passthru|proc_open)\s*\("
        r"|\b(?:os\.system|subprocess\.(?:run|Popen|call|check_call|check_output)|cp\.exec(?:Sync)?|Function)\s*\("
    ),
    "unsafe_deserialization": re.compile(r"\bunserialize\s*\(|pickle\.loads|yaml\.load\s*\(", re.IGNORECASE),
    # Detecta .env y sus variantes reales, pero no el ejemplo sin credenciales.
    "secret_files": re.compile(r"(^|/)(\.env(?!\.example(?:/|$))(?:\.[^/]*)?|\.dev\.vars(?!\.example(?:/|$))(?:\.[^/]*)?|wp-config\.php|.*private.*key.*|.*secret.*)(/|$)", re.IGNORECASE),
    "financial": re.compile(r"payment|checkout|balance|credit|invoice|refund|charge", re.IGNORECASE),
    "crypto": re.compile(r"encrypt|decrypt|cipher|private[_-]?key|signing[_-]?key|cryptograph", re.IGNORECASE),
}
# Content needs operational cues where path keywords overlap with everyday syntax.
CONTENT_HIGH_RISK_PATTERNS = {
    **HIGH_RISK_PATTERNS,
    "authorization": re.compile(
        r"permission|capabilit|authoriz|tenant|ownership|\badmin\b|\b(?:grant|assign|revoke|set|check)_?role\b", re.I
    ),
    "files": re.compile(r"\b(?:upload|download|attachment)\w*|\b(?:import|export)(?:[_A-Z]\w*|\s*\()"),
}
CONTENT_CRITICAL_RISK_PATTERNS = {
    **CRITICAL_RISK_PATTERNS,
    "financial": re.compile(r"payment|checkout|credit|invoice|refund|charge|\bbalance(?:_(?:due|total)|\s*\()", re.I),
}
# Secret filenames are path signals. Literal values use a separate content rule.
CONTENT_CRITICAL_RISK_PATTERNS.pop("secret_files")
# Define señales críticas que solo se evalúan sobre contenido añadido para evitar falsos positivos por nombres de archivo.
DIFF_CRITICAL_RISK_PATTERNS = {
    # Detecta asignaciones literales que parecen contener material de credencial sin conservar el valor detectado.
    "credential_literal": re.compile(r"(?:api[_-]?key|client[_-]?secret|access[_-]?token|password|passwd|private[_-]?key)\s*[=:]\s*[\'\"][^\'\"\n]{4,}", re.IGNORECASE),
}
# Define señales de alto riesgo que solo deben elevar el análisis cuando aparecen en código añadido.
DIFF_HIGH_RISK_PATTERNS = {
    # Los hooks nopriv abren una superficie accesible sin cuenta de WordPress.
    "public_wp_ajax": re.compile(r"\bwp_ajax_nopriv(?:_\w*)?\b"),
    # Entrada PHP no confiable: señala revisión, no demuestra flujo a un sink.
    "php_request_input": re.compile(r"\$_(?:GET|POST|REQUEST|COOKIE|FILES)\b", re.IGNORECASE),
    # Detecta acceso SQL explícito para exigir revisión profunda de parametrización y autorización de datos.
    "data_access": re.compile(r"\$wpdb\b|\bmysqli\b|\bPDO\b|\bSELECT\b|\bINSERT\b|\bUPDATE\b|\bDELETE\b|\bprepare\s*\(|->\s*(?:exec|query)\s*\(", re.IGNORECASE),
    # Detecta sinks DOM habituales que requieren revisión contextual de XSS.
    "dom_sink": re.compile(r"innerHTML|outerHTML|insertAdjacentHTML|dangerouslySetInnerHTML", re.IGNORECASE),
}
# Son señales de controles, no prueba de que el chequeo se ejecutaba.
SECURITY_CONTROLS = {
    name: re.compile(r"\b" + name + r"\s*\(")
    for name in ("current_user_can", "check_admin_referer", "wp_verify_nonce", "password_verify", "password_hash")
}
# Las familias genéricas cubren convenciones frecuentes sin interpretar flujo de control.
SECURITY_CONTROLS.update({
    "csrf": re.compile(r"\b(?:verify|validate|check|require)[_-]?csrf\w*\s*\(|\bcsrf[_-]?(?:protect|middleware)\b", re.I),
    "session": re.compile(r"\$_SESSION\b|\b(?:session\.(?:get|has)|(?:require|verify|validate|check)_?session)\s*\(", re.I),
    "authorization": re.compile(r"\b(?:authori[sz]e|(?:require|check|verify|enforce)_?(?:permission|access|authori[sz]ation)\w*)\s*\(", re.I),
    "ownership": re.compile(r"\b(?:(?:require|check|verify|enforce)_?owner\w*|is_?owner)\s*\(|\bowner_id\s*(?:===?|!==?|<>|=\s*:)", re.I),
    "tenant": re.compile(r"\b(?:(?:require|check|verify|enforce)_?tenant\w*|same_?tenant)\s*\(|\btenant_id\s*(?:===?|!==?|<>|=\s*:)", re.I),
    "auth_middleware": re.compile(r"\b(?:(?:auth(?:entication|ori[sz]ation)?_?middleware|middleware_?auth\w*)|(?:require|verify|check)_?auth(?:entication)?)\b", re.I),
})
# Define herramientas habituales cuya presencia mejora la cobertura del gate.
TOOLS = ["git", "php", "composer", "node", "npm", "python", "python3", "semgrep", "gitleaks", "trivy", "osv-scanner", "pip-audit", "docker"]

class GitEvidenceError(Exception):
    """Missing or failed Git evidence must not look like a clean diff."""


class FileDiff(NamedTuple):
    """Keep content scoped to one file and one Git layer."""

    path: str
    added: str
    removed: str
    omission: str | None = None


def read_git(cwd: Path, *args: str, allow_missing: bool = False) -> bytes:
    try:
        process = subprocess.run(
            [*GIT_READ, *args], cwd=cwd, capture_output=True, check=False, timeout=20
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise GitEvidenceError("Git unavailable or timed out") from exc
    if process.returncode == 0:
        return process.stdout
    if allow_missing and process.returncode == 1:
        return b""
    raise GitEvidenceError("Git could not establish the requested scope")


def read_git_paths(cwd: Path, *args: str) -> list[str]:
    return [os.fsdecode(raw) for raw in read_git(cwd, *args).split(b"\0") if raw]


def resolve_repo_root(repo: Path) -> Path:
    resolved = repo.resolve()
    git_root = os.fsdecode(read_git(resolved, "rev-parse", "--show-toplevel")).rstrip("\r\n")
    if not git_root:
        raise GitEvidenceError("empty Git root")
    return Path(git_root).resolve()


def resolve_commit(repo_root: Path, revision: str, *, unborn_ok: bool = False) -> bytes:
    raw = read_git(repo_root, "rev-parse", "--verify", "--quiet", "--end-of-options",
                   revision + "^{commit}", allow_missing=unborn_ok).strip()
    if not raw and unborn_ok:
        # HEAD may legitimately have no commit in a newly initialized repository.
        branch = read_git(repo_root, "symbolic-ref", "--quiet", "HEAD").strip()
        if branch.startswith(b"refs/heads/"):
            return b""
    if not re.fullmatch(rb"[0-9a-f]{40}|[0-9a-f]{64}", raw):
        raise GitEvidenceError("invalid or missing commit")
    return raw


def read_layer(repo_root: Path, layer: tuple[str, ...]) -> list[FileDiff]:
    """Pair Git's NUL-delimited raw paths with patches from the same command."""
    # Avoid decoding quoted diff paths or mixing the results of two Git processes.
    raw = read_git(repo_root, "diff", *DIFF_SAFETY, "--no-color", "--raw", "--patch",
                   "-z", "--unified=0", *layer, "--")
    if not raw:
        return []
    metadata, separator, patch = raw.partition(b"\0\0")
    records = metadata.split(b"\0")
    # Renames are disabled: each record has one path and one patch.
    patches = re.split(rb"(?m)^diff --git ", patch)
    if (not separator or len(records) % 2 or patches[0] or len(patches) - 1 != len(records) // 2
            or any(not item.startswith(b":") for item in records[::2])):
        raise GitEvidenceError("Git patch could not be associated with paths")
    result = []
    for name, file_patch in zip(records[1::2], patches[1:]):
        added, removed = [], []
        in_hunk = False
        omission = None
        # Inside a hunk even a line beginning with three plus signs is actual content.
        for line in file_patch.split(b"\n"):
            if line.startswith(b"@@ "):
                in_hunk = True
            elif not in_hunk and line.startswith((b"Binary files ", b"GIT binary patch")):
                # Git supplied metadata for the file without textual evidence.
                omission = "non_text_diff"
            elif in_hunk and line.startswith(b"+"):
                added.append(line[1:])
            elif in_hunk and line.startswith(b"-"):
                removed.append(line[1:])
        result.append(FileDiff(os.fsdecode(name), b"\n".join(added).decode("utf-8", errors="replace"),
                               b"\n".join(removed).decode("utf-8", errors="replace"), omission))
    return result


def collect_changes(repo_root: Path, base_commit: bytes) -> tuple[list[str], list[FileDiff]]:
    # Two independent diffs retain staged content even when the worktree undoes it.
    layers = [("--cached", base_commit.decode("ascii")) if base_commit else ("--cached",), ()]
    untracked = [path for path in read_git_paths(repo_root, "ls-files", "-z", "--others", "--exclude-standard")
                 if LOCAL_BUILD_PARTS.isdisjoint(Path(path).parts[:-1])]
    changed = set(untracked)
    content = []
    for layer in layers:
        patch = read_layer(repo_root, layer)
        changed.update(item.path for item in patch)
        content.extend(patch)
    for clean_path in untracked:
        if is_ignored(clean_path) or not is_executable_file(clean_path):
            continue
        relative = Path(clean_path)
        # Match the fingerprint's no-symlink policy for untracked content reads.
        candidate = repo_root / relative
        if relative.is_absolute() or ".." in relative.parts or candidate.is_symlink() or any(
            (repo_root / parent).is_symlink() for parent in relative.parents if parent != Path(".")
        ):
            content.append(FileDiff(clean_path, "", "", "untracked_unsafe_path"))
            continue
        if not candidate.is_file():
            content.append(FileDiff(clean_path, "", "", "untracked_nonregular"))
            continue
        if candidate.stat().st_size > 200_000:
            content.append(FileDiff(clean_path, "", "", "untracked_size_limit"))
            continue
        with candidate.open("rb") as stream:
            # Read one extra byte to distinguish exact coverage from a clipped file.
            raw = stream.read(50_001)
        omission = "untracked_read_limit" if len(raw) > 50_000 else None
        if b"\0" in raw:
            content.append(FileDiff(clean_path, "", "", "non_text_diff"))
        else:
            content.append(FileDiff(clean_path, raw[:50_000].decode("utf-8", errors="replace"), "", omission))
    return sorted(changed), content


def is_nonoperational_doc(path: str) -> bool:
    """Keep instructions, build inputs and dependency manifests in review scope."""
    return (Path(path).suffix.lower() in DOC_SUFFIXES and not is_executable_file(path)
            and not is_dependency_file(path) and Path(path).name.lower() not in EDGE_FILES
            and not agent_surface(path))


def limit_content(changes: list[FileDiff]) -> tuple[list[FileDiff], set[str]]:
    """Apply one byte budget across both sides and all Git layers."""
    remaining = 200_000
    bounded = []
    omissions: set[str] = set()
    for change in changes:
        if is_ignored(change.path) or is_nonoperational_doc(change.path):
            continue
        if change.omission:
            omissions.add(change.omission)
        sides = []
        for side in (change.added, change.removed):
            # Stop before a partial UTF-8 character without exceeding the budget.
            raw = side.encode("utf-8")
            if len(raw) > remaining:
                omissions.add("diff_content_limit")
            sides.append(raw[:remaining].decode("utf-8", errors="ignore"))
            remaining = max(0, remaining - len(raw))
        bounded.append(FileDiff(change.path, sides[0], sides[1]))
    return bounded, omissions

# Detecta tecnologías mediante archivos de configuración y rutas características.
def detect_stack(repo_root: Path) -> list[str]:
    # Inicializa un conjunto para evitar tecnologías duplicadas.
    stack: set[str] = set()
    # Marca PHP/Composer cuando existe el manifiesto habitual.
    if (repo_root / "composer.json").exists():
        # Añade PHP/Composer como una sola etiqueta descriptiva.
        stack.add("php-composer")
    # Marca Node cuando existe package.json.
    if (repo_root / "package.json").exists():
        # Añade el ecosistema JavaScript/TypeScript.
        stack.add("node-js-ts")
    # Marca Python cuando existe cualquiera de sus manifiestos frecuentes.
    if any((repo_root / name).exists() for name in ("pyproject.toml", "requirements.txt", "Pipfile", "poetry.lock")):
        # Añade Python a la lista de stack.
        stack.add("python")
    # Marca contenedores cuando existe Dockerfile o Compose.
    if any((repo_root / name).exists() for name in ("Dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml")):
        # Añade Docker/containers.
        stack.add("docker")
    # Marca GitHub Actions cuando existe el directorio de workflows.
    if (repo_root / ".github" / "workflows").exists():
        # Añade CI de GitHub.
        stack.add("github-actions")
    # Detecta el punto de entrada habitual de CMake sin recorrer el árbol generado.
    if (repo_root / "CMakeLists.txt").is_file():
        stack.add("cmake")
    # Busca señales de WordPress sin recorrer árboles gigantes.
    wordpress_markers = [repo_root / "wp-config.php", repo_root / "wp-content", repo_root / "wordpress"]
    # Comprueba los marcadores conocidos.
    if any(marker.exists() for marker in wordpress_markers):
        # Añade WordPress.
        stack.add("wordpress")
    # Limit optional stack discovery to a local regular file and bounded content.
    composer_path = repo_root / "composer.json"
    try:
        if not composer_path.is_symlink() and composer_path.is_file():
            with composer_path.open("rb") as stream:
                composer_text = stream.read(200_000).decode("utf-8", errors="replace").lower()
            if "wordpress" in composer_text or "wpackagist" in composer_text:
                stack.add("wordpress")
    except OSError:
        pass  # Stack inference is advisory; it does not prove a security gate.
    # Devuelve una lista ordenada para resultados reproducibles.
    return sorted(stack)

# Determina si una ruta queda fuera del código propio.
def is_ignored(path_text: str) -> bool:
    # Convierte la ruta a partes normalizadas.
    parts = Path(path_text).parts
    # Devuelve verdadero si alguna parte pertenece al conjunto ignorado.
    return any(part in IGNORED_PARTS for part in parts)


def is_executable_file(path: str) -> bool:
    """Include compiled sources and build inputs independent of extension."""
    # La clasificación considera el nombre completo antes de tratar un .txt como documentación.
    leaf = Path(path)
    return leaf.name.lower() in BUILD_FILES or leaf.suffix.lower() in CODE_SUFFIXES

def is_dependency_file(path: str) -> bool:
    name = Path(path).name.lower()
    return name in DEPENDENCY_FILES or bool(re.fullmatch(r"requirements(?:[-_.][a-z0-9_.-]+)?\.txt", name))


def agent_surface(path: str) -> str | None:
    """Identify likely operational agent context without treating all AI docs as policy."""
    parts = path.lower().replace("\\", "/").split("/")
    name = parts[-1]
    normalized = "/" + "/".join(parts)
    if name in AGENT_FILES or normalized.endswith(tuple("/" + config for config in AGENT_CONFIGS)):
        return "explicit_agent_control"
    directories = set(parts[:-1])
    leaf = Path(name)
    if (directories & AGENT_SURFACE_DIRS and not directories & AGENT_REFERENCE_DIRS
            and leaf.stem not in AGENT_DOC_NAMES and leaf.suffix in AGENT_CONTENT_SUFFIXES):
        return "operational_agent_surface"
    return None


# Clasifica riesgo usando rutas, adiciones y controles eliminados sin emitir contenido sensible.
def classify_risk(changed_files: list[str], added_diff: str, *, changes: list[FileDiff] | None = None,
                  release: bool = False) -> dict[str, Any]:
    # Filtra dependencias y salidas generadas del análisis principal.
    relevant_files = [path for path in changed_files if not is_ignored(path)]
    # Inicializa razones de riesgo explicables.
    reasons: list[str] = []
    signals: list[dict[str, str]] = []
    # Inicializa score en cero para cambios sin impacto ejecutable.
    score = 0
    # Determina si todos los cambios parecen documentales.
    docs_only = bool(relevant_files) and all(map(is_nonoperational_doc, relevant_files))
    # Devuelve R0 de forma temprana cuando todo es documentación.
    if docs_only:
        # Construye el resultado mínimo para documentación.
        return {"score": 0, "risk": "R0", "mode": "RELEASE" if release else "FAST",
                "reasons": ["documentation-only change"], "signals": []}
    # Recorre las rutas para detectar superficies críticas.
    for path in relevant_files:
        # Documentation does not contribute path or content signals in mixed diffs.
        if is_nonoperational_doc(path):
            continue
        # Evalúa cada patrón crítico contra la ruta.
        for label, pattern in CRITICAL_RISK_PATTERNS.items():
            # Incrementa riesgo cuando el patrón aparece.
            if pattern.search(path):
                # Eleva score a nivel R4.
                score = max(score, 4)
                # Registra una razón sin revelar contenido del archivo.
                reasons.append(f"critical surface in path: {label} ({path})")
                signals.append({"origin": "path", "pattern": label, "file": path})
        # Evalúa cada patrón alto contra la ruta.
        for label, pattern in HIGH_RISK_PATTERNS.items():
            # Detecta la señal relevante.
            if pattern.search(path):
                # Eleva como mínimo a R3.
                score = max(score, 3)
                # Registra la superficie.
                reasons.append(f"high-risk surface in path: {label} ({path})")
                signals.append({"origin": "path", "pattern": label, "file": path})
        # Eleva cambios en lockfiles/manifiestos a R2 por supply chain.
        if is_dependency_file(path):
            # Marca riesgo moderado como mínimo.
            score = max(score, 2)
            # Registra supply chain.
            reasons.append(f"dependency/supply-chain file changed: {path}")
            signals.append({"origin": "path", "pattern": "dependency", "file": path})
        # La configuración de distribución puede modificar un límite de confianza.
        if Path(path).name.lower() in EDGE_FILES:
            score = max(score, 3)
            reasons.append(f"edge/serving configuration changed: {path}")
            signals.append({"origin": "path", "pattern": "edge", "file": path})
        # No trate cambios en controles operativos de agentes como simple texto.
        agent_reason = agent_surface(path)
        if agent_reason:
            score = max(score, 3)
            reasons.append(f"agent_surface: {agent_reason} ({path})")
            signals.append({"origin": "path", "pattern": "agent_surface", "file": path})
        # Eleva SQL/migraciones a R3 porque pueden afectar controles de datos.
        if Path(path).suffix.lower() == ".sql" or "migration" in path.lower():
            # Marca alto riesgo.
            score = max(score, 3)
            # Registra el motivo.
            reasons.append(f"database schema/query surface changed: {path}")
            signals.append({"origin": "path", "pattern": "database", "file": path})
        # Marca código ordinario como R1 si no había señales superiores.
        if is_executable_file(path):
            # Garantiza al menos R1.
            score = max(score, 1)
    # Compatibility for callers supplying a text diff attributable to a single file.
    if changes is None:
        changes = [FileDiff(relevant_files[0], added_diff, "")] if len(relevant_files) == 1 else []
    content_rules = (
        (4, "critical pattern", CONTENT_CRITICAL_RISK_PATTERNS),
        (3, "high-risk pattern", CONTENT_HIGH_RISK_PATTERNS),
        (4, "critical content pattern", DIFF_CRITICAL_RISK_PATTERNS),
        (3, "high-risk content pattern", DIFF_HIGH_RISK_PATTERNS),
    )
    # Compara ambos lados por fichero y capa: un control de otro archivo no compensa su retirada.
    for change in changes:
        if is_ignored(change.path) or is_nonoperational_doc(change.path):
            continue
        for level, reason, patterns in content_rules:
            for label, pattern in patterns.items():
                if pattern.search(change.added):
                    score = max(score, level)
                    reasons.append(f"{reason} added in diff: {label}")
                    signals.append({"origin": "content", "pattern": label, "file": change.path, "change": "added"})
        for name, pattern in SECURITY_CONTROLS.items():
            added = bool(pattern.search(change.added))
            removed = bool(pattern.search(change.removed))
            if added or removed:
                # La coincidencia en ambos lados señala modificación, sin asumir equivalencia.
                operation = "modified" if added and removed else "removed" if removed else "added"
                signals.append({"origin": "content", "pattern": name, "file": change.path, "change": operation})
                score = max(score, 3)
                reasons.append(f"security control {operation}: {name} ({change.path})")
    # Si hay código pero no se detectó nada, usa R1.
    if relevant_files and score == 0:
        # Clasifica el cambio como bajo riesgo por defecto.
        score = 1
    # Mapea score numérico a etiqueta R0-R4.
    risk = f"R{score}"
    # Selecciona el modo recomendado por el motor de riesgo.
    mode = "RELEASE" if release else {0: "FAST", 1: "FAST", 2: "STANDARD", 3: "DEEP", 4: "DEEP"}[score]
    # Elimina razones duplicadas conservando orden.
    unique_reasons = list(dict.fromkeys(reasons))
    # Devuelve el resultado estructurado.
    return {"score": score, "risk": risk, "mode": mode, "reasons": unique_reasons, "signals": signals}

# Calcula una huella estable del estado actual del cambio sin incluir contenido sensible en la salida.
def calculate_gate_fingerprint(repo_root: Path, changed_files: list[str], head_commit: bytes, requested_base: bytes | None) -> str:
    # Inicializa SHA-256 con una etiqueta de versión para permitir evolucionar el esquema de forma explícita.
    digest = hashlib.sha256(b"sabas-security-gate-fingerprint-v3\0")
    # Obtiene el commit base para que el mismo contenido sobre otra base produzca una huella distinta.
    digest.update(head_commit)
    digest.update(b"\0BASE\0")
    digest.update(requested_base or b"working-tree")
    # Incluye modo/estado y los identificadores de objetos del índice por separado:
    # los bytes preparados pueden cambiar sin cambiar el contenido visible del fichero.
    digest.update(b"\0STATUS\0")
    digest.update(read_git(repo_root, "status", "--porcelain=v1", "-z", "--untracked-files=all"))
    digest.update(b"\0INDEX\0")
    digest.update(read_git(repo_root, "diff", *DIFF_SAFETY, "--cached", "--raw", "--no-abbrev", "-z"))
    digest.update(b"\0FILES\0")
    # Recorre rutas en orden para obtener un resultado determinista.
    for relative_path in sorted(changed_files):
        # Normaliza la ruta como objeto Path sin resolver enlaces simbólicos todavía.
        relative = Path(relative_path)
        # Rechaza rutas absolutas o traversal aunque provengan de Git.
        if relative.is_absolute() or ".." in relative.parts:
            # Incorpora una marca segura para que el estado anómalo siga afectando la huella.
            digest.update(f"UNSAFE:{relative_path}".encode("utf-8", errors="replace"))
            # Continúa sin acceder a esa ruta.
            continue
        # Incorpora el nombre de la ruta antes de su estado/contenido.
        digest.update(os.fsencode(relative_path))
        # Añade un separador para evitar concatenaciones ambiguas.
        digest.update(b"\0")
        # Construye la ruta local sin seguir enlaces simbólicos.
        candidate = repo_root / relative
        # No cruza un directorio enlazado aunque el último componente sea normal.
        if any((repo_root / parent).is_symlink() for parent in relative.parents if parent != Path(".")):
            digest.update(b"SYMLINK_PARENT\0")
            continue
        # Distingue enlaces simbólicos para no leer contenido fuera de la raíz.
        if candidate.is_symlink():
            # Incorpora únicamente el destino textual del enlace.
            digest.update(b"SYMLINK\0")
            # Añade el destino del enlace sin abrirlo.
            digest.update(str(candidate.readlink()).encode("utf-8", errors="replace"))
            # Continúa con la siguiente ruta.
            continue
        # Marca eliminaciones o rutas ya inexistentes.
        if not candidate.exists():
            # Incorpora un estado explícito de eliminación.
            digest.update(b"DELETED")
            # Continúa con la siguiente ruta.
            continue
        # Distingue directorios u otros tipos especiales sin intentar leerlos como fichero.
        if not candidate.is_file():
            # Incorpora una marca de tipo no regular.
            digest.update(b"NONREGULAR")
            # Continúa con la siguiente ruta.
            continue
        # Incorpora el tamaño para reforzar la separación de estados.
        digest.update(str(candidate.stat().st_size).encode("ascii"))
        # Añade separador antes de los bytes.
        digest.update(b"\0")
        # Abre el fichero actual en binario para cubrir cambios en cualquier formato.
        with candidate.open("rb") as handle:
            # Lee por bloques para no cargar ficheros grandes enteros en memoria.
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                # Incorpora cada bloque únicamente al digest.
                digest.update(chunk)
        # Separa el fichero actual del siguiente.
        digest.update(b"\0NEXT\0")
    # Devuelve únicamente el digest; el contenido analizado nunca se imprime.
    return digest.hexdigest()

# Detecta herramientas disponibles sin ejecutar scanners ni acceder a red.
def detect_tools() -> dict[str, bool]:
    # Crea un mapa estable herramienta -> disponibilidad.
    return {tool: shutil.which(tool) is not None for tool in TOOLS}

# Construye el inventario completo del repositorio.
def build_context(repo: Path, base: str | None = None, *, release: bool = False, stage: str = "development",
                  detect_tool_inventory: bool = True) -> dict[str, Any]:
    # Mantiene el alias histórico --release y la nueva fase alineados.
    release = release or stage == "release"
    repo_root = repo.resolve()
    scope = "BASE_TO_WORKTREE" if base is not None else "WORKTREE"
    changed_files: list[str] = []
    gate_fingerprint = None
    reviewed_base = None
    git_available = False
    omissions: set[str] = set()
    try:
        repo_root = resolve_repo_root(repo)
        git_available = True
        head = resolve_commit(repo_root, "HEAD", unborn_ok=True)
        requested_base = resolve_commit(repo_root, base) if base is not None else None
        reviewed_base = (requested_base or head).decode("ascii") or None
        changed_files, changes = collect_changes(repo_root, requested_base or head)
        # Classify only when this scope contains observable changes.
        if changed_files:
            # Distinguish an inspected diff from a frozen tree with no diff.
            status = "CHANGES"
            # Route the observed diff through the existing risk rules.
            changes, omissions = limit_content(changes)
            risk = classify_risk(changed_files, "", changes=changes, release=release)
            # Issue a fingerprint only for an observable change in this scope.
            gate_fingerprint = calculate_gate_fingerprint(repo_root, changed_files, head, requested_base)
        else:
            # A clean tree confirms absence of a diff, not safety of committed code.
            status = "NO_CHANGES"
            # A caller auditing history must supply an approved, meaningful base.
            risk = {
                "score": None,  # There is no rated change, not even R0.
                "risk": None,  # Keep the no-scope case distinct from low-risk docs.
                "mode": None,  # Do not force a deep scan every time a repo is clean.
                "reasons": ["no diff in this scope; use an approved --base to review committed changes"],
            }
    except (GitEvidenceError, OSError):
        # R3 is a routing floor, not a finding; no usable receipt is emitted.
        risk = {"score": 3, "risk": "R3", "mode": "DEEP",
                "reasons": ["change scope not verified; do not treat as a clean review"]}
        status = "NOT_VERIFIED"
    # Resuelve la fase explícita sin inferirla del cierre del turno.
    effective_stage = "release" if release else stage
    # Conserva el contexto de riesgo aunque la política sea inválida.
    try:
        policy = resolve_policy(repo_root, effective_stage)
    # Impide considerar una configuración inválida como autorización.
    except (ValueError, OSError):
        policy = {"status": "invalid", "stage": effective_stage, "merge_policy_ready": False}
        # Un cambio con política inválida no puede obtener un recibo favorable.
        if status == "CHANGES":
            status = "NOT_VERIFIED"
            gate_fingerprint = None
    # Vincula los recibos nuevos a la configuración confirmada y a la fase.
    if gate_fingerprint and policy.get("status") == "configured":
        # Una política modificada invalida el recibo anterior.
        gate_fingerprint = hashlib.sha256((gate_fingerprint + ":" + policy["policy_fingerprint"]
                                           + ":" + effective_stage).encode("ascii")).hexdigest()
    # Detecta stack y herramientas sin ejecutarlas.
    stack = detect_stack(repo_root)
    # Omite el inventario cuando el hook solo necesita clasificar el alcance rápidamente.
    tools = detect_tools() if detect_tool_inventory else {}
    # Comprueba archivos de gobierno de seguridad.
    security_files = {
        ".sabas-security.yml": (repo_root / ".sabas-security.yml").exists(),
        "SECURITY-THREAT-MODEL.md": (repo_root / "SECURITY-THREAT-MODEL.md").exists(),
        "SECURITY-RISK-ACCEPTANCE.md": (repo_root / "SECURITY-RISK-ACCEPTANCE.md").exists(),
        "AGENTS.md": (repo_root / "AGENTS.md").exists(),
    }
    # Devuelve únicamente metadatos; no incluye contenido del diff ni secretos.
    return {
        "repo_root": str(repo_root),
        "stack": stack,
        "changed_files": changed_files,
        "change_scope": {"kind": scope, "status": status, "base_commit": reviewed_base},
        "git_available": git_available,
        "gate_fingerprint": gate_fingerprint,
        "truncated": bool(omissions),
        "truncation_reason": ",".join(sorted(omissions)) or None,
        "risk": risk,
        "tools": tools,
        "policy": policy,
        "security_files": security_files,
    }

# Define la entrada principal del programa.
def main() -> int:
    # Crea el parser de argumentos.
    parser = argparse.ArgumentParser(description="Build a non-destructive security context for Sabas Secure QA.")
    # Añade la ruta del repositorio como argumento opcional.
    parser.add_argument("--repo", default=".", help="Repository or project directory to inspect.")
    parser.add_argument("--base", help="Compare the approved Git revision with the index and worktree; includes committed changes.")
    # Reserve release routing for an explicitly requested launch review.
    parser.add_argument("--release", action="store_true", help="Select RELEASE mode for an explicitly requested release review.")
    # Permite seleccionar la fase de forma explícita.
    parser.add_argument("--stage", choices=STAGES, default="development")
    # Permite al hook posponer el inventario de herramientas no necesario para decidir el bloqueo.
    parser.add_argument("--skip-tools", action="store_true", help="Skip tool discovery for fast hook classification.")
    # Procesa argumentos.
    args = parser.parse_args()
    # Convierte la ruta recibida a Path.
    repo = Path(args.repo)
    # Valida que la ruta exista y sea un directorio.
    if not repo.exists() or not repo.is_dir():
        # Emite un error JSON sin traza interna innecesaria.
        print(json.dumps({"error": "repo path does not exist or is not a directory"}, ensure_ascii=False))
        # Devuelve código de error de uso.
        return 2
    # Construye el contexto.
    # Construye el contexto manteniendo el inventario completo salvo petición explícita del hook.
    context = build_context(repo, base=args.base, release=args.release, stage=args.stage,
                            detect_tool_inventory=not args.skip_tools)
    # Imprime JSON legible y estable para Codex.
    print(json.dumps(context, ensure_ascii=True, indent=2, sort_keys=True))
    # Indica ejecución correcta.
    return 0

# Ejecuta main únicamente cuando el archivo se invoca como script.
if __name__ == "__main__":
    # Propaga el código de salida al sistema operativo.
    raise SystemExit(main())
