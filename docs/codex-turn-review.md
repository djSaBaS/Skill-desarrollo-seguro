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
