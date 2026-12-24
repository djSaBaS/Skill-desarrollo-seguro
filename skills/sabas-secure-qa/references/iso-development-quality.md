# Baseline ISO/IEC para desarrollo de aplicaciones

Esta referencia convierte dos normas solicitadas por el proyecto en criterios
de ingeniería verificables. No declara certificación ni conformidad completa:
la certificación ISO/IEC 27001 requiere una evaluación externa, y ISO/IEC 5055
aporta medidas automatizadas de calidad del código, no una certificación de
seguridad del producto.

## ISO/IEC 27001:2022

ISO/IEC 27001:2022 define requisitos para un sistema de gestión de seguridad
de la información (SGSI) basado en riesgos. Para una aplicación web, API,
servicio PHP/MySQL, aplicación Python de escritorio o integración de terceros,
la skill debe conservar evidencia proporcional de:

- alcance, activos, datos, actores, dependencias, límites de confianza y
  objetivos de confidencialidad, integridad y disponibilidad;
- riesgos, amenazas, controles y decisiones de tratamiento, incluida la
  aceptación explícita de riesgos residuales;
- autenticación, autorización, mínimo privilegio, separación de funciones,
  sesiones, secretos, protección de datos, registros y gestión segura de
  errores;
- cambios, dependencias, construcción, distribución, configuración y
  recuperación, con trazabilidad de quién cambió qué, cuándo y con qué
  verificación;
- incidentes, alertas, copias, rollback, continuidad, proveedores, servicios
  cloud, CI/CD y evidencias de revisión.

El gate debe marcar `NOT_VERIFIED` cualquier control que dependa de un sistema,
registro, herramienta o sesión que no esté disponible. Una prueba unitaria
verde o un análisis puntual no sustituye al SGSI, al modelo de amenazas ni a
la evidencia operativa.

## ISO/IEC 5055:2021

ISO/IEC 5055:2021 define medidas automatizadas de calidad del código fuente
basadas en violaciones de prácticas arquitectónicas y de programación que
pueden provocar riesgo operativo o coste excesivo. La skill debe tratar estas
medidas como una señal reproducible y trazable, no como una afirmación genérica
de “calidad Sonar”.

Para cada medición aplicable, conserva como mínimo:

- herramienta, versión, reglas, lenguaje, alcance y exclusiones justificadas;
- revisión o commit analizado, configuración efectiva, línea base y resultado
  del cambio;
- umbrales, hallazgos por severidad, falsos positivos aceptados y plan de
  remediación;
- prueba de regresión o evidencia de retest cuando se corrija un hallazgo;
- estado `PASS`, `FAIL`, `NOT_VERIFIED` o `NOT_APPLICABLE`.

SonarQube/SonarLint puede aportar evidencia cuando sus reglas y alcance están
documentados. Un lint genérico, una prueba funcional o la ausencia de una
herramienta no demuestra ISO/IEC 5055; en este último caso el estado es
`NOT_VERIFIED`.

## Flujo mínimo de aplicación

En cada cambio ejecutable de aplicación o web, el orquestador debe:

1. identificar el perfil tecnológico y el riesgo R0-R4;
2. vincular los requisitos de seguridad y calidad aplicables a archivos,
   flujos, controles y pruebas;
3. ejecutar las comprobaciones disponibles antes de corregir los hallazgos;
4. repetir las comprobaciones afectadas y conservar la evidencia del retest;
5. separar resultados locales, CI, staging y producción, sin inventar sesiones
   o evidencias externas;
6. declarar las limitaciones como `NOT_VERIFIED` y no presentar una alineación
   técnica como certificación.

Esto se aplica igualmente a PHP/MySQL, JavaScript, Python, APIs, WordPress,
Tkinter, PySide/PyQt, wxPython, Kivy y otras interfaces locales o web.

## Fuentes oficiales

- [ISO/IEC 27001:2022](https://www.iso.org/standard/27001)
- [ISO/IEC 5055:2021](https://www.iso.org/standard/80623.html)
