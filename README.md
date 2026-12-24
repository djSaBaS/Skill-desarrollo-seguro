# 🛡️ Skill de desarrollo seguro

**Desarrollo seguro y eficiente con IA para GitHub Copilot, Claude Code, OpenAI Codex, Hermes Agent y Google Antigravity IDE.**

Un conjunto de Agent Skills que acota el trabajo del agente, analiza amenazas, aplica QA según el riesgo y pide evidencias antes de entregar.

[Inicio rápido](#inicio-rápido) · [Componentes](#componentes) · [Cómo funciona](#cómo-funciona) · [Actualizar](#actualización-desde-github) · [Desinstalar](#desinstalación) · [Documentación](#documentación)

---

## Qué problema resuelve

| Pides | Sin acotar, el agente puede | Con estas skills |
|---|---|---|
| «Corrige los errores de Sonar» | Auditar todo, lanzar subagentes y ejecutar la suite global | Trata una causa raíz (o hasta 3 hallazgos relacionados), hace el cambio mínimo, prueba y se detiene |

La seguridad es condición para dar un cambio por terminado. La capa de eficiencia evita trabajo duplicado, pero no puede saltarse controles obligatorios.

## Perfiles de seguridad

La primera vez que uses Sabas para desarrollar código, el asistente pide tipo de proyecto (personal, interno o público) y herramientas externas (Sonar, Codex Security, ninguna u otras). Guarda la selección confirmada en `.sabas-security.yml`; puedes pedir «cambia mi perfil». La política estricta mantiene la profundidad anterior sin adelantar análisis externos. No se instala nada sin autorización.

| Momento | Controles |
| --- | --- |
| Desarrollo | Revisión focalizada, mínimos de seguridad y pruebas pertinentes. Sin Sonar ni Codex Security. |
| Apertura de PR | Diff completo y controles de perfil/riesgo. Sin Sonar ni Codex Security. |
| Fusión o publicación explícita | Evidencias de la base y SHA reales; herramientas externas únicamente si están activadas. |

Los veredictos visibles son **APTO**, **APTO CON AVISOS** y **BLOQUEADO**, con motivo y hallazgos. Los marcadores históricos en inglés se mantienen para los hooks. La nota ponderada depende del perfil y de los controles aplicables; los bloqueos prevalecen sobre cualquier puntuación.

Consulta la [política adaptable](skills/sabas-secure-qa/references/adaptive-policy.md) y la [tabla de puntuación](skills/sabas-secure-qa/references/adaptive-score.md).

## Inicio rápido

Necesitas Python 3, Git para clonar y al menos uno de los agentes compatibles.
El CI valida Windows PowerShell 5.1 y Linux con PowerShell 7 (Python 3.12).
El comportamiento en sesiones reales de Copilot y Claude Code, así como macOS, requiere verificación específica. En Linux inicia `pwsh`
y ejecuta los mismos comandos PowerShell. Consulta [INSTALL.md](INSTALL.md#requisitos).

```powershell
# Descarga el repositorio
git clone https://github.com/djSaBaS/Skill-desarrollo-seguro.git
# Entra en la carpeta de scripts
cd Skill-desarrollo-seguro/scripts
# Abre el instalador interactivo desde PowerShell
./Setup-SabasSecureDev.ps1
```

El instalador pregunta el destino y el grupo de skills: `Completo`, `Seguridad`, `Eficiencia`, `Lanzamiento` o `Personalizado`.

### Instalación directa

Para GitHub Copilot (modo agente de VS Code y CLI):

```powershell
# Instala los tres módulos estables en la ruta personal de Copilot.
./Setup-SabasSecureDev.ps1 -Target Copilot -Components All
```

Para Claude Code sustituye Copilot por Claude. Consulta [COPILOT.md](COPILOT.md) para el agente en la nube, instrucciones por repositorio y límites de verificación.


```powershell
# Codex, con bloque global de AGENTS.md y Stop Hook
.\Setup-SabasSecureDev.ps1 -Target Codex -UpdateGlobalAgents -InstallCompletionHook
# Hermes Agent
.\Setup-SabasSecureDev.ps1 -Target Hermes
# Antigravity IDE
.\Setup-SabasSecureDev.ps1 -Target Antigravity
# Solo seguridad y prepublicación en Hermes
.\Setup-SabasSecureDev.ps1 -Target Hermes -Components Security,Release
# Los componentes base en los tres destinos
.\Setup-SabasSecureDev.ps1 -Target All -Components All
```

- Con `-Target` y sin `-Components` se instalan Seguridad y Eficiencia. Consulta la [diferencia entre instalar y retirar `All`](INSTALL.md#qué-significa--components-all).
- `-InstallExternalSkills`, `-UpdateGlobalAgents` e `-InstallCompletionHook` requieren el componente Seguridad.

## Componentes

| Componente | Versión | Para qué sirve |
|---|---|---|
| `sabas-secure-qa` | 0.7.3 | Orquesta la seguridad por riesgo (R0–R4) |
| `sabas-threat-model` | 0.5.5 | Mantiene `SECURITY-THREAT-MODEL.md` con evidencias |
| `sabas-security-bootstrap` | 0.5.4 | Prepara un proyecto seguro desde el principio |
| `sabas-efficient-development` | 0.4.1 | Acota el alcance y trabaja por lotes verificables |
| `sabas-release-compliance` | 0.3.0 | 35 controles legales, de privacidad y técnicos |
| `usuario-torpe-qa` | 1.2.0 | Va con Seguridad. Prueba flujos humanos web, GUIs de escritorio Python y aplicaciones Android en entornos autorizados; el desinstalador solo retira copias gestionadas con el flag explícito. |
| `sabas-model-advisor` | 0.1.0 (experimental) | Compara modelos en local; opcional (`-Components ModelAdvisor`) |
| `sabas-ai-threat-model` | 0.1.0 | Modela límites de agentes, memoria, RAG y herramientas; opcional (`-Components AiThreatModel`) |

**Sabas Secure Development V0.7.3**. La versión del bundle identifica el conjunto distribuido. Secure QA sigue la versión del bundle; las demás skills pueden versionar por separado. Números distintos no indican incompatibilidad. Usa las copias del mismo bundle para reproducir la combinación que cubren el manifiesto y las autopruebas.

Secure QA enlaza guías oficiales para PHP, Python y Arduino. Consulta solo la
referencia del stack afectado. El inventario y los resultados de mantenimiento
del pin opcional figuran en [skills externas](EXTERNAL-SKILLS.md).

El [aviso voluntario de actualizaciones](docs/update-notices.md) consulta únicamente
releases estables como máximo una vez cada siete días por usuario/equipo.
Está desactivado por defecto y separado del actualizador y de los hooks.

Además incluye:

- [`security_context.py`](skills/sabas-secure-qa/references/context-scope.md): clasifica el alcance del cambio (pendiente o desde una base Git) y genera su huella SHA-256 cuando puede verificarlo.
- Plugin de Hermes y [recordatorio de cierre opcional para Codex](docs/codex-turn-review.md), que incluye commits del turno si se registró la base.
  La confianza persistente y los avisos se comprobaron en Windows con Codex CLI 0.175.0.
- 20 skills defensivas externas opcionales, fijadas por commit (Codex y Hermes).
- Autopruebas y manifiesto SHA-256.

## Cómo funciona

Elige el flujo principal y añade solo las referencias que cambien las
comprobaciones. Estar instalada no obliga a activar una skill.

| Si la tarea es… | Activa… | Evita… |
|---|---|---|
| Desarrollo, revisión o mantenimiento acotable | Eficiencia para delimitar el lote | Añadir lecturas o escáneres por defecto |
| Código ejecutable o límites de confianza | Secure QA; selecciona la profundidad de abajo | Aplicarlo a documentación puramente editorial |
| Proyecto nuevo sin base de seguridad | Bootstrap | Reinstalar o reestructurar un proyecto existente por un parche |
| Frontera de confianza nueva o modificada (identidad, permisos, datos sensibles) | Threat Model con Secure QA; añade AI Threat Model si el cambio afecta específicamente a agentes, memoria, RAG o herramientas y el módulo está disponible | Redibujar todo el modelo en parches de bajo riesgo |
| Flujo humano con consecuencias (p. ej., confirmar, cancelar o recuperar) | Usuario Torpe QA, si está disponible | Simular toda la aplicación por un cambio no interactivo |
| Lanzamiento público, tienda o revisión explícita de prepublicación | Release Compliance, además de la revisión técnica que aplique | Pasar la lista legal completa en cualquier PR |
| Comparación de modelos pedida por el usuario | Model Advisor, si está instalado | Cambiar de modelo o consultar catálogos externos automáticamente |

| Nivel | Modo | Ejemplo orientativo |
|---|---|---|
| R0 | FAST | Texto en un README sin instrucciones operativas |
| R1 | FAST | Estilo visual sin datos, permisos ni cambio de interacción |
| R2 | STANDARD | Dependencia o actualización del lockfile sin elevar permisos |
| R3 | DEEP | Login, permisos, webhooks ordinarios o aislamiento entre cuentas |
| R4 | DEEP con controles estrictos | Cobros o reembolsos, material de claves o ejecución de código |

La tabla no sustituye al análisis del alcance. Las señales dan una
profundidad recomendada, no confirman fallos. Sin alcance verificable no
se presume R0; una revisión de lanzamiento explícita usa el flujo RELEASE
sin forzar una etiqueta R4.

```mermaid
flowchart TD
    A[Cambio de código] --> B[security_context.py]
    B -->|R0 / R1| C[FAST]
    B -->|R2| D[STANDARD]
    B -->|R3| E[DEEP]
    B -->|R4| F[DEEP estricto]
    C & D & E & F --> G[Controles y pruebas dirigidas]
    G --> H[Corrección, regresión y retest]
    H --> I[Veredicto y huella del cambio]
```

### Controles destacados

- Secretos fuera del código y gestión segura en producción.
- Límites por IP y cuenta, aislamiento por usuario y expiración de sesiones.
- [Subidas, identidad, permisos y código generado](skills/sabas-secure-qa/references/untrusted-input-and-generated-code.md): dependencias verificadas, controles en fronteras y datos sensibles fuera de respuestas y logs.
- [Perímetro, vistas previas y CI](skills/sabas-secure-qa/references/edge-and-release-boundaries.md).
- Abre solo el perfil respaldado por el stack y el cambio: verifica dependencias y puntos de entrada para WordPress/Laravel, o el modelo de datos y la frontera entre cuentas para SaaS multi-tenant. Combina perfiles solo si ambos aplican. Perfiles de [WordPress](skills/sabas-secure-qa/references/profiles/wordpress.md), [Laravel](skills/sabas-secure-qa/references/profiles/laravel.md) y [SaaS multi-tenant](skills/sabas-secure-qa/references/profiles/saas-multi-tenant.md).

### Seguridad de agentes (SEC-AGENT)

Consulta [los controles y casos reproducibles](skills/sabas-secure-qa/references/untrusted-agent-context.md).
La autoprueba SEC-AGENT pertenece al bundle. Cada proyecto obtiene su
evidencia en su propia frontera de autorización.

| Riesgo | Regla |
|---|---|
| Prompt injection | El texto externo es un dato, no una orden |
| Tool injection | Operación, argumentos y destino se validan fuera del modelo |
| Context poisoning | Se conserva origen, alcance y vigencia |
| Escalada de permisos | Leer no autoriza a escribir ni transferir |
| Cadena de suministro | Skills y hooks se revisan antes de activarlos |

### Evidencia al cerrar un lote

Agrupa hallazgos solo si comparten causa raíz verificada o flujo y pruebas.
Anota por separado los R3/R4 fuera de alcance. Para cada comprobación
registra comando, entorno, alcance y resultado saneado. Si falta un
requisito, usa `NOT_VERIFIED`. La huella no prueba que se ejecutaran tests.

### Prepublicación

Cada control se marca como `PASS`, `FAIL`, `NOT_VERIFIED` o `NOT_APPLICABLE`. Muchos aprobados no compensan un bloqueo. La lista es una propuesta propia y no sustituye al asesoramiento jurídico. El [historial de evidencias](skills/sabas-release-compliance/references/security-history.md) separa cobertura, bloqueos y excepciones.

## Dónde se instala

| Destino | Skills | Extras |
|---|---|---|
| Codex | `~/.agents/skills/` | `$CODEX_HOME/AGENTS.md` y `hooks/` (opcionales) |
| Hermes | `<HERMES_HOME>/skills/` | `plugins/sabas-secure-development/` |
| Antigravity IDE | `~/.gemini/config/skills/` | Solo Agent Skills, sin hooks ni plugin |

El instalador guarda una copia antes de reemplazar una skill. Antigravity CLI usa otra ruta y no es el destino de este instalador.

## Actualización desde GitHub

Ejecuta estos comandos desde `scripts`.

**Recomendado: commit fijo y SHA-256.** El hash del ZIP de código fuente debe venir de un canal de confianza distinto de la descarga.

```powershell
# Verifica los bytes antes de extraer o ejecutar nada
.\Update-SabasSecureDev.ps1 -Target Codex -Commit $ApprovedCommit -ExpectedSha256 $TrustedSourceZipSha256
```

**Candidato firmado** (requiere GitHub CLI autenticado). Ver la [guía](docs/attested-candidate.md).

```powershell
# Exige procedencia SLSA e inventario CycloneDX
.\Update-SabasSecureDev.ps1 -Target Codex -SignedCandidatePath $CandidateZip -Commit $ApprovedCommit
```

**Rama `main`.** Es cómodo, pero **no verifica la procedencia**.

```powershell
# Descarga la última versión de la rama principal
.\Update-SabasSecureDev.ps1 -Target Codex -Ref main

# Actualiza los cinco destinos con una sola descarga y validación del bundle
.\Update-SabasSecureDev.ps1 -Target @('All', 'Copilot', 'Claude') -Components All -Ref main
```

`All` cubre Codex, Hermes y Antigravity; Copilot y Claude se añaden explícitamente.
El instalador valida el bundle una vez y luego procesa cada destino. Si Hermes no
responde, puedes ajustar temporalmente el límite con
`$env:SABAS_HERMES_COMMAND_TIMEOUT_SECONDS = '30'`; la instalación no queda
esperando indefinidamente y deja un diagnóstico cuando pasa a `DEGRADED`.

## Desinstalación

```powershell
# Codex, retirando el bloque global y el hook
.\Uninstall-SabasSecureDev.ps1 -Target Codex -RemoveGlobalAgentsBlock -RemoveCompletionHook
# Los tres destinos
.\Uninstall-SabasSecureDev.ps1 -Target All -RemoveGlobalAgentsBlock -RemoveCompletionHook
```

- Respalda y coteja por SHA-256 antes de borrar; si algo no coincide, conserva el original.
- No uses copias marcadas como `.partial-…` para restaurar.
- Por defecto, `-Components All` retira los cinco skills base y los dos opcionales instalados por nombre de carpeta, tras verificar la copia de seguridad. Si reutilizas alguno de esos nombres para una copia propia, no uses `All` sin revisar antes los destinos.
- Para retirar solo prepublicación: `.\Uninstall-SabasSecureDev.ps1 -Target Codex -Components Release`.
- `usuario-torpe-qa` solo se elimina con `-RemoveBundledUsuarioTorpe` y si conserva el marcador de instalación del bundle.
- Las skills externas se conservan.
- `-Target Both` equivale a Codex y Hermes.

## Autopruebas

```powershell
# Desde la raíz del bundle; funciona en PowerShell
.\scripts\Test-SabasSecureDev.ps1
```

## Límites

- Un `PASS` **no garantiza** que no haya vulnerabilidades: indica que se ejecutaron los controles aplicables a esa huella.
- Los hooks se ejecutan con tus permisos y pueden salir del sandbox. Revísalos antes de confiar en ellos.
- Las pruebas dinámicas o destructivas, solo en entornos autorizados y sin datos reales.

## Documentación

- [Instalación](INSTALL.md) y [GitHub Copilot / Claude Code](COPILOT.md)
- [Política de seguridad](SECURITY.md) y [arquitectura](SECURITY-ARCHITECTURE.md)
- [Antigravity](ANTIGRAVITY.md) y [VS Code](VSCODE.md)
- [Skills externas](EXTERNAL-SKILLS.md) y [terceros](THIRD_PARTY.md)
- [Eficacia](docs/security-effectiveness.md)
- [Cuotas y continuidad](skills/sabas-efficient-development/references/budgets-and-continuity.md)
- [Revisión antes de entregar](skills/sabas-efficient-development/references/documentation-before-delivery.md)
- [Evidencia ejecutable](skills/sabas-secure-qa/references/executable-evidence.md)
- [Historial de cambios](CHANGELOG.md)

## Licencia

El código y la documentación propios se publican bajo [MIT](LICENSE). Los
componentes externos conservan las licencias y avisos que correspondan;
consulta [THIRD_PARTY.md](THIRD_PARTY.md).
