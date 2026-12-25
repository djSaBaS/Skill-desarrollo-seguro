# Aplicaciones Android — Usuario Torpe QA

Aplica esta referencia a una aplicación Android nativa ejecutada en un emulador o dispositivo dedicado de pruebas. No exige URL ni navegador. La auditoría debe observar acciones reales sobre la pantalla y distinguirlas de pruebas de código, API o widgets.

## Alcance y autorización

Antes de iniciar, confirma explícitamente que:

- el paquete, APK, actividad o comando de arranque pertenece a una build local, sandbox o staging autorizado;
- el emulador o dispositivo no contiene cuentas, contactos, fotos, mensajes, pagos ni datos reales;
- está permitido crear, modificar y eliminar solo datos de prueba identificados con `UTQA`;
- las redes, notificaciones, correo, pagos, mapas, almacenamiento compartido y servicios externos están desactivados o en sandbox;
- se puede limpiar el estado de la aplicación, cerrar y volver a abrirla sin afectar a terceros.

Solicita, como mínimo:

- identificador de paquete y actividad inicial, APK/build o comando de arranque;
- emulador o dispositivo, versión de Android, modelo, resolución, densidad y orientación;
- cuentas, roles y credenciales ficticias de prueba;
- herramienta de interacción visible disponible;
- permisos que se pueden conceder o denegar;
- carpeta o mecanismo de fixtures y procedimiento de limpieza;
- alcance funcional y restricciones de accesibilidad o red.

Si no se puede identificar el paquete, la build, el dispositivo o el estado de los datos, marca la cobertura como `NOT_VERIFIED` y pide el dato que falta.

## Preparación segura

Usa `UTQA-AAAAMMDD-HHMMSS` en registros, archivos, carpetas, títulos y valores creados. Antes de explorar:

1. Inicia la build acordada y comprueba el nombre, versión o indicador visible.
2. Verifica que la pantalla pertenece al paquete y dispositivo esperados.
3. Registra orientación, escala, teclado, red y permisos iniciales.
4. Comprueba si hay datos persistentes, almacenamiento local, SQLite, caché o tareas pendientes.
5. Ejecuta una vez el camino correcto mínimo antes de introducir errores humanos.

No uses un dispositivo personal compartido. No rootees, desbloquees el bootloader, desactives Play Protect, falsifiques permisos ni uses datos reales para ampliar la cobertura.

## Interacción real

Usa el control visual del emulador o dispositivo, automatización de accesibilidad, UIAutomator, Appium, Maestro u otro adaptador autorizado. La interacción debe producir un estado visible que pueda observarse y repetirse.

No sustituyas la auditoría por:

- llamadas directas a activities, ViewModels, intents internos o APIs privadas;
- pruebas unitarias, snapshots o inspección del árbol sin acción visible;
- invocaciones directas de endpoints o bases de datos para afirmar que la interfaz funciona;
- una narración de lo que supuestamente habría ocurrido.

Estas fuentes pueden complementar la evidencia después de observar la acción en pantalla, pero no convierten una prueba no ejecutada en una prueba pasada.

## Reconocimiento y camino correcto

Localiza y registra, cuando exista:

- pantalla inicial, navegación, pestañas, menús, diálogos y pantallas del sistema;
- campos, listas, tablas, botones, gestos, estados vacíos y mensajes de validación;
- permisos de cámara, ubicación, notificaciones, almacenamiento u otros recursos;
- teclado virtual, foco, selección de texto, scroll y controles fuera de pantalla;
- indicadores de carga, tareas en segundo plano, notificaciones y enlaces profundos;
- importación, exportación, selección de archivos, cámara, compartir y persistencia.

Completa una vez el flujo principal correctamente y comprueba el resultado visible, el estado persistido autorizado y la posibilidad de volver atrás.

## Escenarios de usuario torpe

Selecciona solo los casos relevantes:

- pulsa dos veces guardar, enviar, eliminar, cancelar o confirmar;
- repite una acción mientras aparece carga, progreso o una respuesta lenta;
- usa campos vacíos, espacios, texto largo, Unicode, emojis, saltos de línea y formatos inválidos;
- pulsa atrás, inicio y aplicaciones recientes en formularios, diálogos y tareas pendientes;
- gira la pantalla, cambia orientación, minimiza y restaura la aplicación;
- cierra y vuelve a abrir la aplicación después de una edición o tarea en curso;
- deniega, concede y revoca permisos de forma controlada y comprueba el feedback;
- alterna red disponible/no disponible solo si el entorno lo permite y verifica recuperación;
- abre enlaces profundos o notificaciones sin seguir el flujo previsto;
- cancela selectores de archivo, comparte un fixture, intenta sobrescribir y usa una ruta inexistente;
- usa teclado, borrado, selección, scroll y gestos sin corregir la entrada automáticamente;
- prueba roles o cuentas ficticias cuando el alcance incluya autorización visible.

No ejecutes cargas masivas, bucles ilimitados, fuerza bruta ni borrados fuera de los fixtures `UTQA`. No mates procesos para fabricar un fallo; si Android termina o suspende la aplicación de forma observable, registra el hecho y vuelve a abrirla mediante el flujo autorizado.

## Sistema y ciclo de vida

Comprueba, cuando sea aplicable:

- que los permisos explican por qué se solicitan y la aplicación se recupera al denegarlos;
- que el teclado no oculta el botón principal ni atrapa el foco;
- que atrás cancela, vuelve o confirma de forma comprensible sin perder datos inesperadamente;
- que rotación, pausa, reanudación, cambio de aplicación y restauración conservan un estado coherente;
- que una notificación o enlace profundo no salta una autorización ni muestra datos de otra cuenta;
- que un `Activity` o diálogo cerrado no deja una operación duplicada, bloqueada o imposible de recuperar;
- que una tarea en segundo plano muestra carga, error, cancelación y resultado real.

## Verificación técnica observable

Registra solo evidencia que puedas observar desde el emulador, dispositivo o herramienta autorizada:

- crash, ANR, cierre inesperado, pantalla en blanco o ventana que no responde;
- traceback o mensaje técnico visible, `logcat` filtrado o salida de la herramienta sin secretos;
- permiso rechazado, notificación, intent o enlace profundo que produce un estado incorrecto;
- diferencias entre el estado visible antes de cerrar y después de reabrir;
- archivo, registro, preferencia o fixture que aparece, cambia o no cambia cuando existe acceso autorizado para verificarlo;
- solicitudes duplicadas, carga infinita o feedback que contradice el resultado observable.

No afirmes que una base de datos, log, push o servicio externo cambió si no tienes acceso real y autorizado para verificarlo. No incluyas tokens, cookies, claves, números de dispositivo ni datos personales en el informe.

## Limpieza

Antes de terminar:

- elimina o restaura únicamente registros, archivos y preferencias identificados con `UTQA`;
- cierra la aplicación y confirma que no quedan diálogos, tareas o procesos auxiliares creados por la prueba;
- revierte permisos, orientación, red simulada y configuración temporal cuando sea seguro;
- lista cualquier fixture, proceso o cambio que no pudo limpiarse;
- conserva las capturas y pasos mínimos antes de retirar la evidencia.

La limpieza no autoriza a borrar almacenamiento compartido, cuentas, archivos de terceros ni el estado de otras aplicaciones.

## Resultado mínimo

El informe debe indicar:

- paquete, build, dispositivo/emulador y versión Android;
- herramienta de interacción y cobertura ejecutada/no ejecutada;
- permisos, orientación, red y roles usados;
- incidencias reproducibles con pasos mínimos, evidencia y severidad;
- datos creados, datos limpiados y limitaciones;
- pruebas de regresión recomendadas para cada hallazgo relevante.
