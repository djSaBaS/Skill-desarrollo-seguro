# Instalación y actualización — Sabas Secure Development

Este bundle combina **Sabas Secure Development V0.7.3** con **Sabas Efficient Development V0.4.1** y soporta:

- OpenAI Codex CLI/IDE;
- Hermes Agent;
- Google Antigravity IDE.

La forma recomendada de trabajar es mediante `Setup-SabasSecureDev.ps1`. El instalador V0.5.4 original se conserva como motor interno probado para Codex/Hermes.

Con `-InstallCompletionHook`, revisa y vuelve a confiar los dos eventos de
[revisión de turno de Codex](docs/codex-turn-review.md).

El [aviso opcional de releases](docs/update-notices.md) se activa expresamente;
no se instala ninguna actualización automáticamente. El lanzador explícito de
Codex CLI es independiente de los hooks, y los otros destinos usan check manual.

## Requisitos

- Windows PowerShell 5.1 o PowerShell 7. El CI cubre Windows y Linux; macOS no está verificado.
- Python 3 (CI: 3.12).
- Git si vas a instalar skills defensivas externas.
- Codex si eliges Codex.
- Hermes Agent si eliges Hermes.
- Google Antigravity IDE si eliges Antigravity.

### Compatibilidad pendiente de prueba nativa

- **macOS — `NOT_VERIFIED`.** En una cuenta o VM desechable de macOS,
  registra las versiones de macOS, PowerShell, Python y Codex. Ejecuta
  `pwsh -NoProfile -File ./scripts/Test-SabasSecureDev.ps1`. Desde un home
  temporal, instala con `Setup-SabasSecureDev.ps1 -Target Codex -Components Security`.
  Abre Codex en un repositorio ficticio y comprueba el descubrimiento con
  `/skills`. Actualiza desde un candidato firmado con el comando de la
  [guía de actualización](docs/attested-candidate.md), coteja la huella de
  los archivos instalados y vuelve a comprobar el descubrimiento.
  Ejecuta `Uninstall-SabasSecureDev.ps1 -Target Codex -Components Security`
  y comprueba en un nuevo proceso que la copia gestionada desaparece y que
  una skill testigo ajena se conserva.
- **Claude Code y GitHub Copilot — `NOT_VERIFIED` en clientes reales.** El instalador incluye los destinos personales `Claude` y `Copilot`; consulta [COPILOT.md](COPILOT.md).
  Para verificar el descubrimiento manual, copia el directorio
  `skills/sabas-secure-qa` del bundle a
  `.claude/skills/sabas-secure-qa` en un repositorio ficticio. Abre Claude
  Code allí y comprueba que ofrece `/sabas-secure-qa`. Sustituye solo esa
  copia con la de otro SHA verificado y comprueba el hash y descubrimiento
  tras reiniciar. Retírala del árbol y vuelve a iniciar Claude Code para
  comprobar que desaparece y que una segunda skill testigo sigue visible.
  [Documentación de skills de Claude Code](https://code.claude.com/docs/en/skills)

## 1. Desbloquear un ZIP descargado

Desde `scripts`:

```powershell
Get-ChildItem -Path ".." -Recurse -File | Unblock-File
```

No es necesario cambiar permanentemente la Execution Policy.

## 2. Instalación recomendada

Desde `scripts`:

```powershell
.\Setup-SabasSecureDev.ps1
```

El selector muestra:

```text
1) Codex
2) Hermes Agent
3) Google Antigravity IDE
4) Todos
```

### Codex

```powershell
.\Setup-SabasSecureDev.ps1 `
    -Target Codex `
    -UpdateGlobalAgents `
    -InstallCompletionHook
```

Con las skills defensivas externas opcionales:

```powershell
.\Setup-SabasSecureDev.ps1 `
    -Target Codex `
    -InstallExternalSkills `
    -ExternalProfile all `
    -UpdateGlobalAgents `
    -InstallCompletionHook
```

### Hermes

```powershell
.\Setup-SabasSecureDev.ps1 -Target Hermes
```

Con skills externas:

```powershell
.\Setup-SabasSecureDev.ps1 `
    -Target Hermes `
    -InstallExternalSkills `
    -ExternalProfile all
```

### Google Antigravity IDE

```powershell
.\Setup-SabasSecureDev.ps1 -Target Antigravity
```

### Todos

```powershell
.\Setup-SabasSecureDev.ps1 `
    -Target All `
    -UpdateGlobalAgents `
    -InstallCompletionHook
```

`-Target All` selecciona los tres agentes; no selecciona los componentes. Las skills externas opcionales siguen instalándose únicamente en Codex/Hermes porque su integración y allowlist fueron validadas originalmente para esos agentes.

## 2.1. Selección de skills por módulo

Si ejecutas `.\Setup-SabasSecureDev.ps1` sin parámetros, primero elegirás
Codex, Hermes, Antigravity o todos; después se abre un segundo selector:

```text
1) Completo: Seguridad + Eficiencia + Lanzamiento
2) Seguridad
3) Eficiencia
4) Lanzamiento / cumplimiento legal y técnico
5) Personalizado (por ejemplo Security,Release)
```

Las cuatro skills de seguridad y soporte no son una única skill gigante:
`Security` agrupa `sabas-secure-qa`, `sabas-threat-model`,
`sabas-security-bootstrap` y `usuario-torpe-qa`.
`Efficiency` instala `sabas-efficient-development`.
`Release` instala `sabas-release-compliance`, con 35 verificaciones
contextuales previas a la publicación.

```powershell
# Instalar solo la skill de lanzamiento.
.\Setup-SabasSecureDev.ps1 -Target Codex -Components Release

# Elegir dos módulos manteniendo independientes sus skills.
.\Setup-SabasSecureDev.ps1 -Target Hermes -Components Security,Release

# Instalar los grupos base en los tres destinos.
.\Setup-SabasSecureDev.ps1 -Target All -Components All

# Actualizar solo la skill de lanzamiento desde GitHub.
.\Update-SabasSecureDev.ps1 -Target Codex -Components Release

# Actualizar Codex, Hermes, Antigravity, Copilot y Claude con una sola descarga/validación.
.\Update-SabasSecureDev.ps1 -Target @('All', 'Copilot', 'Claude') -Components All -Ref main

# Desinstalar solo lanzamiento, dejando seguridad y eficiencia intactos.
.\Uninstall-SabasSecureDev.ps1 -Target Codex -Components Release
```

### Qué significa `-Components All`

| Operación | Selección explícita de `All` | Sin `-Components`, cuando ya pasas `-Target` |
|---|---|---|
| Instalar o actualizar | Seguridad, Eficiencia y Lanzamiento. Añade `ModelAdvisor` o `AiThreatModel` por nombre si los quieres. | Seguridad y Eficiencia |
| Desinstalar | Retira por nombre las cinco skills base y las dos opcionales que encuentre, tras verificar el respaldo. Conserva las externas; el módulo de soporte requiere el opt-in. | Equivale a `All` |

`usuario-torpe-qa` va empaquetada con Seguridad y cubre web, escritorio Python y Android en entornos autorizados. Si ya hay una copia ajena
o personalizada, el instalador no la reemplaza. Para retirar una copia
gestionada se requiere seleccionar Seguridad (o `All`), usar
`-RemoveBundledUsuarioTorpe` y conservar el marcador del bundle.
Para las otras skills se usa el nombre de carpeta: no presupongas que
`All` distingue una copia modificada si utiliza el mismo nombre.
Las opciones de hook y skills externas siguen requiriendo Seguridad.

Los ejemplos usan PowerShell y la notación `.\` del propio intérprete.
En Bash, ejecuta el script mediante `pwsh -File ./scripts/Setup-SabasSecureDev.ps1`
desde la raíz y pasa las opciones tras la ruta. Windows y Linux están
cubiertos por CI; macOS no está verificado.

La nueva skill de lanzamiento no certifica cumplimiento legal. Es un
preflight documentado, con controles aplicables/no aplicables y evidencia.
Su checklist es original: el reel vinculado menciona 35 comprobaciones,
pero no muestra la lista íntegra en su descripción.

## 3. Qué hace el setup portable

Para Codex/Hermes:

1. delega en `Install-SabasSecureDev.ps1`, que conserva las validaciones y discovery V0.5.4;
2. instala/actualiza también `sabas-efficient-development`;
3. conserva backups antes de reemplazar la copia anterior;
4. en Codex, normaliza `hooks.json` a UTF-8 sin BOM;
5. en Codex, compara por SHA-256 `sabas_secure_stop.py` instalado contra la copia auditada del bundle;
6. en Hermes, vuelve a contrastar `hermes config path`, `HERMES_HOME` y `HERMES_PLUGINS_DEBUG` para que `sabas-efficient-development` termine en el mismo home que el runtime realmente escanea.

Para Antigravity:

1. ejecuta `Test-SabasSecureDev.ps1` antes de copiar;
2. instala las Agent Skills propias en la ruta global oficial;
3. conserva las copias de `usuario-torpe-qa` que no pueda verificar como administradas y sin cambios;
4. no instala hooks ni plugins fuera del mecanismo de Agent Skills.

### Modelo opcional de amenazas de agentes

```powershell
.\Setup-SabasSecureDev.ps1 -Target Codex -Components AiThreatModel
.\Uninstall-SabasSecureDev.ps1 -Target Codex -Components AiThreatModel
```

Puedes usar también Hermes o Antigravity. `All` sin extras no lo instala:
selecciona `All,AiThreatModel` si quieres combinarlo con el bundle estable.
Actualiza el módulo con la misma opción `-Components AiThreatModel`.
La skill añade una sección al modelo existente si se solicita; no activa
hooks, permisos de herramientas ni escáneres.

## 4. Actualización segura desde GitHub

Desde `scripts`, la vía recomendada fija el commit completo aprobado y el
SHA-256 del **ZIP de código fuente** esperado, recibido por un canal de
confianza independiente. No calcules el hash de la misma descarga y lo
reutilices como si fuera de confianza.

```powershell
.\Update-SabasSecureDev.ps1 -Target Codex -Commit $ApprovedCommit -ExpectedSha256 $TrustedSourceZipSha256
```

Se verifica el ZIP antes de extraerlo y se ejecuta
`Setup-SabasSecureDev.ps1 -Action Update` después de validar la estructura.
Selecciona `Codex`, `Hermes`, `Antigravity` o `All` según corresponda.
Conserva las opciones de hook y de bloque global solo si las necesitas.

Para seguir la rama móvil en modo Community:

```powershell
.\Update-SabasSecureDev.ps1 -Target Codex -Ref main
```

Este modo no verifica procedencia. Para una distribución controlada puedes
usar el [candidato firmado](docs/attested-candidate.md) con
`-SignedCandidatePath <ZIP interno> -Commit <SHA completo aprobado>`.
Requiere GitHub CLI autenticado y no se combina con `-Ref` ni con
`-ExpectedSha256`. El actualizador no cambia a Community ante un fallo.

## 5. Desinstalación segura

Antes de borrar cada skill administrada, plugin Hermes o archivo del hook
Codex, se cotejan las rutas relativas y el SHA-256 de los archivos con su
respaldo. Ante una discrepancia se conserva el original. Una copia que no
llegó a verificarse puede quedar marcada como `.partial-…` y no debe usarse
para restaurar. No se siguen enlaces dentro del elemento respaldado.
Cierra otras sesiones que puedan modificar estos archivos: la comprobación
no bloquea editores externos ni hace transaccional toda la desinstalación.

El desinstalador cubre Codex, Hermes y Antigravity. Con `-Components All`
(valor por defecto) retira las cinco skills base:
`sabas-secure-qa`, `sabas-threat-model`, `sabas-security-bootstrap`,
`sabas-efficient-development` y `sabas-release-compliance`. También retira
`sabas-model-advisor` y `sabas-ai-threat-model` si están instaladas.
Para retirar solo Release Compliance, elige `-Components Release`.
`usuario-torpe-qa` requiere su marcador y una opción explícita; las skills
externas se conservan.

| Destino | Raíz donde se busca `sabas-release-compliance` |
| --- | --- |
| Codex | `~/.agents/skills/` |
| Hermes | `<HERMES_HOME efectivo>/skills/` |
| Antigravity IDE | `~/.gemini/config/skills/` |

### Codex

```powershell
.\Uninstall-SabasSecureDev.ps1 `
    -Target Codex `
    -RemoveGlobalAgentsBlock `
    -RemoveCompletionHook
```

### Hermes

```powershell
.\Uninstall-SabasSecureDev.ps1 -Target Hermes
```

### Antigravity

```powershell
.\Uninstall-SabasSecureDev.ps1 -Target Antigravity
```

### Todos

```powershell
.\Uninstall-SabasSecureDev.ps1 `
    -Target All `
    -RemoveGlobalAgentsBlock `
    -RemoveCompletionHook
```

`Both` se mantiene por compatibilidad con versiones anteriores y equivale a Codex + Hermes. `All` incluye Codex + Hermes + Antigravity.

La desinstalación es conservadora:

- crea backup antes de retirar componentes propios;
- elimina `sabas-efficient-development`, `sabas-secure-qa`, `sabas-threat-model` y `sabas-security-bootstrap` del destino seleccionado;
- no elimina skills defensivas externas;
- solo elimina `usuario-torpe-qa` con `-RemoveBundledUsuarioTorpe` y cuando existe su marcador de propiedad;
- en Codex, `-RemoveCompletionHook` filtra únicamente la entrada Sabas de `hooks.json` y conserva hooks ajenos;
- `hooks.json` se lee como bytes con UTF-8 estricto y se escribe como UTF-8 sin BOM, evitando corrupción de caracteres no ASCII en Windows PowerShell 5.1;
- en Hermes, el home se resuelve con la misma prioridad de evidencia que el instalador, dejando que discovery real gane sobre rutas stale.

## 6. Codex

### Skills

Ruta global:

```text
~/.agents/skills/
├── sabas-efficient-development/
├── sabas-secure-qa/
├── sabas-threat-model/
├── sabas-security-bootstrap/
└── usuario-torpe-qa/
```

### Instrucciones globales

Con `-UpdateGlobalAgents` se actualiza el bloque administrado dentro de:

```text
$CODEX_HOME/AGENTS.md
```

Cuando existe un `AGENTS.override.md` efectivo, el instalador V0.5.4 mantiene también allí el gate para que el override no lo desactive accidentalmente.

### Stop Hook

Con `-InstallCompletionHook`:

```text
$CODEX_HOME/hooks/sabas_secure_stop.py
$CODEX_HOME/hooks.json
```

Codex mostrará un aviso porque los hooks pueden ejecutarse fuera del sandbox. Eso es correcto: revisa siempre el comando antes de confiar.

El setup portable añade dos controles:

- `hooks.json` se reescribe como UTF-8 **sin BOM**, evitando el error `expected value at line 1 column 1` observado con un JSON creado por Windows PowerShell 5.1;
- el SHA-256 del hook instalado debe coincidir con `scripts/SabasSecureStopHook.py` del bundle.

Después de instalar:

```text
/skills
/hooks
```

Comprueba que el hook apunta a:

```text
$CODEX_HOME/hooks/sabas_secure_stop.py
```

## 7. Hermes Agent

El motor V0.5.4 mantiene su resolución adaptativa del home mediante:

- `hermes config path`;
- `HERMES_HOME`;
- discovery con `HERMES_PLUGINS_DEBUG`;
- `%LOCALAPPDATA%\hermes` en Windows;
- fallback histórico `~/.hermes`.

El setup portable reutiliza esas mismas señales después del instalador core y no considera `hermes config path` definitivo cuando `HERMES_PLUGINS_DEBUG` demuestra que el runtime está escaneando otro home.

Instala:

```text
<HERMES_HOME efectivo>/
├── skills/
│   ├── sabas-efficient-development/
│   ├── sabas-secure-qa/
│   ├── sabas-threat-model/
│   ├── sabas-security-bootstrap/
│   └── usuario-torpe-qa/
└── plugins/
    └── sabas-secure-development/
```

Verifica:

```powershell
hermes plugins list --plain --no-bundled
```

y, cuando lo soporte tu versión:

```powershell
hermes config get agent.verify_on_stop
```

La integración puede quedar `DEGRADED` si una versión concreta de Hermes no carga el plugin; las skills siguen instalándose.

Todas las llamadas nativas de Hermes tienen un límite de 30 segundos por defecto.
Puedes cambiarlo para una ejecución concreta entre 1 y 300 segundos:

```powershell
$env:SABAS_HERMES_COMMAND_TIMEOUT_SECONDS = '45'
.\Update-SabasSecureDev.ps1 -Target @('All', 'Copilot', 'Claude') -Components All
```

Si una llamada supera el límite, el instalador termina esa integración, conserva
la copia del plugin bajo el home resuelto, escribe `hermes-plugin-diagnostic.txt`
en el backup de la ejecución y muestra `Hermes security integration status: DEGRADED`.
Codex, Antigravity, Copilot y Claude continúan sin quedar bloqueados por Hermes.

## 8. Google Antigravity IDE

La documentación oficial actual de Antigravity usa:

```text
~/.gemini/config/skills/<skill-folder>/SKILL.md
```

para skills globales y:

```text
<workspace>/.agents/skills/<skill-folder>/SKILL.md
```

para skills del proyecto.

El setup instala globalmente:

```text
~/.gemini/config/skills/
├── sabas-efficient-development/
├── sabas-secure-qa/
├── sabas-threat-model/
├── sabas-security-bootstrap/
└── usuario-torpe-qa/
```

Antigravity aplica divulgación progresiva: al iniciar una conversación conoce nombre/descripción de las skills y carga el contenido completo cuando una resulta relevante.

Esta integración no instala el Stop Hook de Codex ni el plugin de Hermes.

Consulta [ANTIGRAVITY.md](ANTIGRAVITY.md) para detalles y la diferencia con Antigravity CLI.

## 9. usuario-torpe-qa

La actualización es conservadora y se aplica en Codex, Hermes, Antigravity, Copilot y Claude:

- Una instalación nueva de Sabas registra la identidad de la copia y una huella
  de los archivos que instaló.
- En una actualización, solo se reemplaza una copia administrada que coincide
  con su huella registrada; se conserva un respaldo de la versión anterior.
- Si no hay un registro verificable, es una copia antigua o hay cambios
  locales, se conserva todo el directorio y se indica el motivo. No se
  completan archivos auxiliares de una instalación externa a escondidas.
- Ninguna instalación autoriza por sí misma pruebas destructivas.

## 10. Skills defensivas externas

`-InstallExternalSkills` se mantiene para Codex/Hermes.

El origen y commit se encuentran fijados en `EXTERNAL-SKILLS.lock.json`. No se instala el catálogo ofensivo completo.

Perfiles:

- `web`;
- `api`;
- `devsecops`;
- `all`.

Para Antigravity el setup portable no copia automáticamente estas skills externas. Primero deben revisarse para ese runtime.

## 11. Autopruebas

Ejecuta:

```powershell
.\Test-SabasSecureDev.ps1
```

La batería valida tanto el núcleo existente como la capa portable:

- manifiesto e integridad;
- plugin Hermes;
- fingerprints;
- regresiones de discovery Windows;
- ruta oficial de Antigravity;
- setup/actualizador/desinstalador;
- presencia de la reparación UTF-8 sin BOM;
- documentación básica de la skill eficiente.

GitHub Actions añade dos pruebas reales sobre Windows PowerShell 5.1:

- `Invoke-HermesInstallerSmoke.ps1`, que fuerza una discrepancia entre `hermes config path` y el home confirmado por `HERMES_PLUGINS_DEBUG` y exige que la skill eficiente siga el home de discovery;
- `Invoke-UninstallerSmoke.ps1`, que valida `-Target All`, la retirada de `sabas-efficient-development` en los tres runtimes y la preservación de un hook ajeno con caracteres Unicode en `hooks.json` sin reintroducir BOM.

## 12. Backups

Las instalaciones existentes se conservan antes de reemplazarlas.

El motor V0.5.4 usa:

```text
~/.sabas-secure-development/backups/<fecha>/
```

El wrapper portable añade:

```text
~/.sabas-secure-development/backups/portable-<fecha>/
```

El desinstalador usa:

```text
~/.sabas-secure-development/backups/uninstall-<fecha>/
```

## 13. Instalador V0.5.4 directo

`scripts/Install-SabasSecureDev.ps1` sigue disponible para compatibilidad y para las pruebas existentes de Codex/Hermes.

Para nuevas instalaciones se recomienda **`Setup-SabasSecureDev.ps1`**, porque además:

- incluye `sabas-efficient-development`;
- soporta Antigravity IDE;
- repara el BOM de `hooks.json`;
- verifica el hash del hook.

## 14. Diagnóstico Hermes

```powershell
.\Diagnose-Hermes.ps1
```

Muestra versión, perfil, ruta efectiva y discovery sin leer `.env`, claves o contenido de configuración sensible.

### Asesor de modelos (experimental)

Instalación explícita: `./scripts/Setup-SabasSecureDev.ps1 -Target Codex -Components ModelAdvisor`.
Si también quieres el bundle estable, selecciona `-Components All,ModelAdvisor`.
La opción `All` sin ese nombre no instala el asesor. Actualiza con la misma
selección; la desinstalación completa sí lo retira. Consulta
[contrato y ejemplos](optional-skills/sabas-model-advisor/README.md).


## Copilot y Claude Code

Usa `Setup-SabasSecureDev.ps1 -Target Copilot -Components All` (o `-Target Claude`). Selecciona esos destinos explícitamente; All conserva los destinos anteriores. La instalación no activa hooks externos ni escáneres. Para uso en repositorios compartidos y cloud agent consulta [COPILOT.md](COPILOT.md). El perfil se configura por proyecto, no por instalación.
