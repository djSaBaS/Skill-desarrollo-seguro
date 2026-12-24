# Integración con Codex Security oficial

## Objetivo

Usa Codex Security como una capa adicional de alta calidad cuando esté disponible. No sustituye las comprobaciones deterministas de secretos, dependencias, tests, baseline manual ni `usuario-torpe-qa`.

## Condición obligatoria de ejecución

Esta referencia solo se usa en pre_merge o release explícito y si Codex Security está activado en la política. En desarrollo/pre_pr no se invoca ni se exige. Si está desactivado, NO APLICA. Si está activado pero la herramienta o evidencia no está disponible en fase final, NO VERIFICADO y BLOQUEADO para fusionar. Las recomendaciones R0-R4 siguientes solo se aplican después de comprobar estas condiciones.

## Detección

Antes de intentar usar esta capa, comprueba si la sesión expone las skills/comandos del plugin oficial Codex Security. No inventes disponibilidad.

Capacidades relevantes documentadas por OpenAI:

- revisión de cambios/diff para detectar regresiones de seguridad;
- escaneo estándar del repositorio;
- escaneo profundo para revisiones de mayor profundidad;
- triage y remediación de findings.

La extensión IDE puede no exponer plugins aunque las skills personales de este bundle sí estén disponibles. Si la capa oficial no está accesible en la superficie actual, registra `NOT_VERIFIED`. Si está activada y es fase final, bloquea la fusión hasta obtener evidencia verificable desde una superficie compatible.

## Routing recomendado

### R0/R1 — FAST

No invoques Codex Security únicamente por rutina. Usa pruebas y revisión focalizada.

### R2 — STANDARD

Si la revisión de cambios oficial está disponible y el diff toca lógica ejecutable relevante, úsala como segunda opinión después de entender el diff.

### R3 — DEEP

Prefiere la revisión oficial de cambios sobre el diff actual, además de las comprobaciones específicas del stack. Valida manualmente cualquier finding antes de bloquear o corregir.

### R4 — DEEP estricto y RELEASE explícito

Cuando esté disponible y el alcance lo permita:

1. usa revisión de cambios para regresiones introducidas por el diff;
2. usa escaneo de repositorio para cobertura más amplia;
3. usa deep scan para componentes críticos, revisiones preproducción de alto riesgo o cuando el threat model indique superficie compleja;
4. correlaciona findings con SAST/SCA/secret scanning y evidencia de runtime;
5. no copies severidades ciegamente: reclasifica por impacto y alcanzabilidad reales.

## Evitar duplicación inútil

- Si Codex Security ya produjo un finding confirmado, no ejecutes cinco skills externas equivalentes salvo que aporten evidencia distinta.
- Mantén Gitleaks/secret scanning, SCA y tests deterministas aunque exista un análisis por modelo.
- Usa skills externas específicas para cubrir huecos concretos: BOLA, mass assignment, JWT, CORS, supply chain, etc.
- Usa `usuario-torpe-qa` para comportamiento real, estados, recuperación y mal uso; Codex Security no sustituye esa perspectiva dinámica.

## Tratamiento del resultado

Cada finding oficial debe pasar por el mismo sistema de `CONFIRMED`, `HIGH-CONFIDENCE`, `POTENTIAL`, `FALSE-POSITIVE` o `NOT_VERIFIED` del orquestador.

Un informe limpio de Codex Security no demuestra ausencia de vulnerabilidades. Registra la capa como ejecutada y continúa con las comprobaciones obligatorias del modo seleccionado.

## Fallo del lanzador en modo diff

El lanzador oficial puede rechazar un repositorio válido con el mensaje
`Review changes requires a non-bare Git worktree with a resolvable HEAD`.
No atribuyas ese mensaje al repositorio si la inspección previa del mismo
target devuelve `isGit=true`, `isWorktree=true`, `hasHead=true` y
`reviewChangesSupported=true`.

En Windows, antes de abrir o reiniciar el cliente, fija el Git confiable fuera
del checkout y vuelve a intentar el modo diff con la base y el HEAD exactos:

```powershell
$git = (Get-Command git.exe -ErrorAction Stop).Source
[Environment]::SetEnvironmentVariable('CODEX_SECURITY_GIT', $git, 'User')
```

El cliente debe reiniciarse después de cambiar esa variable para que el
proceso persistente del plugin la herede. No modifiques `.git`, no conviertas
el checkout en bare y no fabriques un diff alternativo. Si un clon limpio con
`.git` de directorio pasa la inspección y el lanzador sigue devolviendo el
mismo error, registra un defecto del lanzador/plugin, conserva la evidencia
del diagnóstico y deja la revisión diff en `NOT_VERIFIED`.

### Fallback oficial Standard

Cuando el modo diff siga bloqueado por ese defecto, ejecuta el escaneo
Standard oficial sobre el mismo checkout y commit, si la política lo permite,
y registra su identificador, ámbito, SHA y resultado. Un Standard completado
con cero findings es una capa adicional válida de cobertura del repositorio,
pero no convierte la revisión exacta del diff en verificada ni debe describirse
como “diff limpio”.

El recibo debe separar explícitamente ambos controles:

- `codex_security_standard`: `PASS` con la evidencia del escaneo Standard y
  sus cero findings.
- `codex_security_diff`: `NOT_VERIFIED`, con el error literal del lanzador,
  el resultado positivo de la inspección del checkout y la referencia al
  Standard usado como fallback.

Si la política exige la revisión exacta del diff para R3/R4, pre-merge o
release, el fallback Standard no despeja el bloqueo: conserva `BLOCKED` o el
PR en draft hasta repetir el diff desde un cliente reiniciado o una superficie
compatible. Si la política no exige el diff exacto, el fallback puede cerrar la
capa externa como `PASS WITH WARNINGS`, siempre que el informe mantenga la
limitación y no oculte el `NOT_VERIFIED`.
