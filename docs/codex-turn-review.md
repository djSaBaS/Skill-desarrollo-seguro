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

Si el ámbito no se pudo verificar, `BLOCKED` sin huella comunica que
la revisión no se pudo completar; no concede un PASS. Si falta el
clasificador o no hay recibo válido tras un recordatorio, el hook emite
un aviso sin crear ciclos de cierre.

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
