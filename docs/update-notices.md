# Aviso local de actualizaciones (opt-in)

El setup portable instala un comprobador auxiliar, separado del actualizador y
sin activar las consultas. No consume tokens del asistente, no usa el Stop Hook,
no añade tareas programadas y nunca descarga ni instala actualizaciones.

## Activar, desactivar y posponer

En PowerShell, después de instalar el bundle:

~~~powershell
# Localiza el comprobador local del bundle.
$Notice = Join-Path $HOME '.sabas-secure-development/update-notices/sabas_update_notice.py'
# Activa las consultas para este usuario y equipo.
python -B $Notice --home $HOME enable
# Comprueba manualmente el destino.
python -B $Notice --home $HOME check Codex
# «Ahora no»: silencia el aviso durante siete días.
python -B $Notice --home $HOME postpone
# Desactiva las consultas sin borrar el historial de intentos.
python -B $Notice --home $HOME disable
~~~

Si Windows usa el lanzador Python, sustituye python por py -3. Puedes pasar
Codex, Hermes o Antigravity a check. Sin un recibo verificable, se informa
NOT_VERIFIED; no se presupone la versión de instalaciones anteriores.

## Arranque compatible

Para Codex CLI, inicia el agente mediante este lanzador explícito:

~~~powershell
# Arranca Codex pasando normalmente sus argumentos.
& (Join-Path $HOME '.sabas-secure-development/update-notices/Start-SabasCodex.ps1')
~~~

No cambia el PATH ni el arranque nativo de Codex. Si se usa directamente
codex, no se realiza ninguna comprobación automática. Para Hermes, Antigravity
y Codex IDE utiliza el comando manual check; la integración automática con
estos clientes no está verificada y no se instala. El lanzador limita el
proceso de comprobación a cuatro segundos y continúa si falla.

## Semántica y privacidad

- El estado vive bajo .sabas-secure-development/update-notices, en una carpeta
  identificada localmente por el equipo (machine-id/MachineGuid o hostname
  como fallback). Todos los destinos comparten el bloqueo y el último intento.
- La primera comprobación habilitada, y después la primera a partir de siete
  días, consulta exclusivamente el endpoint público releases/latest de GitHub.
  No hay fallback a main, borradores ni prereleases. Un error o un 404 no
  significa estar al día. No se utilizan tokens, notas de release, credenciales,
  proxies heredados ni redirecciones. En redes que exigen proxy puede no funcionar.
- El intento se persiste antes de HTTP y bajo un bloqueo del sistema. Una
  segunda sesión no espera ni consulta; un reloj atrasado no abre otra ventana.
  La eliminación manual del estado o un cambio del identificador de equipo
  reinicia su historial. Un estado inválido falla sin hacer consultas.
- Al mostrar una actualización se aplica «Ahora no» automáticamente, evitando
  repetir el aviso en cada sesión. El comando postpone reinicia los siete días
  de silencio sin consultar GitHub. Si la misma versión sigue pendiente cuando
  vence el plazo, se vuelve a mostrar. Se usa una pausa común a los destinos.
- El setup registra la versión del bundle de .codex-plugin/plugin.json y una
  huella local de cada skill propia instalada. No confunde versiones de módulos.
  Una mezcla de contenidos que no corresponde al bundle, una instalación
  antigua sin recibo o cambios posteriores se consideran NOT_VERIFIED. Una
  retirada parcial conserva la versión solo si los archivos restantes coinciden;
  una retirada completa no acredita ninguna versión. No se inventarían plugins,
  hooks, skills externas ni proyectos. Los recibos no constituyen una atestación.
- El aviso solo muestra la versión instalada, la disponible y un enlace
  construido a la release oficial. Para instalar voluntariamente utiliza
  [el actualizador existente](../INSTALL.md) y [su modo atestado](attested-candidate.md)
  o un commit y SHA-256 de confianza independiente. No se ejecutan comandos de
  la release. El actualizador no se ha modificado.
- La desinstalación de skills conserva las preferencias y el comprobador
  compartido para otros destinos. Desactiva los avisos si ya no los necesitas.
  La comprobación de huellas invalida los recibos de destinos retirados.

## Evidencia

Las pruebas deterministas del reloj, transporte, procesos concurrentes y
recibos se ejecutan en el self-test existente de Windows y Linux. La ejecución
interactiva real del lanzador y el comportamiento en macOS, Hermes y
Antigravity se mantienen NOT_VERIFIED hasta pruebas específicas del cliente.
No se necesita publicar una release para probar este mecanismo.


### Comprobación local del lanzador sin inferencia

Desde el bundle validado, ejecuta en PowerShell:

~~~powershell
# Comprueba el arranque real y la versión del CLI a través del lanzador.
& .\scripts\Start-SabasCodex.ps1 --version
~~~

El aviso utiliza la preferencia del usuario y su caché compartida: no activa
consultas por sí mismo. La opción --version no envía un turno al modelo.
Comprueba que se muestra la versión del CLI y que no se abre una sesión
de inferencia. Este smoke test local no sustituye la comprobación
interactiva del aviso de una versión superior con un estado de prueba.
No se debe alterar la caché real ni publicar una release para simularla.
