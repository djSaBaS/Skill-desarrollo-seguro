# Documentación antes de cada commit y PR

Aplica a los cambios que prepara el agente. Lee primero las convenciones del
proyecto (por ejemplo `AGENTS.md` y `CONTRIBUTING.md`). No escribas en archivos
ajenos solo para que parezca que hubo revisión.

## Antes de registrar el commit

1. Revisa el diff y, si usas staging, también `git diff --cached`. Identifica
   lo que cambió para usuarios, desarrolladores y operadores.
2. Actualiza en el **mismo lote** la documentación que ya no describe la
   realidad: README para uso, instalación y configuración; docs/API para
   contratos; guía de despliegue o recuperación para cambios operativos; notas
   de seguridad/privacidad si cambian permisos o tratamiento de datos.
   Incluye migración o rollback si el cambio lo necesita.
3. Anota cambios relevantes en `CHANGELOG.md` o donde lo indique el proyecto.
   Antes de cada commit verifica la versión, pero no la incrementes solo por
   hacer un commit. Cuando corresponda un incremento según la política del
   proyecto, sincroniza la fuente de versión, los metadatos distribuidos y los
   textos que anuncian esa versión. Recalcula manifiestos o hashes si el
   proyecto los usa para empaquetar. No publiques etiquetas o releases sin
   autorización.
4. Lee el código modificado como si fueras quien lo mantiene después. Usa
   nombres claros y comenta el **porqué**: invariantes, supuestos, límites,
   orden delicado, decisiones de seguridad, formatos externos y casos borde.
   Para APIs públicas, documenta entradas, salidas, errores y efectos cuando
   no sean evidentes. Borra comentarios obsoletos. No repitas lo que ya dice
   una asignación o un bucle, ni uses un comentario para ocultar código confuso.
5. Comprueba que enlaces, ejemplos y comandos coinciden con el diff, y que
   no hay secretos ni datos reales. Ejecuta las pruebas exigidas y no apuntes
   como pasadas las omisiones o verificaciones pendientes.

## Antes de abrir o actualizar un PR

Repasa el diff **completo respecto a su base**. Resume qué cambió y por qué,
qué README/docs/versión se tocaron (o por qué no aplica), cómo se comprobó y
qué falta. Si cambió el SHA o la base, verifica de nuevo lo afectado. Usa estas
líneas como lista breve, no como un informe separado obligatorio:

- Documentación: actualizada / no aplica porque …
- Versión y distribución: sin incremento / actualizada en …
- Verificación: pruebas ejecutadas …; pendiente …
- Operación o migración: no aplica / instrucciones en …

Ejemplo de comentario útil: «Conservamos la ventana anterior hasta que el
proveedor valide la nueva; si falla la publicación, la app sigue usando el
último feed correcto». Ejemplo redundante: «Incrementa el contador» junto a
`contador += 1`.
