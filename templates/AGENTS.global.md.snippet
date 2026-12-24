<!-- SABAS-SECURE-DEVELOPMENT:START -->
## Secure development gate

- Para cualquier creación, modificación, refactorización o revisión de código ejecutable, aplica `sabas-secure-qa` antes de considerar el trabajo terminado.
- Omite el gate únicamente para cambios puramente documentales, de texto o formato sin impacto ejecutable.
- Usa la clasificación de riesgo R0-R4 de la skill y permite que escale automáticamente el modo de revisión.
- Autenticación, autorización, roles, permisos, sesiones, recuperación de contraseña, administración, APIs sensibles, subida/descarga de archivos, SQL, webhooks, pagos, secretos, criptografía, multi-tenant, CI/CD y ejecución de comandos son cambios de alto riesgo y no deben cerrarse con una revisión rápida.
- No consideres `herramienta no disponible` como `sin vulnerabilidades`; marca esa comprobación como `NOT_VERIFIED`.
- No des por finalizado un cambio que introduzca o afecte un finding Critical/High sin corregir, salvo aceptación de riesgo explícita y trazable según `sabas-secure-qa`.
- Un secreto real detectado bloquea el cierre hasta eliminarlo del código y documentar su rotación cuando haya podido quedar expuesto.
- Añade una prueba de regresión para cada vulnerabilidad corregida cuando sea técnicamente razonable.
- Lee la política del proyecto y la fase. No inicies Sonar ni Codex Security durante desarrollo ni pre-PR. Antes de fusionar o publicar exige solo herramientas activadas; las desactivadas no aplican y las activadas sin evidencia bloquean la fusión.
- Ejecuta `usuario-torpe-qa` para flujos de interfaz relevantes únicamente en local, sandbox o staging autorizado y respetando su confirmación obligatoria.
- La auditoría de `usuario-torpe-qa` se ejecuta antes de corregir sus hallazgos; después el orquestador puede corregir y repetir las pruebas.
- Antes de una entrega a producción, ejecuta el modo `RELEASE` de `sabas-secure-qa`.
- Cuando el gate se haya ejecutado para el cambio actual, vuelve a ejecutar `security_context.py`, termina con exactamente un `SABAS_SECURITY_VERDICT: PASS`, `PASS WITH WARNINGS` o `BLOCKED` y añade `SABAS_SECURITY_FINGERPRINT: <gate_fingerprint>` con la huella recién calculada; si el código cambia después, esa huella queda invalidada y el gate debe reevaluarse.
- Presenta el veredicto en español (APTO, APTO CON AVISOS o BLOQUEADO), con motivo, hallazgos y resolución. Conserva los marcadores de máquina y sus valores históricos en inglés sin duplicarlos.
- Después de `SABAS_SECURITY_VERDICT: BLOCKED` o `SABAS_SECURITY_VERDICT: PASS WITH WARNINGS`, añade `Para llegar a PASS` con cada control pendiente, causa, acción concreta, comando/paso, evidencia requerida y condición exacta para emitir `PASS`. Nunca dejes un bloqueo o aviso sin instrucciones ejecutables.
<!-- SABAS-SECURE-DEVELOPMENT:END -->
