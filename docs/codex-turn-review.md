# Revisión de commits durante un turno de Codex

Al instalar o actualizar con `-InstallCompletionHook`, se registran
`UserPromptSubmit` y `Stop` en la configuración de Codex. Revisa y confía
ambas entradas según tu cliente; instalar no equivale a otorgar confianza.
La desinstalación con `-RemoveCompletionHook` retira ambos handlers y
conserva los de terceros, incluso en grupos compartidos.

El primer evento captura HEAD, si existe, usando la sesión, el turno y
el repositorio para identificar la base. Guarda solo el SHA en el área
local de Codex, bajo un nombre derivado; no guarda mensajes ni código.
Una captura válida caduca a las 24 horas y se eliminan registros caducados
de forma oportunista. Si HEAD cambia al cerrar, el hook usa `--base`
para revisar el diff neto, incluso cuando el árbol está limpio. Si no
cambia, se conserva el ámbito de cambios pendientes. Sin base válida,
no acredita el historial commiteado.

El recibo admite un solo veredicto y, cuando existe, una sola huella del
ámbito. Un turno sin cambios o fuera de Git solo recibe un aviso
`NOT_VERIFIED`. En Git, la cobertura parcial (`truncated=true`) solicita
revisión aunque el riesgo observado sea bajo o el estado sea `NO_CHANGES`.
Un único `BLOCKED` con la huella disponible comunica que el ámbito sigue
sin verificarse. Si falta el clasificador o el recibo tras un recordatorio,
el hook avisa y evita ciclos de cierre.

El hook es **un recordatorio**, no una barrera de seguridad. La huella
identifica el estado y ámbito revisados, no demuestra que se ejecutaron
pruebas. No reconstruye estados intermedios que se deshicieron, no
cubre otros repositorios y no sustituye un gate obligatorio de CI.
Se requiere un cliente que emita el mismo `session_id` y `turn_id`
en ambos eventos. La compatibilidad nativa real depende del cliente.
Consulta las definiciones de
[UserPromptSubmit](https://github.com/openai/codex/blob/142cc38efcfeaf5fe46a4856ee42996d47e2c2b7/codex-rs/hooks/src/events/user_prompt_submit.rs)
y [Stop](https://github.com/openai/codex/blob/142cc38efcfeaf5fe46a4856ee42996d47e2c2b7/codex-rs/hooks/src/events/stop.rs).

## Evidencia en Windows del 10 de diciembre de 2026

Se instaló el bundle del commit `11908205cf856fa83ef44bbe439f7b74ec11c50a`
con `Setup-SabasSecureDev.ps1 -Target Codex -Components Security -InstallCompletionHook`
en un perfil temporal. Se comprobó el hash del script instalado y las dos
entradas de `hooks.json`. En otro perfil temporal,
`Uninstall-SabasSecureDev.ps1 -Target Codex -Components Security -RemoveCompletionHook`
retiró las dos entradas, el script y la skill gestionada.

Codex CLI 0.154.0 ejecutó turnos nativos con un proveedor local que daba
respuestas fijas. Para esos turnos se habilitaron por invocación únicamente
los handlers previamente comprobados. Se conservó el sandbox de solo
lectura y el proveedor de prueba creó el commit benigno en el repositorio
ficticio entre el inicio del turno y su primera respuesta.

- Con el nuevo commit y el árbol limpio, se creó la base de turno y el
  recordatorio de cierre incluyó el SHA inicial exacto. Codex pidió una
  segunda respuesta al proveedor local.
- En el turno siguiente de la misma sesión, con el árbol limpio, se
  observó una base al HEAD vigente y una única respuesta.
- Fuera de Git, el recibo `PASS` sin huella provocó el recordatorio de
  ámbito no verificable y una segunda respuesta. Con `BLOCKED` sin
  huella el turno concluyó tras una sola respuesta.
- Con el clasificador ausente, el turno también concluyó tras una sola
  respuesta. La presentación del aviso en el cliente sigue
  `NOT_VERIFIED`. En la prueba directa
  `python -B tests/test_stop_turn_baseline.py`, el handler sí devolvió
  los avisos esperados para clasificador ausente, cierre tras recordatorio
  y `BLOCKED` sin ámbito verificable.

La confianza persistente concedida por `/hooks` y la comparación con un
modelo real tienen estado `NOT_VERIFIED`. Las respuestas fijas comprobaron
la integración de los eventos y el contrato de cierre.


## Repetición posterior con confianza persistente (10 de diciembre de 2026)

La repetición de la prueba local con la confianza normal del cliente no
capturó el HEAD inicial ni el del turno siguiente, y no produjo el
recordatorio esperado. La prueba interactiva de avisos no se completó.
La confianza persistente, la ejecución nativa de esa repetición y los
avisos del cliente permanecen NOT_VERIFIED. No es evidencia de un PASS
ni basta para atribuir la causa al script.

Existen informes upstream compatibles con estos síntomas: [#40247](https://github.com/openai/codex/issues/40247) (persistencia en Windows),
[#46210](https://github.com/openai/codex/issues/46210) (omisión de hooks
sin diagnóstico, incluso con reproducciones en 0.154.0) y
[#49399](https://github.com/openai/codex/issues/49399) (identidad por
posición). Son hipótesis, no una confirmación de la causa de este caso.

### Diagnóstico local sin consumo de modelo

Desde la misma PowerShell, usa el mismo CODEX_HOME aislado y repositorio
ficticio que empleaste al confiar manualmente ambos eventos en /hooks.
Cierra el cliente interactivo primero, para comprobar un proceso nuevo.
No reinstales ni reordenes los hooks entre la revisión y esta prueba.

~~~powershell
# Comprueba el perfil explícito de la prueba y la versión local del CLI.
if (-not $env:CODEX_HOME) { throw 'Set the previously reviewed isolated CODEX_HOME first.' }
codex --version
# Desde el repositorio ficticio, consulta el catálogo del cliente.
python -B 'C:\ruta\al\bundle\scripts\Diagnose-CodexHooks.py' --home $env:CODEX_HOME --cwd (Get-Location).Path
~~~

En Windows, si Codex se instaló mediante un shim npm y no hay codex.exe
en PATH, añade --codex con la ruta del ejecutable nativo de esa instalación.
No se ejecutan hooks, no se escribe confianza y no se inicia un turno.
El diagnóstico usa initialize, initialized y hooks/list del app-server
local; no emite config/batchWrite ni solicitudes de inferencia. Usa
exclusivamente el perfil ficticio sin credenciales de producción.

- Los dos eventos deben aparecer una vez, habilitados y con trust=trusted.
- runtime_matches_bundle debe ser true. discovery_and_trust=PASS únicamente
  acredita descubrimiento y confianza en este proceso, no ejecución.
- Si no pasa, revisa el CODEX_HOME, la ruta efectiva, la persistencia tras
  cerrar el TUI y la posible incidencia del cliente; no omitas la revisión
  de confianza ni edites los hashes manualmente.
- Si pasa, repite el loopback_probe.py --committed --repeat previamente
  preparado en el mismo perfil. Exige base_reminder=true y
  snapshots_at_new_head > 0, además de la visualización de los avisos
  de cliente. No se debe consumir cuota de inferencia si la prueba usa
  el proveedor fijo de loopback.

El diagnóstico tiene pruebas sintéticas. La compatibilidad comprobada
en un cliente real se limita a las combinaciones que se documentan a
continuación. El hook es un recordatorio y el control obligatorio de
publicación sigue en CI.

### Contraste con Codex CLI 0.175.0 en Windows

Se descargó el [ZIP oficial de 0.175.0](https://github.com/openai/codex/releases/tag/rust-v0.175.0)
y se verificó su SHA-256 antes de extraerlo. Se utilizó un perfil temporal
nuevo y el instalador de SABAS 0.6.13. El diagnóstico confirmó inicialmente
un handler habilitado y sin confianza para cada evento. Tras revisarlos y
autorizarlos en la interfaz del cliente, un proceso nuevo reconoció
ambos como `trusted` y confirmó que el script instalado coincidía con el
bundle.

Sin omitir el control de confianza, el loopback nativo verificó la captura
del HEAD inicial, el aviso con el SHA exacto tras un commit con árbol
limpio y una captura al nuevo HEAD en el siguiente turno. Un recibo
`PASS` con ámbito no verificable provocó otra respuesta y un aviso
`NOT_VERIFIED` en el protocolo de cliente. Con `BLOCKED` sin huella,
el turno cerró en una sola respuesta y el cliente registró el aviso de
ámbito no verificable. En una sesión interactiva con el clasificador
ausente se mostró el aviso de que la revisión seguía `NOT_VERIFIED`.
Las respuestas de las pruebas procedían de un proveedor fijo en loopback.

La prueba acredita esta combinación de Windows, CLI y perfil. La
persistencia en el perfil original con 0.154.0 sigue `NOT_VERIFIED`.
Cambiar de versión y de perfil en la misma prueba no identifica por sí
solo la causa del fallo anterior.

Contrato consultado: [protocolo hooks/list de Codex 0.154.0](https://github.com/openai/codex/blob/rust-v0.154.0/codex-rs/app-server-protocol/src/protocol/v2/plugin.rs).
