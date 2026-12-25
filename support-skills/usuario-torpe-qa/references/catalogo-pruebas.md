# Catálogo de pruebas — Usuario Torpe QA

Selecciona únicamente escenarios aplicables al flujo real. Evita cargas masivas, bucles ilimitados y cualquier comportamiento que pueda convertirse en denegación de servicio.

## Entradas y validación

- Vacío total y campos obligatorios omitidos.
- Espacios iniciales/finales y solo espacios.
- Longitudes 0, 1, máximo permitido, máximo + 1 y texto razonablemente largo.
- Caracteres Unicode, acentos, emojis y signos habituales.
- Formatos plausibles pero inválidos: email, teléfono, fecha, número, decimal y código postal.
- Pegado de contenido con saltos de línea o espacios invisibles cuando sea pertinente.
- Valores duplicados cuando el dominio exige unicidad.

## Envíos y concurrencia humana

- Doble clic en guardar/enviar.
- Pulsaciones repetidas durante una carga.
- Volver a enviar tras timeout o feedback ambiguo.
- Recargar después de enviar.
- Atrás/adelante del navegador en un flujo con persistencia.
- Dos pestañas editando el mismo registro cuando sea seguro.

## Interfaces de escritorio Python

Aplica estos escenarios a Tkinter, PySide/PyQt, wxPython, Kivy u otros toolkits solo cuando existan controles equivalentes. Usa únicamente archivos, carpetas, bases de datos y servicios de prueba autorizados.

- Lanzar la aplicación, volver a lanzarla y cerrar una ventana durante una operación pendiente.
- Minimizar, restaurar, mover y redimensionar la ventana; comprobar escala/DPI y controles fuera de pantalla.
- Cambiar el foco con ratón, `Tab`, `Shift+Tab`, `Enter`, `Escape` y atajos visibles; detectar foco perdido o atrapado.
- Abrir, cancelar, confirmar y cerrar diálogos modales; comprobar que no bloqueen la ventana sin explicar cómo continuar.
- Pulsar dos veces guardar, eliminar, importar, exportar o cancelar; repetir mientras haya progreso o espera.
- Interrumpir una tarea de fondo cuando exista un botón de cancelación y verificar si el estado queda coherente.
- Abrir o guardar solo dentro de una carpeta de prueba; comprobar cancelación, extensión inválida, sobrescritura y rutas inexistentes.
- Cerrar y volver a abrir la aplicación para verificar qué datos o preferencias se conservaron realmente.
- Usar el portapapeles con texto vacío, largo, Unicode y saltos de línea cuando el control lo permita.
- Probar notificaciones, mensajes de error, excepciones visibles y cierres inesperados sin matar procesos indiscriminadamente.

No simules un cuelgue terminando procesos ni borres rutas arbitrarias. Si una prueba requiere una operación del sistema o una integración externa, detente y pide autorización específica.

## Aplicaciones Android

Aplica estos escenarios a una build Android real en emulador o dispositivo dedicado, usando datos ficticios y una herramienta de interacción visible.

- Conceder, denegar y volver a solicitar permisos; comprobar mensaje, recuperación y estado de la pantalla.
- Pulsar dos veces botones primarios, acciones destructivas, cancelar y confirmar durante carga.
- Usar atrás, inicio y aplicaciones recientes en formularios, diálogos y tareas pendientes.
- Girar la pantalla, cambiar orientación, minimizar y restaurar; verificar foco, teclado y persistencia.
- Introducir vacío, espacios, Unicode, emojis, saltos de línea, texto largo y formatos inválidos.
- Abrir y cancelar selectores de archivo, cámara, compartir y notificaciones usando fixtures `UTQA`.
- Abrir enlaces profundos o notificaciones sin seguir el flujo previsto y comprobar autorización visible.
- Probar red no disponible, respuesta lenta o recuperación solo cuando el entorno autorizado lo permita.
- Cerrar y volver a abrir la aplicación para comprobar qué estado se conserva realmente.
- Registrar crash, ANR, pantalla congelada, logcat autorizado, feedback contradictorio o carga infinita.

No rootees, desbloquees el dispositivo, desactives protecciones, uses cuentas reales ni mates procesos para fabricar fallos.

## Navegación y orden incorrecto

- Abrir una URL interna directamente sin pasar por la pantalla previa.
- Saltar pasos de wizard mediante navegación disponible.
- Usar botones secundarios antes de completar requisitos.
- Cambiar filtros/paginación durante una edición.
- Abandonar y volver al flujo.

## Autenticación y permisos observables

- Sesión caducada durante una acción.
- Usuario autenticado con rol insuficiente intenta una ruta o acción visible/directa.
- Cambio de rol autorizado durante la sesión de pruebas.
- Confirmar que una UI oculta no se considere por sí sola control de autorización.

## CRUD y acciones destructivas

- Crear con datos mínimos válidos.
- Editar un registro recién creado.
- Cancelar una edición y verificar persistencia.
- Eliminar únicamente datos ficticios creados para la prueba.
- Restaurar desde papelera cuando exista.
- Intentar volver a editar un elemento eliminado.
- Acción masiva sin selección y con selección mínima ficticia.

## Red y feedback

- Observar errores HTTP/AJAX disponibles en la herramienta.
- Detectar spinner infinito o botón bloqueado.
- Verificar que el mensaje de error no exponga detalles técnicos sensibles.
- Cuando la herramienta lo permita sin afectar terceros, simular una respuesta lenta o fallo temporal y comprobar recuperación.

## Evidencia mínima por hallazgo

- Rol y URL, ventana/comando objetivo o paquete Android/dispositivo.
- Estado inicial.
- Datos ficticios introducidos.
- Pasos mínimos.
- Resultado observado y resultado esperado.
- Evidencia de consola/red o `stdout`/`stderr`/traceback solo cuando exista acceso real.
- Segundo intento de reproducción cuando sea seguro.
