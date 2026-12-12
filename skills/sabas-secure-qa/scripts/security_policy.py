"""Configuración y política de Sabas; sin dependencias externas."""
import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

PROFILES = ("personal", "internal", "public")
STAGES = ("development", "pre_pr", "pre_merge", "release")
TOOLS = ("sonar", "codex_security")
# Reserva controles internos para que una herramienta no pueda sustituirlos.
RESERVED_NAMES = set(TOOLS) | {"secrets", "inputs", "dependencies", "errors", "tests", "architecture"}
CONFIG_NAME = ".sabas-security.yml"
MAX_CONFIG_BYTES = 65536


def unique_object(pairs):
    """Rechaza claves duplicadas en JSON."""
    # Conserva un único valor por clave.
    result = {}
    # Recorre todas las entradas.
    for key, value in pairs:
        # Impide configuraciones ambiguas.
        if key in result:
            raise ValueError(f"Clave duplicada: {key}")
        # Guarda el valor validado.
        result[key] = value
    # Devuelve el objeto.
    return result


def read_config(path):
    """Admite JSON (subconjunto YAML) y mapas YAML simples heredados."""
    # No sigue enlaces ni acepta archivos especiales.
    if path.is_symlink() or not path.is_file():
        raise ValueError("Configuración ausente o no regular.")
    # Limita el tamaño antes de decodificar.
    with path.open("rb") as stream:
        raw = stream.read(MAX_CONFIG_BYTES + 1)
    # Rechaza tamaños excesivos.
    if len(raw) > MAX_CONFIG_BYTES:
        raise ValueError("Configuración demasiado grande.")
    # Decodifica el formato portable.
    content = raw.decode("utf-8-sig")
    # Procesa JSON estricto con detección de duplicados.
    if content.lstrip().startswith("{"):
        return json.loads(content, object_pairs_hook=unique_object)
    # Interpreta únicamente mapas YAML simples, sin tags ni aliases.
    result = {}
    # Conserva el nivel raíz.
    stack = [(-2, result)]
    # Procesa cada línea del esquema heredado.
    for line in content.splitlines():
        # Omite líneas vacías y comentarios completos.
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        # Exige claves sencillas y sangría de espacios.
        match = re.fullmatch(r"( *)([A-Za-z_][A-Za-z0-9_-]*):(?: +(.*))?", line)
        # Rechaza sintaxis no soportada sin sobrescribirla.
        if not match:
            raise ValueError("YAML no soportado; usa un objeto JSON o mapas simples.")
        # Extrae la sangría y el valor.
        indent, key, value = match.groups()
        # Retrocede hasta el mapa padre.
        while stack[-1][0] >= len(indent):
            stack.pop()
        # Exige niveles de dos espacios.
        if len(indent) != stack[-1][0] + 2:
            raise ValueError("Sangría de configuración inválida.")
        # Obtiene el mapa padre.
        parent = stack[-1][1]
        # Evita sobrescrituras silenciosas.
        if key in parent:
            raise ValueError(f"Clave duplicada: {key}")
        # Abre un mapa anidado cuando no hay valor.
        if value is None:
            parent[key] = {}
            # Registra el nuevo nivel.
            stack.append((len(indent), parent[key]))
            # Continúa con la siguiente línea.
            continue
        # Lee los escalares JSON y listas explícitas.
        try:
            parent[key] = json.loads(value, object_pairs_hook=unique_object)
        # Acepta únicamente cadenas simples sin sintaxis activa.
        except json.JSONDecodeError:
            # Impide interpretar tags, alias o comentarios ambiguos.
            if not re.fullmatch(r"[A-Za-z0-9_./ -]+", value):
                raise ValueError("Valor YAML no soportado.") from None
            # Conserva las cadenas de las plantillas antiguas.
            parent[key] = value
    # Devuelve la configuración.
    return result


def validate_config(data):
    """Valida las opciones de seguridad del esquema v2."""
    # Exige un mapa y una versión reconocida.
    if not isinstance(data, dict) or type(data.get("version")) is not int:
        raise ValueError("Versión de configuración inválida.")
    # Mantiene la compatibilidad con el esquema heredado.
    if data["version"] == 1:
        return
    # No acepta versiones futuras ni perfiles desconocidos.
    if data["version"] != 2 or data.get("profile") not in PROFILES:
        raise ValueError("Versión o perfil no reconocido.")
    # Verifica que la política estricta sea explícita.
    if type(data.get("strict", False)) is not bool:
        raise ValueError("strict debe ser booleano.")
    # Obtiene el mapa de herramientas.
    tools = data.get("tools")
    # Rechaza nombres desconocidos fuera del catálogo adicional.
    if not isinstance(tools, dict) or set(tools) != set(TOOLS) | {"additional"}:
        raise ValueError("Mapa de herramientas inválido.")
    # Exige valores booleanos reales.
    if any(type(tools[name]) is not bool for name in TOOLS):
        raise ValueError("Las herramientas conocidas deben ser booleanas.")
    # Lee las herramientas adicionales como nombres, nunca como comandos.
    additional = tools["additional"]
    # Limita su número y formato.
    if not isinstance(additional, list) or len(additional) > 20 or any(
        not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", name)
        for name in additional
    ):
        raise ValueError("Herramientas adicionales inválidas.")
    # Impide nombres duplicados o equivalentes a herramientas reservadas.
    if len(set(name.lower() for name in additional)) != len(additional) or any(
        name.lower() in RESERVED_NAMES for name in additional
    ):
        raise ValueError("Herramientas adicionales duplicadas o reservadas.")


def resolve_policy(repo, stage="development"):
    """Distingue configuración, fase y disponibilidad real de herramientas."""
    # Rechaza fases inexistentes.
    if stage not in STAGES:
        raise ValueError("Fase de revisión inválida.")
    # Localiza la configuración del proyecto.
    path = Path(repo) / CONFIG_NAME
    # Parte de un estado explícito sin configuración.
    status = "missing"
    # Conserva la política estricta para proyectos heredados.
    profile, strict = "public", True
    # No infiere herramientas activadas por su mera instalación.
    selected = {}
    # Inicializa una representación estable incluso para la política heredada.
    data = {"version": 1}
    # No confunde un enlace roto con una ausencia.
    if path.exists() or path.is_symlink():
        # Carga y valida la configuración.
        data = read_config(path)
        # Rechaza configuraciones incompatibles.
        validate_config(data)
        # Identifica el esquema anterior.
        status = "legacy" if data["version"] == 1 else "configured"
        # Aplica las selecciones únicamente cuando son explícitas.
        if status == "configured":
            profile, strict = data["profile"], data.get("strict", False)
            # Lee las herramientas conocidas.
            selected = {name: data["tools"][name] for name in TOOLS}
            # Incluye nombres adicionales sin ejecutar comandos.
            selected.update({name: True for name in data["tools"]["additional"]})
    # Determina el momento de las comprobaciones externas.
    final = stage in ("pre_merge", "release")
    # Conserva todos los estados diferenciados.
    external = {
        name: ("required" if final else "deferred") if selected.get(name) else
        ("not_applicable" if status == "configured" else "not_configured")
        for name in sorted(set(TOOLS) | set(selected))
    }
    # Vincula la evaluación a toda la configuración, sin publicar sus valores.
    policy_fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False,
                                                  separators=(",", ":")).encode("utf-8")).hexdigest()
    # Devuelve exclusivamente metadatos de política.
    return {"policy_fingerprint": policy_fingerprint, "status": status, "profile": profile, "strict": strict,
            "stage": stage, "external_tools": external,
            "merge_policy_ready": status == "configured"}


def configure(repo, profile, strict, sonar, codex_security, additional, confirmed=False):
    """Escribe una selección explícita sin instalar herramientas."""
    # Exige autorización para crear o cambiar la política.
    if not confirmed:
        raise ValueError("Confirma el cambio de perfil antes de guardar.")
    # Resuelve la ruta del proyecto.
    root = Path(repo).resolve(strict=True)
    # Obtiene el archivo de configuración.
    path = root / CONFIG_NAME
    # Conserva las opciones de gobierno existentes.
    data = read_config(path) if path.exists() or path.is_symlink() else {
        "version": 1,
        "project": {"threat_model": "SECURITY-THREAT-MODEL.md", "risk_acceptance": "SECURITY-RISK-ACCEPTANCE.md"},
        "review": {"risk_mode": "auto", "release_mode": "RELEASE", "reuse_fresh_evidence": True,
                   "prefer_targeted_verification": True},
        "security_fixes": {"require_regression_proof_when_practical": True, "require_state_fingerprint": True},
        "dynamic_testing": {"destructive_tests_allowed": False, "require_authorized_non_production_target": True},
    }
    # Rechaza configuraciones dañadas en lugar de reemplazarlas.
    validate_config(data)
    # Actualiza exclusivamente los campos de perfil.
    data.update(version=2, profile=profile, strict=strict,
                tools={"sonar": sonar, "codex_security": codex_security, "additional": additional})
    # Valida el resultado antes de escribir.
    validate_config(data)
    # Crea un archivo temporal en el mismo directorio.
    fd, temporary = tempfile.mkstemp(prefix=".sabas-policy-", dir=root)
    # Garantiza limpieza en caso de error.
    try:
        # Escribe JSON válido también como YAML 1.2.
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            # Conserva los valores existentes.
            json.dump(data, stream, ensure_ascii=False, indent=2)
            # Finaliza la última línea.
            stream.write("\n")
        # Sustituye atómicamente el archivo.
        os.replace(temporary, path)
    # Limpia el temporal si la escritura no termina.
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    # Devuelve la política efectiva.
    return resolve_policy(root)


def main():
    """Interfaz no interactiva; el asistente obtiene primero la confirmación."""
    # Configura opciones sin dependencias externas.
    parser = argparse.ArgumentParser(description="Política de seguridad de Sabas.")
    # Selecciona la raíz del proyecto.
    parser.add_argument("--repo", default=".")
    # Selecciona la fase explícita.
    parser.add_argument("--stage", choices=STAGES, default="development")
    # Habilita la configuración únicamente con un perfil explícito.
    parser.add_argument("--configure", choices=PROFILES)
    # Conserva una política reforzada si se selecciona.
    parser.add_argument("--strict", action="store_true")
    # Selecciona Sonar.
    parser.add_argument("--sonar", action="store_true")
    # Selecciona Codex Security.
    parser.add_argument("--codex-security", action="store_true")
    # Permite registrar otros nombres.
    parser.add_argument("--other", action="append", default=[])
    # Exige confirmación explícita de escritura.
    parser.add_argument("--confirmed", action="store_true")
    # Procesa los argumentos.
    args = parser.parse_args()
    # Comunica errores sin traza ni secretos.
    try:
        if args.configure:
            # Guarda las preferencias confirmadas.
            configure(args.repo, args.configure, args.strict, args.sonar,
                      args.codex_security, args.other, args.confirmed)
        # Muestra el resultado para la fase solicitada.
        print(json.dumps(resolve_policy(args.repo, args.stage), ensure_ascii=False, indent=2))
    # No convierte configuraciones erróneas en una política permisiva.
    except (ValueError, OSError) as exc:
        # Emite un error estructurado.
        print(json.dumps({"status": "invalid", "error": str(exc)}, ensure_ascii=False))
        # Indica fallo de configuración.
        return 2
    # Indica ejecución correcta.
    return 0


if __name__ == "__main__":
    # Propaga el estado de la interfaz.
    raise SystemExit(main())
