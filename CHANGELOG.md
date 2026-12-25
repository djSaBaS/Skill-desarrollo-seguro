# Changelog

## V0.7.5 — Correcciones de compatibilidad y diagnóstico del actualizador

- Registra la hora de inicio y final y la duración de la descarga/verificación, extracción/validación y cada destino instalado.
- Muestra el tiempo total incluso cuando una fase falla, manteniendo la limpieza de la carpeta temporal.
- Evita que los marcadores de temporización de los fixtures internos contaminen la salida de una actualización real.
- Guarda los scripts PowerShell con BOM UTF-8 para conservar los acentos en Windows PowerShell 5.1.
- Añade regresiones para la codificación de los scripts y la supresión controlada del timing interno.

## V0.7.3 — En preparación: soporte de aplicaciones Android

- Actualiza `usuario-torpe-qa` a 1.2.0 para auditar aplicaciones Android nativas en emuladores o dispositivos dedicados de pruebas.
- Añade confirmación de seguridad, escenarios de permisos, orientación, ciclo de vida, teclado, enlaces profundos, notificaciones, red, crashes y ANR.
- Mantiene la exigencia de interacción real y prohíbe presentar llamadas directas a APIs, pruebas unitarias o simulaciones narrativas como auditoría visible.
- Registra la cobertura Android como `NOT_VERIFIED` cuando falten paquete, build, dispositivo o adaptador real.

## V0.7.2 — En preparación: actualización por lote y timeout Hermes

- Permite pasar varios destinos a `Update-SabasSecureDev.ps1`, descarga y valida el bundle una sola vez y reutiliza esa validación en cada destino.
- Añade un timeout configurable para las llamadas nativas de Hermes; un `plugins enable` bloqueado termina el proceso, conserva el plugin copiado y deja estado `DEGRADED` con diagnóstico.
- Añade regresión Windows para un comando Hermes bloqueado y documenta la actualización conjunta de Codex, Hermes, Antigravity, Copilot y Claude.

## V0.7.1 — En preparación: recuperación de Codex Security diff

- Diagnostica el rechazo del modo diff como fallo del lanzador/plugin cuando la inspección confirma un worktree Git válido.
- Documenta `CODEX_SECURITY_GIT`, el reinicio requerido del cliente y la prohibición de modificar o simular `.git` para eludir el error.
- Define el escaneo Standard oficial con cero findings como fallback separado, manteniendo el diff en `NOT_VERIFIED` y el bloqueo cuando la política exige cobertura exacta.
- Obliga a incluir `Para llegar a PASS` después de `BLOCKED` o `PASS WITH WARNINGS`, con acciones, comandos y evidencia; añade rutas locales para verificar `gitleaks`, `semgrep`, `trivy`, `osv-scanner` y `pip-audit`.

## V0.7.0 — En preparación: perfiles adaptables y Copilot

- Conserva los marcadores históricos en inglés y presenta el veredicto explicado en español.
- Incorpora perfiles personal, interno y público, más política estricta, configuración explícita v2 y migración de valores v1.
- Separa desarrollo, apertura de PR, fusión y publicación explícita; Sonar y Codex Security no se solicitan durante desarrollo ni pre-PR.
- Las herramientas desactivadas no aplican; las activadas sin evidencia final bloquean la fusión.
- Añade puntuación ponderada por perfil, vinculada a la huella y política, sin sustituir el gate ni certificar por sí sola resultados de terceros.
- Añade destinos personales Copilot y Claude para instalación, actualización, retirada y recibos. Mantiene el significado anterior de All.
- Documenta las instrucciones ligeras de Copilot y las rutas de skills de proyecto; no instala herramientas ni hooks externos sin autorización.
- Evita generar bytecode dentro del paquete al ejecutar los scripts nuevos sin -B; prueba regresión real del manifiesto.
- Añade pruebas del ciclo de instalación, actualización selectiva y desinstalación de Copilot en el runner Windows existente; mantiene el peso de herramientas obligatorias si se intenta excluirlas.
- Actualiza compatibilidad declarada de las skills auxiliares estables, opcionales y de soporte.
- Impide excluir controles obligatorios, exige referencias de evidencia para aprobados/avisos y añade regresiones de ámbito, huella, árbol sucio y metadatos.
- Separa la recomendación local de fusión de la protección efectiva de GitHub; documenta activación voluntaria de rulesets sin modificar permisos o reglas.
- Añade pruebas de perfiles, migración, fases, normalización, bloqueos y compatibilidad. Verificación real de clientes Copilot/Claude y evidencia externa pendiente.
- Añade una referencia de desarrollo para ISO/IEC 27001:2022 e ISO/IEC 5055:2021 sin confundir alineación técnica con certificación.

## V0.6.16 — En preparación

- `usuario-torpe-qa` 1.1.0 admite auditorías reales de GUIs de escritorio Python, además de web y WordPress, con referencia específica para Tkinter y otros toolkits.
- Detecta adiciones, modificaciones y retiradas de controles en el índice, el árbol y diffs con base explícita.
- Amplía las señales de ejecución, AJAX público y superficies de compilación o código versionado.
- Expone cobertura parcial del clasificador y sus motivos, incluso en riesgo bajo.
- Identifica el origen y archivo de las señales sin mezclar ejemplos documentales con código.
- El hook rechaza recibos ambiguos, avisa sin bloquear fuera de Git y pide revisión si la cobertura es parcial.
- Reserva RELEASE para peticiones explícitas y limita las excepciones trazables a 90 días sin eximir bloqueos.
- Hace explícita la activación para Arduino, C++ y CMake y unifica el estado NOT_VERIFIED.
- Define el cierre BLOCKED si el mismo control sigue bloqueado tras dos intentos consecutivos.
- Limita la autoprueba SEC-AGENT a la verificación interna del bundle.

## V0.6.14 — Corrección de instalación en macOS

- Normaliza la ruta temporal de la autoprueba del diagnóstico de Codex.
- Cubre TMPDIR simbólico sin alterar el runtime del hook ni sus permisos.

## V0.6.13

- Añade aviso local de releases estables, opt-in, con caché semanal compartida,
  bloqueo de procesos, recibos por destino y aplazamiento reversible.
- Añade un lanzador explícito de Codex CLI y comprobación manual para los otros
  destinos, sin cambiar el actualizador ni el Stop Hook.
- Incluye pruebas deterministas de reloj, transporte, recibos y concurrencia.
- Añade un diagnóstico local de descubrimiento y confianza de los hooks mediante
  hooks/list, sin turnos de modelo ni escrituras de confianza.
- Verifica la confianza persistente y el recordatorio de cierre en Codex CLI
  0.175.0 para Windows. La prueba con 0.154.0 en el perfil original sigue pendiente.

- Añade referencias oficiales de PHP, Python y Arduino para consulta según el stack afectado.
- Registra disponibilidad, actividad, procedencia y avisos públicos del pin de skills externas.
- Documenta el resultado del contrato simulado y los pasos para verificar macOS y Claude Code.
- Registra la prueba de eventos nativos de Codex con un proveedor local de respuestas fijas y la retirada del hook.
- Documenta decisiones del autorizador en un ensayo local con modelo y los límites de la comparación.

## V0.6.12 — Evidencia y controles para código generado

- Define el registro mínimo por control, cómo degradar a NOT_VERIFIED y cuándo invalidar evidencia.
- SEC-GEN concreta la revisión de dependencias, fronteras y salidas sensibles.
- Eficiencia 0.4.1: exige causa o flujo de verificación compartidos y separa los R3/R4 fuera de alcance.
- Amplía el contrato simulado de agentes sin añadir jobs ni afirmar cobertura de un modelo real.

## V0.6.11 — Guía de enrutamiento e instalación

- Añade criterios de activación, perfiles aplicables y ejemplos de R0–R4.
- Aclara versiones independientes, selección de componentes y retirada de copias gestionadas. No cambia los valores por defecto.

## V0.6.10 — Base del turno en el recordatorio de Codex

- La instalación optativa registra `UserPromptSubmit` y `Stop`. Si HEAD cambia, la revisión de cierre usa la base de ese turno.
- Avisa si falta el clasificador, la base para un diff vacío o el recibo tras el recordatorio; permite comunicar BLOCKED sin huella solo en NOT_VERIFIED.
- La huella liga el ámbito al recibo textual. No prueba la ejecución de controles ni convierte el hook en barrera.

## V0.6.9 — Árbol limpio sin riesgo asignado

- Un ámbito sin diff no emite R0 ni una huella; usa una base Git aprobada para revisar cambios ya commiteados.
- Seis casos de regresión cubren alcance Git, instrucciones, dependencias, plantillas PHP y señales de entrada. Las pruebas clasifican texto inerte; no ejecutan PHP.

## V0.6.8 — Señales operativas de agentes

- Distingue prompts, agentes, skills y conectores operativos de la documentación y los fixtures.
- Aclara que el clasificador da una profundidad de revisión, no un hallazgo ni evidencia de que se ejecutaron pruebas.

## V0.6.7 — Alcance verificable del clasificador

- Distingue Git no verificado, ámbito limpio y cambios; permite revisar commits desde una referencia base aprobada.
- Amplía señales de instrucciones, dependencias, plantillas PHP y código C++/Arduino. Un método de base de datos no se clasifica como ejecución de shell por su nombre.
- Documenta Antigravity en Secure QA, lectura selectiva en FAST y límites de la huella.

## Sin publicar — Licencia del repositorio

- Añade MIT para el código y la documentación propios y mantiene las condiciones de terceros.

## Sin publicar — Inicio rápido y desinstalación

- README reordenado e inventario de componentes actualizado.
- La guía y la regresión de retirada identifican Release Compliance en los tres destinos; no cambia el comportamiento del desinstalador.

## V0.6.6 — Modelo de agentes, deuda e historial

- Módulo optativo Sabas AI Threat Model 0.1.0, activado por separado y ligado al modelo existente y SEC-AGENT.
- Release Compliance 0.3.0 añade registro de deuda, historial reproducible y vencimiento de excepciones sin nota ni permiso automático.
- Perfiles acotados de WordPress, Laravel y SaaS multi-tenant.

## V0.6.5 — Compatibilidad con informes reales

- Trivy: los controles aprobados ya no se cuentan como hallazgos; las excepciones se registran aparte y no se confunden con verificaciones superadas.
- Compatibilidad comprobada con informes locales reales de Gitleaks, Semgrep, Trivy config y Trivy fs en datos ficticios.

## V0.6.4 — Evidencia ejecutable de seguridad

- Normaliza informes JSON de escáneres estáticos con huella de informe, alcance y commit; no convierte la falta de evidencia ni la ausencia de hallazgos en un PASS.
- SEC-AGENT añade casos reproducibles y sin efectos externos para comprobar denegaciones y operaciones legítimas.

## V0.6.3 — Actualización de copias gestionadas y candidato firmado

- El actualizador verifica procedencia SLSA e inventario CycloneDX del ZIP atestado antes de extraerlo, sin retroceder a Community.
- `usuario-torpe-qa` se actualiza solo cuando la copia administrada coincide con su huella; se preservan copias externas, antiguas sin registro y modificaciones locales.

## V0.6.2 — Respaldo verificado al desinstalar

- Comprueba rutas, directorios y SHA-256 antes de retirar skills administradas, el plugin Hermes y el archivo del hook Codex.
- Las pruebas simulan copias incompletas, errores de contenido y cambios en el original; la retirada se detiene sin borrar el componente afectado.

## Sin publicar — Sabas Release Compliance 0.2.1

- Informe con recuento por estado de los 35 controles y bloqueos separados, sin puntuación global.
- Documentación prioriza actualizaciones verificables y destaca atestaciones y amenazas de agentes.

## Sin publicar — Evidencia de la versión 0.6.1

- Línea base de validación, casos observados y método prospectivo de eficacia.
- Verificación independiente de las dos atestaciones del ZIP del candidato y del inventario asociado.

## V0.6.1 — Recuperación y controles para agentes

- Preparación de cada skill en una carpeta temporal; recuperación de la versión previa si falla la sustitución.
- Flujo manual de candidato atestado con GitHub, inventario CycloneDX con identificador estable y verificación independiente; no publica releases automáticamente.
- SEC-AGENT añade controles de autoridad y procedencia para entradas, herramientas, memoria y skills. Threat Model 0.5.5 exige referencias de evidencia por amenaza.

## Sin publicar — Sabas Release Compliance 0.2.0

- Recibos de publicación ligados a los bytes y commit del candidato, con perfiles Community y firmado.
- Guía de selección de SAST, secretos, dependencias, licencias, SBOM y procedencia sin ejecutar ni publicar nada por defecto.

## Sin publicar — Recuperación de la configuración de hooks

- Instalador, reparación y desinstalador comparten bloqueo y edición atómica de hooks.json; si el archivo cambió durante la operación, se preserva el existente.
- Se conserva una copia exacta y se rechazan configuraciones truncadas, vacías o UTF-16. Se prueba el guardado de Unicode y la edición concurrente en el CI existente.

## Sin publicar — Actualización verificada

- El actualizador admite commit completo y SHA-256 del ZIP proporcionado de forma independiente, validado antes de extraer o ejecutar código.
- Se documentan límites de confianza y la diferencia entre Community, integridad verificada y firma futura.

## Sin publicar — Sabas Model Advisor 0.1.0 experimental

- Rescatado el asesor offline como módulo optativo fuera del paquete predeterminado.
- Validación del inventario y los datos ausentes, salida explícita de incertidumbre y pruebas en la batería existente. No cambia modelos, no calcula tokens o precios ni desactiva controles.

## V0.6.0 — Archivos, login y código generado

- `SEC-FILE`: lista blanca por contenido, regeneración de imágenes, separación de código/configuración y controles de lectura y escritura.
- `SEC-AUTH`: contrato de entrada, autenticación/autorización en servidor y evidencia de HTTPS y sesiones en el entorno real.
- `SEC-GEN`: revisión de límites de confianza, dependencias y permisos, con pruebas que no anulan el control que pretenden verificar.
- `SEC-EDGE` y `SEC-BUILD`: acceso al origen, vistas previas y caché privada; separación entre CI sin privilegios y publicación, con verificación de procedencia cuando corresponda.
- El clasificador conserva rutas Git Unicode y eleva configuración de perímetro, dependencias, archivos de instrucciones activos y secretos de entorno de Workers; la huella distingue cambios solo en el índice de Git.
- Las referencias se cargan solo cuando aplican. Sin nuevos escáneres, dependencias ni trabajos de CI.

## Unreleased — Documentación y diagnóstico de CI

- Efficient Development 0.4.0: revisión de README, docs, changelog, versión, manifiestos y comentarios antes de commits y PRs.
- Diagnóstico local de bloqueos de Actions y timeouts de Cloudflare; comparación de minutos previstos y observados para el mismo job.

## Unreleased — Presupuesto de CI y continuidad

- Efficient Development 0.3.0: previsión de minutos por job/matriz, diagnóstico de cuota antes de reintentar, y puntos de reanudación por sesión/semana.
- Calculadora local sin credenciales ni efectos externos; conserva obligatorios y distingue el saldo desconocido.

## Unreleased — Five production security control families

- Reforzados los cinco controles SEC-ENV, SEC-PROD, SEC-RATE, SEC-ROW y SEC-SESS
  en `sabas-secure-qa`, con pruebas negativas, evidencia y bloqueo por riesgo.
- Secretos en `.env` privado del servidor, fuera de `public_html`, ignorado
  por Git, sin filtración a compilaciones y sin lectura de valores por el agente.
- Gestión de secretos de producción, cuotas por IP/cuenta con proxy confiable,
  aislamiento por fila en MySQL/MariaDB y caducidad real de sesiones.
- El módulo de lanzamiento revisa los mismos controles sin duplicar análisis;
  cobertura documental no equivale a prueba de una aplicación concreta.


## Unreleased — Modular installer + release compliance

- Añadida la skill independiente `sabas-release-compliance` con un checklist
  propio de 35 comprobaciones de prepublicación, evidencia y alcance legal.
- El instalador interactivo pregunta primero por IA y después por módulos:
  Seguridad, Eficiencia, Lanzamiento, Completo o Personalizado.
- La selección `-Components` también se transmite al actualizador y al
  desinstalador; los comandos heredados con `-Target` siguen instalando
  Seguridad + Eficiencia por defecto.
- La nueva checklist no se atribuye al creador del reel, cuya descripción
  pública no incluye los 35 puntos detallados.


## Bundle update 2026-09-15 — Sabas Efficient Development V0.2.0 + Antigravity

- Añade `sabas-efficient-development` V0.2.0 con **Scope Compiler** para convertir peticiones amplias en lotes pequeños y verificables antes de usar herramientas.
- Reutiliza hallazgos existentes de SonarQube, CI, tests, linters y revisiones, evitando por defecto scans completos duplicados, subagentes paralelos, procesos largos en segundo plano y suites globales prematuras.
- Añade soporte portable para **Google Antigravity IDE** mediante Agent Skills en la ruta global oficial `~/.gemini/config/skills/` y `.agents/skills/` por workspace.
- Añade `scripts/Setup-SabasSecureDev.ps1` como nuevo entrypoint recomendado para instalar/actualizar Codex, Hermes, Antigravity o los tres destinos.
- Añade `scripts/Update-SabasSecureDev.ps1` para descargar una referencia pública del repositorio oficial y ejecutar el setup en modo `Update` desde una carpeta temporal.
- Mantiene `Install-SabasSecureDev.ps1` como motor probado de Codex/Hermes para conservar discovery, backups, plugin Hermes, skills externas y gates V0.5.4.
- El setup portable instala también `sabas-efficient-development` en Codex y en el home efectivo de Hermes.
- Corrige la incompatibilidad observada entre Windows PowerShell 5.1 y Codex: `hooks.json` se normaliza a UTF-8 **sin BOM** después de la instalación para evitar `expected value at line 1 column 1`.
- Verifica por SHA-256 que `sabas_secure_stop.py` instalado en Codex sea byte a byte idéntico a la copia auditada incluida en el bundle.
- Añade autopruebas para impedir reintroducir la ruta antigua de Antigravity, perder la reparación UTF-8 sin BOM o romper el actualizador portable.
- Añade `ANTIGRAVITY.md` y actualiza README, INSTALL, VSCODE, SECURITY y la documentación propia de `sabas-efficient-development`.
- La integración Antigravity es deliberadamente declarativa: instala Agent Skills, pero no instala el Stop Hook de Codex, el plugin de Hermes, MCPs ni hooks adicionales.
- Corrige la resolución portable de Hermes para que `HERMES_PLUGINS_DEBUG`/discovery real pueda ganar frente a un `hermes config path` o `HERMES_HOME` stale, evitando que `sabas-efficient-development` termine en un perfil que el runtime no está escaneando.
- Amplía `Uninstall-SabasSecureDev.ps1` con destinos `Antigravity` y `All`, conserva `Both` por compatibilidad y retira también `sabas-efficient-development` de Codex/Hermes/Antigravity.
- Endurece la retirada del Stop Hook: `hooks.json` se lee como bytes con UTF-8 estricto, conserva hooks ajenos y se escribe como UTF-8 sin BOM, evitando corrupción silenciosa de texto no ASCII en Windows PowerShell 5.1.
- Añade smoke tests Windows para la discrepancia config/discovery de Hermes y para la desinstalación conjunta, incluida la preservación de Unicode en hooks ajenos.

## V0.5.4

- Corrige el falso estado `DEGRADED` observado con Hermes Agent v0.20.0: la tabla Rich de `hermes plugins list` puede truncar `sabas-secure-development` como `sabas-secure-devel…` aunque el plugin esté realmente `enabled`.
- Usa `hermes plugins list --plain --no-bundled` como comprobación primaria de discovery/estado cuando la CLI lo soporta; la tabla con debug queda como evidencia secundaria y para detectar plugins built-in.
- Acepta como evidencia adicional un `plugins enable` con código 0 y mensaje inequívoco `already enabled`/`enabled`, evitando falsos negativos por formato visual de consola.
- Añade una marca `.sabas-managed-plugin.json` para acreditar propiedad del plugin en futuras actualizaciones/desinstalaciones.
- Limpia de forma conservadora copias antiguas del plugin Sabas en homes Hermes alternativos únicamente cuando puede demostrar que son copias gestionadas por Sabas; siempre crea backup antes de retirarlas.
- El smoke test Windows reproduce expresamente la regresión real: salida gráfica truncada con `…` y salida `--plain --no-bundled` con el nombre completo.
- Mantiene la política de no conceder `--allow-tool-override`; los hooks Sabas no necesitan sustituir herramientas built-in de Hermes.

## V0.5.3

- Corrige `NativeCommandError` en Windows PowerShell 5.1 cuando Hermes escribe mensajes informativos/debug por `stderr` aunque termine correctamente con código 0.
- Todas las llamadas Hermes que capturan salida pasan por `Invoke-SabasNativeCapture`, que decide por el **exit code real** y trata `stdout/stderr` como datos, no como excepciones.
- El wrapper restaura `ErrorActionPreference`, variables de entorno temporales y codificación después de cada proceso para no contaminar la sesión de PowerShell.
- Añade un preflight `Native stderr compatibility probe` que reproduce `stderr + exit code 0` en la propia sesión de Windows **antes de modificar Codex/Hermes**.
- Intenta usar UTF-8 durante llamadas nativas para evitar mojibake en mensajes modernos de Hermes.
- `Diagnose-Hermes.ps1` usa la misma estrategia tolerante a stderr.
- El smoke test de Windows ahora obliga a la CLI Hermes simulada a escribir mensajes DEBUG por `stderr` con código 0, reproduciendo exactamente la regresión observada antes de permitir un PASS de CI.
- Añade autopruebas estáticas que impiden reintroducir capturas directas `@(& hermes ... 2>&1)` en el instalador principal.
- Las autopruebas desactivan la escritura de bytecode (`sys.dont_write_bytecode`) para no crear `__pycache__` que invalide `MANIFEST.sha256` al reinstalar desde la misma carpeta.

## V0.5.2

- Sustituye la suposición de una única ruta Hermes por resolución adaptativa: `hermes config path`, `HERMES_HOME`, discovery real con `HERMES_PLUGINS_DEBUG`, `%LOCALAPPDATA%\hermes` y fallback Windows heredado `~\.hermes`.
- Si discovery confirma un home distinto al inicialmente calculado, autocorrige el destino y replica allí las skills propias antes de instalar dependencias externas.
- Cambia la activación del plugin: detecta capacidades con `hermes plugins -h`, intenta `enable`, ejecuta discovery debug y reintenta `enable` una vez si el catálogo se refresca después.
- El plugin resuelve su propio HERMES_HOME a partir de `__file__`, evitando que una diferencia entre layouts Windows rompa la localización de `security_context.py`.
- Mantiene un `plugin.yaml` deliberadamente mínimo (`name`, `version`, `description`) para maximizar compatibilidad con releases antiguas.
- La integración Hermes deja de abortar toda la instalación ante incompatibilidades de plugin: continúa en modo `DEGRADED` y guarda `hermes-plugin-diagnostic.txt` sin leer secretos.
- Los fallos de red/upstream al instalar las 20 skills externas quedan aislados y se reportan explícitamente como `FAILED` sin borrar el núcleo ya instalado.
- Endurece `pre_tool_call`: usa `block` como contrato mínimo cross-version tanto para operaciones catastróficas como para comandos sensibles y rutas de secretos/configuración; las operaciones legítimas bloqueadas se ejecutan manualmente tras revisión.
- `pre_verify` se registra de forma tolerante: una versión de Hermes que aún no conozca ese hook no rompe la carga completa del plugin.
- Intenta activar el plugin oficial `security-guidance` cuando discovery demuestra que la versión instalada lo ofrece.
- Añade `Diagnose-Hermes.ps1` para versión, perfil, config path, capacidades y plugin discovery.
- Amplía las autopruebas para evitar regresiones en rutas Hermes, `plugins doctor`, manifiesto y contrato del Tool Guard.
- Mantiene UTF-8 con BOM en scripts PowerShell para Windows PowerShell 5.1.

## 0.4.2

- Corrige la validación del campo `name` de skills externas para Windows PowerShell 5.1, eliminando una expresión regular con escape incompatible que provocaba `ParserError`.
- Añade un preflight con el parser nativo de PowerShell sobre todos los `.ps1` del paquete antes de modificar Codex.
- Evita que un error sintáctico en un instalador auxiliar pueda dejar una instalación parcialmente aplicada.
- Mantiene intactos el lockfile, el commit fijado y el allowlist defensivo de skills externas.

## 0.4.1

- Corrige el arranque del validador en Windows PowerShell 5.1/entornos donde `py.exe` abría el REPL interactivo (`>>>`) en lugar de recibir `validate_bundle.py`.
- Sustituye la combinación de splatting + argumento posicional por invocaciones explícitas `py -3 <script>` / `python <script>`.
- No cambia la política de seguridad, el lockfile externo ni el comportamiento de los gates de V0.4.

## 0.4.0

- El veredicto final queda ligado a `SABAS_SECURITY_FINGERPRINT`, una SHA-256 del estado actual del cambio; cualquier modificación posterior invalida el recibo del gate.
- El instalador ejecuta el validador del bundle antes de modificar `$HOME/.agents` o `CODEX_HOME`.
- `usuario-torpe-qa` pasa a tener una copia de soporte autosuficiente con perfiles, catálogo, WordPress y plantillas; si ya existe, solo se completan auxiliares ausentes sin sobrescribir la versión del usuario.
- El perfil externo recomendado por el instalador principal pasa a `all`: 20 skills defensivas allowlisted, no el catálogo completo.
- El hook Stop corrige la lectura del esquema estructurado de `security_context.py`, respeta `CODEX_HOME` en POSIX y escribe `hooks.json` mediante reemplazo controlado.
- El desinstalador puede retirar de forma selectiva el bloque AGENTS, el hook y solo la copia demostrablemente administrada de `usuario-torpe-qa`, preservando configuración ajena.
- El validador comprueba también la copia de soporte y sintaxis Python sin generar bytecode.
- Integración preferente con Codex Security oficial cuando está disponible, sin convertirlo en dependencia de la extensión IDE.
- Nuevo guardrail opcional `Stop` basado en hooks de Codex para exigir una pasada de seguridad en cambios R2+ antes de cerrar.
- Marcador machine-readable `SABAS_SECURITY_VERDICT` para coordinar el hook con el orquestador sin falsos PASS.
- Instalador global compatible con `CODEX_HOME`.
- Tratamiento explícito de `AGENTS.override.md`: el gate se añade también al override no vacío para evitar que la prioridad global lo deje inactivo.
- Merge conservador de `hooks.json`, backup previo y requisito documentado de revisión/confianza del hook.
- El instalador externo lee commit y allowlists exclusivamente desde `EXTERNAL-SKILLS.lock.json`, eliminando doble fuente de verdad.
- Nuevo plugin `sabas-secure-development` con tres skills enfocadas.
- Nuevo modelo de riesgo R0–R4 y modos FAST/STANDARD/DEEP/RELEASE.
- Nuevo modelo de amenazas persistente por repositorio.
- Baseline práctico alineado con OWASP ASVS 5.0.0.
- Gate de seguridad con veredicto PASS / PASS WITH WARNINGS / BLOCKED.
- Distinción entre findings introducidos, afectados y preexistentes.
- Aceptación de riesgo formal, trazable y con expiración.
- Supply-chain pinning de las skills externas a un commit concreto.
- Perfiles de instalación externa web/api/devsecops/all.
- Inventario determinista del repositorio mediante `security_context.py`.
- Validador de estructura del bundle mediante `validate_bundle.py`.
- Integración reforzada con `usuario-torpe-qa` sin duplicar esa skill.
- Política de retest y pruebas de regresión para vulnerabilidades corregidas.
- Política específica para secretos: redactar, eliminar y rotar si fueron reales.
- Revisión de historial de Git cuando exista indicio de secreto versionado.
- Controles de supply chain, lockfiles, SBOM y CI según riesgo.
- Detección de archivos nuevos no versionados para que el gate no dependa de haber ejecutado `git add`.
- Escalado R4 ante patrones de credenciales literales sin exponer el valor detectado.
- Escalado R3 específico para acceso SQL y sinks DOM sensibles en contenido añadido.
- `EXTERNAL-SKILLS.lock.json` como fuente machine-readable de commit y allowlists externas.
- Validación previa de nombres de skills externas antes de modificar la instalación local.
- Metadatos `.sabas-source-lock.json` para conservar procedencia y commit por skill externa.
- Protección frente a reemplazo silencioso de skills externas de otra procedencia; requiere `-Force`.
- Limpieza garantizada del clon temporal externo incluso cuando una validación falle.
- Ruta de instalación diferenciada para VS Code/Codex IDE: skills locales directas, sin depender del soporte de plugins de la extensión.

## 0.2.0

- Primera integración de seguridad defensiva con `usuario-torpe-qa`.
- Routing de skills web y externas.
- Checklist de seguridad y gate básico Critical/High.
