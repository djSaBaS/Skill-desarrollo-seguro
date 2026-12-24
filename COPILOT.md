# GitHub Copilot y Claude Code

## Instalación personal en Windows, Linux y macOS

Desde el bundle verificado, ejecuta en PowerShell (pwsh en Linux/macOS):

```powershell
# Instala seguridad, eficiencia y lanzamiento para GitHub Copilot.
./scripts/Setup-SabasSecureDev.ps1 -Target Copilot -Components All
# Instala los mismos módulos en Claude Code si lo utilizas.
./scripts/Setup-SabasSecureDev.ps1 -Target Claude -Components All
```

Copilot descubre skills en `~/.copilot/skills/<nombre>/SKILL.md`; Claude Code en `~/.claude/skills/<nombre>/SKILL.md`. El instalador conserva backups, valida el bundle y registra un recibo por destino. No instala extensiones, hooks de Codex/Hermes ni herramientas externas. Para mantener instalaciones anteriores, `-Target All` conserva los tres destinos originales; selecciona Copilot o Claude expresamente.

Actualización: `./scripts/Update-SabasSecureDev.ps1 -Target Copilot -Components All`. Retirada: `./scripts/Uninstall-SabasSecureDev.ps1 -Target Copilot -Components All -RemoveBundledUsuarioTorpe`. Cambia Copilot por Claude si procede. La configuración de cada proyecto se conserva.

## Copilot cloud agent y uso compartido del equipo

Las skills personales de tu PC no se transfieren automáticamente al agente en la nube. Copia las carpetas completas seleccionadas del bundle verificado (incluidos scripts y referencias) a `.github/skills/<nombre>/` en el repositorio de destino. No sobrescribas skills existentes sin revisar diferencias. Para Claude en equipo usa `.claude/skills/<nombre>/`. No dupliques las mismas skills en varias rutas si el asistente ya las descubre. Copilot también reconoce el árbol personal `~/.agents/skills/` compartido con Codex: si ya tienes Sabas allí, actualiza esa copia al mismo bundle o desactiva la ubicación duplicada mediante la configuración del cliente tras revisar su descubrimiento. No borres la copia de Codex automáticamente. Conserva los nombres de las carpetas y licencia.

Integra el bloque de `templates/copilot-instructions.md.snippet` en `.github/copilot-instructions.md` sin borrar instrucciones existentes. Para Claude puedes añadir el bloque equivalente a CLAUDE.md. No se modifica automáticamente ningún repositorio del usuario. Mantén la instrucción global breve: las referencias se cargan solo cuando corresponden. Copilot Code Review puede no disponer de terminal, herramientas externas ni capacidad de persistir configuración; en ese caso informa de la limitación sin inventar comprobaciones.

## Comprobación tras instalar

Abre una sesión nueva de Copilot en modo agente. Busca `/sabas-secure-qa` en el menú de comandos o consulta **Chat: Open Customizations → Skills** de VS Code. Comprueba que se descubre una sola versión efectiva. Invócala primero de forma explícita con un cambio pequeño en un proyecto de prueba y después prueba la selección automática. Revisa la actividad de herramientas: desarrollo y pre-PR no deben iniciar Sonar ni Codex Security. Para comprobar un bloqueo de fusión usa exclusivamente evidencias sintéticas o un PR de prueba, sin fusionar un PR real.

Consulta [Agent Skills en VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills) y [referencia de ubicaciones de GitHub](https://docs.github.com/en/copilot/reference/customization-cheat-sheet).

## Uso diario recomendado

1. Abre el proyecto y utiliza modo agente en Copilot. Pide «Configura Sabas para este proyecto». Selecciona el perfil y las herramientas, sin instalar nada automáticamente.
2. Trabaja con normalidad. No solicites Sonar ni Codex Security hasta la fase final.
3. Pide «Revisa el diff antes de abrir el PR» y proporciona la base real.
4. Pide «Valida la fusión del PR». Si Codex Security está activado pero Copilot no dispone de él, exige evidencia del mismo SHA desde un entorno compatible; no lo sustituye Copilot.
5. Revisa el veredicto explicado y conserva los recibos. Si es `BLOCKED` o `PASS WITH WARNINGS`, exige debajo una sección `Para llegar a PASS` con controles, acciones, comandos y evidencia de cierre; no aceptes un bloqueo sin ruta de remediación. Los hooks de asistentes no son una protección de rama; para una garantía de servidor configura checks obligatorios en GitHub con autorización independiente.

Documentación oficial: [Agent Skills de Copilot](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills), [instrucciones de repositorio](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions), [Claude Code](https://code.claude.com/docs/en/skills).

Estado de verificación: el destino de instalación y la política se prueban mediante fixtures. El descubrimiento y comportamiento real de cada cliente requieren una sesión real; no se declara compatibilidad funcional verificada solo por instalar archivos.
