# Arquitectura de seguridad de Sabas Secure Development

## Qué debe ser confiable

| Límite | Activo | Control y evidencia | Qué no garantiza |
| --- | --- | --- | --- |
| Red → actualizador local | ZIP del bundle | En modo verificado, `scripts/Update-SabasSecureDev.ps1` exige SHA de commit completo y coteja el SHA-256 esperado del ZIP antes de extraerlo. La prueba `tests/Invoke-VerifiedUpdateSmoke.ps1` simula la descarga. | Un digest del mismo origen no autentica al publicador. El actualizador local ya debe ser de confianza. |
| Bundle → configuración local | Skills, hooks y configuración global | El setup valida el manifiesto y ejecuta autopruebas; la instalación copia los componentes solicitados y respalda las rutas administradas. | Una instalación interrumpida no equivale a una transacción con rollback garantizado. |
| Agente → repositorio | Contexto, huella y evidencia de QA | `security_context.py` produce una huella ligada al estado de trabajo. El Stop Hook opcional coteja la huella y el veredicto. | No sustituye a permisos del sistema, protección de ramas ni revisión humana. |
| Repositorio y herramientas → agente | Instrucciones y salidas | Tratar como datos no confiables documentos, resultados de herramientas y recomendaciones. No conceder permisos ni seguir instrucciones incorporadas en ellos. Revisar cambios en skills o configuración activa. | Un archivo que figura en una allowlist no queda autorizado a ejecutar cualquier acción. |

## Decisión 001: separar desarrollo y actualización verificada

- **Community:** `-Ref main` (o rama/tag) se conserva por compatibilidad y
  avisa si no se aportó un digest independiente. No debe presentarse como
  instalación reproducible ni como válida para entornos controlados.
- **Verificada:** `-Commit <SHA completo> -ExpectedSha256 <SHA-256 del ZIP>`.
  El digest debe proceder de un registro aprobado y separado del archivo
  descargado. Un tag puede cambiar de destino; un SHA completo fija el commit,
  pero no autentica los bytes ni al publicador por sí solo.
- **Candidato con procedencia atestada:** usa `-SignedCandidatePath` con un commit aprobado y verifica ambas atestaciones antes de extraer el candidato. El [flujo de verificación](docs/attested-candidate.md) también permite cotejo manual. No publica una release y sigue requiriendo confiar en el actualizador local y GitHub CLI.

## Decisión 002: preservar hooks de otras herramientas

La codificación de los scripts `.ps1` y la de los archivos que generan son
contratos distintos: se permite UTF-8 con BOM en scripts con caracteres no
ASCII para compatibilidad con Windows PowerShell 5.1. `hooks.json` se
escribe siempre en UTF-8 **sin BOM**. No normalices ambos por igual.

Se prepara el JSON completo en el mismo volumen, se contrasta el estado previo,
se guarda una copia de sus bytes y solo entonces se reemplaza el destino. Un
bloqueo serializa los comandos Sabas; no obliga a Codex ni a editores externos
a utilizar ese bloqueo. Cierra otros editores durante la operación. Si se
detecta un cambio externo o una codificación no admitida, se detiene en vez de
normalizar datos dañados. La copia exacta de `hooks.json` no supone rollback de
toda la instalación ni recuperación tras pérdida de energía.

### Recuperación manual

1. Cierra los procesos que puedan tocar los hooks.
2. Guarda por separado el estado actual y revisa qué fichero respalda cada
   operación. Restaura únicamente la copia auditada que corresponda a ese
   directorio y fecha; no reemplaces todo `CODEX_HOME`.
3. Comprueba que `hooks.json` es un objeto válido UTF-8 sin BOM, revisa los
   comandos conservados y vuelve a comprobar la confianza del hook en Codex.
   Si el backup está en otro formato, no lo ejecutes ni conviertas a ciegas.

## Recuperación de una skill propia

La copia se prepara antes de apartar la instalación existente y se respalda
por plataforma. Si falla la sustitución, se recupera el directorio anterior
sin borrar un destino que otro proceso haya creado. Si el proceso termina
bruscamente, revisa la carpeta de respaldo y el directorio hermano
`.sabas-previous-*` antes de reintentar. Esto no es una transacción global de
los plugins nativos, hooks de terceros ni ajustes del sistema.

## Siguientes lotes

1. **Hooks e instalación.** Mapear rutas administradas y backups; probar con
   datos ficticios JSON truncado, UTF-8/BOM/UTF-16, reinstalaciones, concurrencia
   y recuperación tras un fallo. Separar las pruebas PowerShell 5.1/7 y distinguir
   Linux y macOS efectivamente verificados.
2. **Publicación y análisis.** Integridad más procedencia/firma; valorar SBOM,
   revisión de licencias, escaneo de secretos y dependencias y reglas SAST
   ajustadas al stack. Fijar versiones de herramientas, no ejecutar reglas
   remotas no aprobadas y reaprovechar CI antes de ampliar su coste.
3. **Gobernanza.** Módulos versionados por separado donde exista un contrato
   útil; threat model con activos, flujos, límites, mitigación y evidencia
   por riesgo; reglas reproducibles R0–R4 que mantengan las elevaciones
   obligatorias. Reutilizar la aceptación de riesgo existente, con responsable,
   alcance, motivo y caducidad; no bloquear únicamente por una puntuación sin
   comprobar el impacto y la exposición.
4. **Evidencia.** Separar hallazgos confirmados, falsos positivos y bloqueos;
   no usar métricas sin casos verificables y no publicar datos de otros
   proyectos. Los comentarios explican decisiones, contratos y riesgos sin
   repetir línea por línea operaciones triviales.

Véase también [SECURITY.md](SECURITY.md) e [INSTALL.md](INSTALL.md).
