# Ruta obligatoria desde el veredicto hasta PASS

## Regla de salida

`BLOCKED` y `PASS WITH WARNINGS` nunca pueden aparecer solos. Después de las
dos líneas machine-readable del gate, añade siempre una sección titulada
`Para llegar a PASS`.

La sección debe convertir cada bloqueo o aviso en una tarea verificable:

| Campo | Obligatorio |
|---|---|
| Control o herramienta | Nombre exacto del control (`dependencies`, `codex_security`, `pip-audit`, etc.) |
| Estado actual | `FAIL`, `NOT_VERIFIED` o `advisory` y causa observada |
| Acción | Qué debe instalarse, corregirse, autorizarse o repetirse |
| Comando/paso | Comando concreto o paso manual, con el ámbito y la base |
| Evidencia de cierre | Archivo, salida, SHA, scan ID o comportamiento esperado |
| Condición PASS | Qué tiene que cambiar para eliminar ese bloqueo/aviso |

No escribas “instala las herramientas necesarias” sin enumerar las
herramientas y los comandos. Si una herramienta no aplica, explica por qué y
no la conviertas artificialmente en `PASS`; si es requerida y falta, queda
`NOT_VERIFIED` hasta ejecutarla.

## Plantilla que debe aparecer debajo del recibo

```text
## Para llegar a PASS

1. Control: <nombre>
   Estado: NOT_VERIFIED | FAIL | advisory — <causa exacta>
   Acción: <instalar/corregir/autorizar/repetir>
   Comando o paso: `<comando concreto>`
   Evidencia necesaria: <resultado, archivo, SHA o comportamiento>
   Condición para PASS: <estado que elimina el bloqueo>

2. Repite `security_context.py` con la misma base y el árbol limpio.
3. Si no queda ningún bloqueo, aviso o cobertura NOT_VERIFIED aplicable,
   vuelve a emitir el gate y cambia el veredicto a `PASS`.
```

Para `PASS WITH WARNINGS`, enumera cada aviso y la evidencia que lo convertiría
en `PASS`; no lo presentes como equivalente a `PASS`. Para `BLOCKED`, enumera
primero los bloqueos que impiden fusionar o publicar y conserva el bloqueo
hasta que exista evidencia nueva del mismo ámbito y SHA.

## Herramientas locales de seguridad

En una aplicación Python, comprueba primero las cinco herramientas y registra
la versión real. No las instales automáticamente dentro del proyecto ni
guardes binarios o cachés en Git.

```powershell
$tools = 'gitleaks', 'semgrep', 'trivy', 'osv-scanner', 'pip-audit'
foreach ($tool in $tools) {
    $command = Get-Command $tool -ErrorAction SilentlyContinue
    if ($null -eq $command) { Write-Output "NOT_INSTALLED $tool"; continue }
    & $command.Source --version
}
```

| Herramienta | Instalación local orientativa | Verificación y ejecución mínima |
|---|---|---|
| `gitleaks` | Instala el binario oficial y añádelo al `PATH`. | `gitleaks version`; después `gitleaks git --log-opts="<base>..<head>" .` o `gitleaks dir --redact .` para un árbol sin commit. |
| `semgrep` | `py -m pip install --user semgrep` o `pipx install semgrep`. | `semgrep --version`; después `semgrep scan --config auto .` o la configuración aprobada del proyecto. |
| `trivy` | Descarga el ZIP oficial de Windows, descomprímelo y añade la carpeta al `PATH`. | `trivy --version`; después `trivy fs --scanners vuln,secret,misconfig --exit-code 1 .`. |
| `osv-scanner` | Descarga el binario oficial para el sistema, o usa `go install github.com/google/osv-scanner/v2/cmd/osv-scanner@latest`. | `osv-scanner --version`; después `osv-scanner scan source -r .`. |
| `pip-audit` | `py -m pip install --upgrade pip-audit`. | `py -m pip_audit --version`; después `py -m pip_audit .` o `py -m pip_audit -r requirements.txt`. |

Adapta `py` a `python` en sistemas donde no exista el lanzador de Windows.
Si una herramienta no está instalada, la acción del informe debe incluir su
instalación y la ejecución de la comprobación; si falla por red, permisos o
credenciales, describe esa causa y conserva `NOT_VERIFIED`.

## Condición de PASS

Solo cambia a `PASS` cuando los controles aplicables estén ejecutados, no haya
hallazgos bloqueantes, no quede deuda Medium/Low declarada como aviso, las
herramientas requeridas tengan evidencia del mismo ámbito y se haya recalculado
la huella con `security_context.py` después de la última corrección.

Fuentes oficiales de comandos e instalación:

- [Gitleaks](https://github.com/gitleaks/gitleaks)
- [Semgrep Community Edition](https://docs.semgrep.dev/deployment/oss-deployment)
- [Trivy: instalación](https://trivy.dev/docs/latest/getting-started/installation/) y [filesystem](https://www.trivy.dev/docs/latest/guide/references/configuration/cli/trivy_filesystem/)
- [OSV-Scanner: instalación](https://google.github.io/osv-scanner/installation/) y [source scan](https://google.github.io/osv-scanner/usage/scan-source)
- [pip-audit](https://github.com/pypa/pip-audit)
