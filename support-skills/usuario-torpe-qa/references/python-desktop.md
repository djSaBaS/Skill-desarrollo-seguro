# Interfaces Python de escritorio — Usuario Torpe QA

Aplica esta referencia cuando el objetivo sea una aplicación de escritorio local hecha con Python. Cubre Tkinter/ttk, PySide/PyQt, wxPython, Kivy y otros toolkits con controles visibles. No exige URL ni navegador.

## Alcance y autorización

Antes de iniciar, confirma explícitamente que:

- el ejecutable o comando pertenece a un entorno local, sandbox o staging controlado;
- la aplicación no usa datos reales ni rutas compartidas por terceros;
- está permitido crear, modificar, sobrescribir y eliminar únicamente datos de prueba;
- las integraciones externas, correos, pagos, impresoras, dispositivos y servicios remotos están desactivados o en sandbox;
- se puede cerrar y volver a abrir la aplicación sin afectar a otros usuarios.

Solicita, como mínimo:

- comando de arranque, directorio de trabajo y entorno virtual si aplica;
- toolkit y versión de Python/aplicación cuando se conozcan;
- ventana inicial esperada y forma de identificarla;
- cuentas, roles y credenciales de prueba;
- carpeta de fixtures o datos persistentes de prueba;
- sistema operativo, resolución, escala/DPI y restricciones de accesibilidad;
- herramienta real de control de GUI disponible;
- alcance y procedimiento de limpieza.

Si el comando, el título de la ventana o la ruta de datos no se pueden identificar, no inventes una ejecución. Marca la cobertura como `NOT_VERIFIED` y pide el dato que falta.

## Preparación segura

Usa el identificador `UTQA-AAAAMMDD-HHMMSS` en nombres de registros, archivos, carpetas, notas y valores creados. Trabaja dentro de una carpeta de prueba conocida, por ejemplo:

`<fixtures>/UTQA-AAAAMMDD-HHMMSS/`

Antes de la exploración caótica:

1. Arranca la aplicación con el comando acordado y confirma título, versión o indicador visible.
2. Comprueba que la ventana pertenece al proceso y entorno esperados.
3. Anota si la aplicación crea archivos, SQLite, preferencias, caché o procesos auxiliares.
4. Haz un recorrido correcto mínimo y conserva el estado inicial.
5. Identifica botones y menús que guardan, exportan, sobrescriben, ejecutan o eliminan.

No abras selectores de archivos apuntando a carpetas reales. No uses rutas construidas con comodines para borrar. No mates procesos para fabricar un fallo de recuperación; si la aplicación deja de responder, registra el hecho y usa solo el cierre autorizado y seguro.

## Interacción humana real

Usa la herramienta de control nativo disponible, por ejemplo control visual de escritorio, automatización de accesibilidad o el adaptador de GUI autorizado por el entorno. La herramienta debe producir acciones reales sobre la ventana y permitir observar el resultado.

No sustituyas la auditoría por:

- llamadas directas a funciones, callbacks o métodos privados;
- inspección de variables internas sin una manifestación visible;
- tests unitarios de widgets;
- snapshots o una narración de lo que supuestamente habría ocurrido.

Estas fuentes pueden complementar la evidencia después de observar la interacción, pero no convierten una prueba no ejecutada en una prueba pasada.

## Reconocimiento de la GUI

Localiza y registra, según exista:

- ventana principal, subventanas y diálogos modales;
- menús, botones, campos, tablas, listas, árboles, pestañas y barras de progreso;
- etiquetas, mensajes de validación y confirmaciones destructivas;
- orden de foco y atajos visibles;
- estados deshabilitado, ocupado, vacío, seleccionado y con error;
- rutas de archivos, importación/exportación y ubicación de persistencia observable.

Prioriza nombres visibles y accesibles. Usa coordenadas solo después de comprobar que la resolución y la escala no han desplazado el control.

## Escenarios específicos

Selecciona los casos aplicables del catálogo general y combina estos grupos:

### Campos y controles

- Deja campos vacíos, introduce solo espacios, pega texto largo, Unicode, emojis y saltos de línea.
- Cambia el foco sin completar requisitos y activa el botón visualmente más prominente.
- Alterna valores válidos e inválidos y comprueba si el feedback aparece junto al control correcto.
- Usa `Tab`, `Shift+Tab`, `Enter`, `Escape`, atajos y doble clic cuando sean acciones plausibles.

### Ventanas y diálogos

- Abre y cancela diálogos de configuración, selección de archivo y confirmación.
- Cierra una ventana con cambios pendientes y comprueba si advierte, guarda o descarta de forma comprensible.
- Minimiza, restaura, redimensiona y mueve la ventana; busca controles inaccesibles, solapados o fuera de pantalla.
- Repite la apertura de una ventana o diálogo para detectar duplicados, foco perdido o estados obsoletos.

### Guardado y tareas en segundo plano

- Pulsa guardar, enviar, importar, exportar, eliminar o cancelar dos veces.
- Repite una acción mientras aparece un spinner, progreso o espera perceptible.
- Cancela una tarea solo mediante controles que la aplicación exponga y verifica el estado posterior.
- Cierra y vuelve a abrir la aplicación para comprobar la persistencia real.

### Archivos y persistencia

- Usa únicamente archivos de fixture identificados con `UTQA`.
- Prueba cancelar, archivo inexistente, extensión inválida, contenido vacío, sobrescritura y carpeta no válida.
- Comprueba que la interfaz no afirma haber guardado si el archivo o registro no puede verificarse en el alcance autorizado.
- Nunca pruebes rutas compartidas, archivos de terceros o borrado permanente sin autorización específica.

## Verificación técnica observable

Registra solo lo que puedas observar desde la herramienta o el entorno autorizado:

- excepción no controlada, traceback, mensaje de depuración o salida `stdout`/`stderr`;
- ventana que no responde, cierre inesperado, reinicio o proceso auxiliar que queda abierto;
- control que permanece bloqueado, modal sin salida, foco atrapado o UI congelada;
- archivo, registro o preferencia que aparece, cambia o no cambia después de la acción;
- diferencia entre el estado visible antes de cerrar y después de reabrir.

No afirmes que una base de datos, archivo o log cambió si no tienes acceso real y autorizado para verificarlo. No incluyas secretos, tokens, cookies, rutas sensibles o datos personales en la evidencia.

## Recuperación y limpieza

Después de un error significativo intenta, si es seguro:

- corregir el campo y repetir;
- cancelar el diálogo y volver al flujo;
- cerrar y reabrir la ventana;
- cerrar y relanzar la aplicación con el comando acordado;
- recuperar o eliminar solo el fixture `UTQA` creado por esta ejecución.

Antes de cerrar:

- registra capturas y el estado final;
- cierra la aplicación mediante su flujo normal cuando sea posible;
- confirma que no quedan diálogos, ventanas o procesos auxiliares creados por la prueba;
- elimina o restaura únicamente archivos y registros identificados por `UTQA`;
- lista cualquier fixture, proceso o cambio que no pudo limpiarse.

## Notas por toolkit

- **Tkinter/ttk:** presta atención a `Entry`, `Text`, `Combobox`, `Listbox`, `Treeview`, `messagebox`, `Toplevel`, foco, `Tab`, `Escape` y botones que usan `command` o tareas con `after`.
- **PySide/PyQt:** presta atención a `QDialog`, modelos/vistas, señales, validadores, orden de tabulación, acciones de menú, tareas con `QThread` y mensajes modales.
- **wxPython:** presta atención a sizers, diálogos, eventos, aceleradores de teclado, foco y cambios de tamaño.
- **Kivy u otros toolkits:** prioriza gestos y controles visibles, escalado, teclado, foco, diálogos y persistencia observable; no asumas que los patrones de Tkinter o Qt aplican.

Estas notas orientan el reconocimiento. No autorizan inspección interna ni sustituyen la evidencia de interacción real.
