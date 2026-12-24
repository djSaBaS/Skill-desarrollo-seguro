---
name: usuario-torpe-qa
description: Prueba aplicaciones web, plugins WordPress, interfaces de escritorio Python y aplicaciones Android simulando usuarios inexpertos, impulsivos y destructivos en entornos locales o de pruebas. Usa interacción real mediante navegador, control nativo de GUI o emulador/dispositivo Android autorizado; no usar en producción.
version: 1.2.0
compatibility: Agent Skills standard for GitHub Copilot, Claude Code, OpenAI Codex, Hermes Agent and Google Antigravity IDE. Real browser, native GUI or Android emulator/device control and explicit authorization for a non-production test environment are required for interactive tests.
metadata:
  hermes:
    tags: [qa, testing, navegador, escritorio, python, android, móvil, wordpress, ux, pruebas-destructivas]
    category: software-development
---

# Usuario Torpe QA

## Propósito

Ejecuta pruebas exploratorias y reproducibles sobre la interfaz de una aplicación web, un plugin de WordPress, una aplicación de escritorio o una aplicación Android nativa. En escritorio incluye una GUI Python hecha con Tkinter, Qt/PySide/PyQt, wxPython, Kivy u otro toolkit. Simula a una persona con pocos conocimientos digitales que no lee, se equivoca, insiste, pulsa repetidamente, introduce datos incorrectos y realiza acciones destructivas accidentales.

El objetivo no es comportarse de forma aleatoria sin criterio. El objetivo es descubrir si la aplicación:

- previene acciones inválidas;
- mantiene la integridad de los datos;
- informa de forma comprensible;
- permite recuperarse de errores;
- evita duplicados y envíos repetidos;
- aplica correctamente permisos y roles;
- soporta navegación torpe, recargas, varias pestañas, ventanas y diálogos;
- conserva un estado coherente después de acciones incorrectas;
- registra o manifiesta errores técnicos observables.

## Cuándo usar esta skill

Úsala cuando el usuario pida probar una interfaz real mediante el adaptador correspondiente:

- una aplicación web, formulario o panel de administración mediante navegador;
- un plugin de WordPress o flujo AJAX mediante navegador;
- una aplicación Python de escritorio, como Tkinter, PySide/PyQt, wxPython o Kivy;
- una aplicación de escritorio con formularios, menús, tablas, diálogos, archivos o tareas en segundo plano;
- una aplicación Android nativa ejecutada en un emulador o dispositivo de pruebas dedicado;
- flujos móviles con permisos del sistema, teclado, orientación, notificaciones, enlaces profundos o recuperación del estado;
- altas, ediciones, búsquedas o eliminaciones;
- permisos y roles visibles desde la interfaz;
- facilidad de uso, prevención de errores o capacidad de recuperación.

No la uses para revisar únicamente código fuente, hacer pentesting ofensivo, probar infraestructura sin interfaz o ejecutar pruebas sobre producción.

## Principios obligatorios

1. Interactúa realmente con la aplicación mediante navegador en web, control nativo de GUI en escritorio o control visible de un emulador/dispositivo Android.
2. No afirmes que una acción ocurrió si no pudo observarse o verificarse.
3. Distingue siempre entre hecho observado, resultado esperado e inferencia.
4. No corrijas automáticamente la entrada antes de enviarla.
5. No interpretes la interfaz como un usuario experto.
6. No leas necesariamente ayudas, tooltips o instrucciones antes de actuar.
7. No detengas la exploración tras el primer error recuperable.
8. Verifica el estado real después de guardar, eliminar, recargar o volver atrás.
9. Intenta reproducir cada incidencia al menos una segunda vez cuando sea seguro y posible.
10. No modifiques código ni apliques correcciones durante la auditoría salvo petición explícita posterior.
11. Usa exclusivamente datos ficticios identificables como datos de prueba.
12. Registra toda incidencia en Markdown con pasos reproducibles y propuesta concreta.

## Puerta de seguridad obligatoria

Antes de abrir la aplicación o ejecutar cualquier acción, solicita confirmación explícita con este sentido:

> Confirma que la URL, ejecutable, comando de arranque o paquete Android pertenece a un entorno local o de pruebas controlado, que no contiene datos reales y que está permitido crear, modificar y eliminar información o archivos de prueba. Estas pruebas pueden ser destructivas.

No comiences mientras la confirmación sea ambigua, parcial o indirecta.

Solicita además estos datos cuando no estén disponibles:

- URL inicial o ejecutable/comando de arranque;
- identificador de paquete/actividad y comando de arranque, si es Android;
- credenciales o método de acceso;
- roles que deben probarse;
- alcance funcional o pantallas prioritarias;
- tipo de interfaz y toolkit, si es de escritorio;
- navegador y resolución para web, o sistema operativo, resolución, escala/DPI y ventana objetivo para escritorio;
- versión de Android, dispositivo/emulador, resolución, densidad, orientación y herramienta de interacción, si es móvil;
- herramienta de interacción disponible y si se probarán otros tamaños o solo el actual;
- restricciones conocidas, si existen.

La opción habitual para dispositivos es usar únicamente navegador y resolución actuales, pero debe preguntarse.

### Señales de posible producción

Detente y pide aclaración si observas cualquiera de estas señales:

- dominio público real no identificado como staging o ejecutable/comando que no pueda identificarse como de pruebas;
- clientes, alumnos, empleados, pedidos o usuarios reales;
- correos, teléfonos o direcciones reales;
- pasarela de pago activa fuera de modo sandbox;
- facturación, webhooks o integraciones externas reales;
- claves o secretos de producción;
- correos salientes hacia destinatarios reales;
- rutas de archivos, carpetas compartidas o bases de datos reales;
- datos cuya eliminación pueda afectar a terceros.

La confirmación inicial no invalida esta comprobación continua.

## Preparación de la ejecución

Genera un identificador único con este formato:

`UTQA-AAAAMMDD-HHMMSS`

Úsalo en nombres, títulos, descripciones y notas de los datos creados. Usa dominios reservados como `example.test` y valores inequívocamente ficticios.

Ejemplo:

- Nombre: `Usuario Torpe UTQA-20260802-143522`
- Correo: `utqa-20260802-143522@example.test`
- Título: `Registro de prueba UTQA-20260802-143522`
- Descripción: `Dato ficticio creado por usuario-torpe-qa`

Antes de las pruebas caóticas:

1. Registra URL, comando de arranque o paquete Android, fecha, rol, adaptador, resolución y alcance.
2. Comprueba que la sesión o ventana corresponde al rol y aplicación esperados.
3. Identifica las acciones que guardan, publican, envían, exportan, sobrescriben o eliminan.
4. Realiza un recorrido normal mínimo para conocer el comportamiento base.
5. Anota los datos preexistentes que no deben confundirse con los creados por la ejecución.

## Selección de perfiles

Carga `references/perfiles.md` cuando necesites decidir cómo actuar. Alterna perfiles durante la auditoría, pero identifica cuál provocó cada incidencia.

Perfiles mínimos:

- usuario que no lee;
- usuario impaciente;
- usuario sin experiencia digital;
- usuario destructivo accidental;
- administrador confundido;
- usuario que intenta recuperarse.

No conviertas el perfil en ruido aleatorio. Cada acción debe representar un error humano plausible.

## Procedimiento de prueba

### Fase 1. Reconocimiento funcional

Haz un recorrido superficial para localizar:

- navegación principal, ventanas, menús, pestañas y diálogos;
- formularios y campos obligatorios;
- botones primarios y secundarios;
- acciones destructivas;
- guardados automáticos;
- mensajes y validaciones;
- filtros, tablas y paginación;
- procesos AJAX, tareas en segundo plano o indicadores de carga;
- áreas restringidas por rol;
- dependencias entre registros, archivos o ventanas.

No completes todavía una auditoría experta ni revises el código fuente.

### Fase 2. Camino correcto de referencia

Ejecuta al menos una vez el flujo principal de forma correcta. Registra:

- pasos;
- resultado visible;
- datos realmente persistidos;
- mensajes recibidos;
- tiempo o bloqueo perceptible si es relevante.

Si el camino correcto ya falla, regístralo como incidencia base antes de continuar.

### Fase 3. Mal uso controlado

Consulta `references/catalogo-pruebas.md` y selecciona escenarios relevantes para la pantalla actual. Incluye, cuando sean aplicables:

- campos vacíos, parciales o fuera de formato;
- espacios, textos largos, caracteres especiales y pegado de contenido;
- doble clic y pulsaciones repetidas;
- reenvío durante una carga;
- recarga, atrás y adelante en estados intermedios;
- dos pestañas editando el mismo registro;
- duplicación de datos;
- acciones masivas sin selección;
- filtros contradictorios;
- accesos directos mediante URL;
- cambios y eliminaciones con roles insuficientes;
- eliminación, restauración y edición posterior de registros eliminados;
- configuración inválida o incompatible en administración.

No ejecutes cargas masivas ni bucles ilimitados. Las pruebas repetidas deben ser suficientes para revelar el comportamiento sin provocar una denegación de servicio.

### Fase 4. Recuperación

Después de cada error significativo, prueba si una persona puede continuar sin ayuda técnica:

- corregir el dato;
- volver atrás;
- recargar;
- reabrir el registro;
- cancelar y empezar de nuevo;
- restaurar un elemento;
- iniciar una nueva sesión;
- cerrar y volver a abrir la aplicación cuando sea un flujo de escritorio;
- repetir el flujo correctamente.

Registra si se conserva información útil, se pierde trabajo, aparece un bloqueo o queda un estado incoherente.

### Fase 5. Verificación técnica observable

Aunque el alcance sea la experiencia del usuario, registra cuando la herramienta permita observar:

- errores JavaScript, HTTP o AJAX en web;
- excepciones no controladas, tracebacks visibles, salida `stdout`/`stderr` accesible o cierres inesperados en escritorio;
- carga infinita;
- pantalla en blanco, ventana congelada o proceso que queda abierto sin respuesta;
- pérdida de foco, bloqueo de teclado, modal imposible de cerrar o diálogo fuera de pantalla;
- mensajes técnicos expuestos;
- solicitudes duplicadas;
- diferencias entre interfaz y datos persistidos.

No hagas afirmaciones sobre logs, base de datos o servidor si no tienes acceso real a ellos.

### Fase 6. Reproducción mínima

Para cada incidencia:

1. Restablece el estado cuando sea posible.
2. Repite el problema.
3. Reduce la secuencia a los pasos mínimos.
4. Conserva evidencia suficiente.
5. Identifica el perfil de usuario que la provoca.
6. Describe una prueba de regresión recomendada.

Si no puede reproducirse, márcala como `No reproducida` y no la presentes como confirmada.

### Fase 7. Limpieza

Al finalizar:

- localiza los datos con el identificador UTQA;
- elimina o restaura los datos creados según corresponda;
- no elimines evidencia necesaria sin registrarla antes;
- cierra la aplicación o sesión y lista los datos, archivos o procesos que no pudieron limpiarse;
- confirma el estado final de la aplicación.

## Criterios de incidencia

Registra un problema cuando observes alguno de estos comportamientos:

- resultado funcional incorrecto;
- datos inválidos aceptados;
- datos válidos rechazados sin explicación;
- duplicados o guardados parciales;
- pérdida o corrupción aparente de datos;
- ausencia de confirmación de una acción;
- mensaje técnico o incomprensible;
- imposibilidad de recuperarse;
- acción destructiva insuficientemente protegida;
- permiso incorrecto;
- estado inconsistente entre pantallas;
- botón bloqueado o carga infinita;
- error JavaScript, HTTP, AJAX, excepción no controlada o congelación observable;
- foco atrapado, modal sin salida, diálogo de archivos inseguro o cierre inesperado;
- interfaz que induce de forma razonable al error.

No registres como bug una preferencia personal sin impacto demostrable. Puede anotarse como observación UX si existe riesgo plausible.

## Clasificación

Categorías:

- `Bug funcional`
- `Validación`
- `Recuperación`
- `Integridad de datos`
- `Permisos`
- `UX`
- `Feedback`
- `Concurrencia`
- `Acción destructiva`
- `Error técnico`

Severidades:

- `Crítica`: pérdida grave, acceso no autorizado, daño general o bloqueo completo.
- `Alta`: función principal inutilizable o datos incoherentes con impacto importante.
- `Media`: fallo relevante pero recuperable o limitado a un flujo secundario.
- `Baja`: confusión, defecto menor o fricción sin pérdida significativa.
- `Observación`: riesgo o mejora razonable sin bug confirmado.

Evalúa severidad según impacto, alcance, probabilidad y capacidad de recuperación. Un error de consola aislado no es automáticamente grave.

## Evidencia

Captura, cuando la herramienta lo permita:

- URL y pantalla, o título/ruta de la ventana y comando de arranque en escritorio;
- texto exacto del mensaje;
- valor introducido;
- estado anterior y posterior;
- captura de pantalla;
- estado de red, consola, `stdout`/`stderr` o traceback relevante;
- identificador del registro creado;
- rol utilizado.

No incluyas contraseñas, tokens, cookies, claves ni datos sensibles en el informe.

## Informe obligatorio

Genera un informe Markdown basado en `templates/informe.md` y una tabla de incidencias basada en `templates/tabla-incidencias.md`.

Nombre recomendado:

`informe-usuario-torpe-qa-<IDENTIFICADOR>.md`

El informe debe contener:

- datos de ejecución;
- resumen ejecutivo;
- cobertura realizada y no realizada;
- tabla de incidencias;
- detalle reproducible de cada problema;
- comportamientos correctos observados;
- datos creados, eliminados y pendientes de limpieza;
- propuestas de corrección priorizadas;
- pruebas de regresión recomendadas;
- limitaciones de la auditoría.

Las propuestas deben ser específicas. Evita frases vacías como “mejorar la validación”. Indica qué validar, dónde, qué feedback mostrar, cómo conservar el estado y qué prueba automatizada añadir.

## Salida durante la ejecución

Mantén un registro breve de progreso. Informa cuando:

- termine el reconocimiento;
- se encuentre una incidencia crítica o alta;
- una prueba destructiva cambie datos;
- aparezca una señal de posible producción;
- una limitación impida verificar un resultado.

No satures al usuario con cada clic.

## Uso con WordPress

Carga `references/wordpress.md` para pruebas específicas. Como mínimo contempla:

- administración y frontend;
- roles y capacidades;
- ajustes del plugin;
- formularios y shortcodes;
- acciones masivas;
- AJAX y nonces observables;
- activación y desactivación si forma parte del alcance autorizado;
- creación, edición, papelera, restauración y borrado permanente;
- acceso directo a páginas administrativas mediante URL.

No edites archivos, base de datos ni configuración del servidor durante esta auditoría salvo autorización explícita adicional.

## Uso con interfaces Python de escritorio

Cuando el objetivo sea una GUI de escritorio, carga `references/python-desktop.md`. Esa referencia define el alcance para Tkinter y otros toolkits, la confirmación específica, las acciones humanas plausibles y la limpieza segura de archivos o procesos de prueba.

No exijas una URL ni un navegador para este modo. Exige, en su lugar, un ejecutable o comando reproducible, una ventana identificable y una herramienta capaz de interactuar de verdad con la GUI. Las pruebas unitarias de widgets, inspecciones de código o llamadas directas a handlers pueden complementar la evidencia, pero no sustituyen la interacción visible de esta auditoría.

## Uso con aplicaciones Android

Cuando el objetivo sea una aplicación Android nativa, carga `references/android.md`. Esa referencia define la confirmación específica, el uso de emuladores o dispositivos dedicados, los escenarios móviles y la limpieza de datos de prueba.

No exijas una URL ni un navegador para este modo. Exige un paquete/actividad o comando de arranque reproducible, un emulador o dispositivo Android de pruebas identificable y una herramienta capaz de interactuar de verdad con la pantalla. `adb`, UIAutomator, Appium, Maestro u otra automatización autorizada pueden ayudar a iniciar, observar y repetir acciones, pero no sustituyen la interacción visible ni autorizan a saltarse controles del sistema.

## Compatibilidad de ejecución

Usa el adaptador visual disponible en Codex, Hermes o el entorno autorizado. Adapta los nombres de acciones sin inventar comandos.

Para web:

- úsala para repetir recorridos y recopilar evidencia;
- no dependas exclusivamente de selectores frágiles;
- prioriza roles, etiquetas y texto accesible;
- no conviertas automáticamente todos los hallazgos en tests sin validar la reproducción.

Para escritorio:

- usa control nativo de ratón, teclado y ventanas, o una automatización de GUI compatible con el toolkit;
- prioriza controles accesibles, nombres visibles y coordenadas verificadas sobre APIs internas de la aplicación;
- conserva capturas y estados antes y después de cada acción relevante;
- no dependas exclusivamente de pruebas de widgets o de una simulación narrativa.

Para Android:

- usa un emulador o dispositivo dedicado, con datos ficticios y una build identificable;
- conserva la versión de Android, modelo/emulador, resolución, densidad, orientación y paquete probado;
- interactúa mediante controles visibles, accesibilidad, ratón, teclado y gestos observables;
- registra solo los `logcat`, crashes, ANR, permisos y estados de red que puedas observar de forma autorizada;
- no rootees, desbloquees, desactives protecciones ni uses una API interna para fingir acciones del usuario.

Si no hay navegador operativo para web, herramienta de control GUI para escritorio ni emulador/dispositivo Android con control real, detente e informa de que la skill no puede ejecutar pruebas reales. No presentes una auditoría simulada como resultado.

## Modos

### Exploratorio

Busca estados imprevistos mediante errores humanos plausibles. Es el modo predeterminado.

### Reproducible

Repite un hallazgo, minimiza pasos y prepara una prueba de regresión. Úsalo después de encontrar una incidencia.

### Completo

Combina reconocimiento, camino correcto, exploración, recuperación, reproducción y limpieza.

## Cierre

Antes de terminar, responde explícitamente:

- qué se probó;
- qué no pudo probarse;
- cuántas incidencias hay por severidad;
- si quedan datos de prueba;
- dónde se guardó el informe;
- cuál es la prioridad de corrección.
