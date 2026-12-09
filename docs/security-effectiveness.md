# Cómo medir la eficacia de los controles

## Línea base observada (9 de diciembre de 2026, UTC)

Se tomó una ejecución de **Validate Sabas Secure Development** para el último
commit de cada PR consecutivo [#8 a #15](https://github.com/djSaBaS/Skill-desarrollo-seguro/pulls?q=is%3Apr+is%3Amerged).
La muestra incluye ocho PR fusionados; no representa todos los intentos ni
todos los proyectos que usan la skill.

| Qué se midió | Resultado |
| --- | ---: |
| Validaciones en el último commit de cada PR | 8/8 correctas |
| Trabajos de validación por sistema operativo | 16/16 correctos (8 Linux y 8 Windows) |
| Ejecuciones de pasos de prueba de instalación/retirada | 32/32 correctas |
| Mediana entre la primera y la última línea de log por trabajo | Linux: 17,19 s (8); Windows: 61,25 s (8) |

Los tiempos de log no son minutos facturados ni demuestran ahorro de cuota.
Dos fallos reales de entrega muestran lo que estos controles sí observaron:

- [Asesor de modelos, PR #5](https://github.com/djSaBaS/Skill-desarrollo-seguro/actions/runs/45780296108):
  faltaba un archivo del paquete y el manifiesto tenía entradas ausentes o
  desactualizadas; los dos trabajos fallaron. El [PR #9](https://github.com/djSaBaS/Skill-desarrollo-seguro/actions/runs/48306612355)
  corrigió el empaquetado y pasó ambos.
- [Candidato firmado, primer intento](https://github.com/djSaBaS/Skill-desarrollo-seguro/actions/runs/48312698069):
  GitHub rechazó el formato del inventario y se omitió la subida. El
  [nuevo intento](https://github.com/djSaBaS/Skill-desarrollo-seguro/actions/runs/48313371254)
  pasó tras corregirlo. Fue un defecto de empaquetado, no una vulnerabilidad
  detectada.

## Medición prospectiva, sin telemetría ni trabajos adicionales de CI

1. Antes de empezar, fija el periodo, los repositorios autorizados y los
   criterios de inclusión. Registra todos los PR elegibles consecutivos,
   incluso si se abandonan. Separa casos reales de pruebas sintéticas.
2. En cada PR anota el SHA revisado, versión de la skill, nivel de riesgo,
   controles aplicables y ejecutados, resultado y evidencia. Registra por
   separado controles omitidos o no verificables. No guardes secretos,
   datos personales ni contenido de repositorios privados en un informe público.
3. Para medir detección, revisa el mismo diff con una segunda evaluación que
   no vea las alertas iniciales. Concilia hallazgos con evidencia y separa
   fallos funcionales, de publicación y de seguridad. Tras el merge, usa
   la misma ventana (por ejemplo, 30 días) para todos los PR al contar
   defectos confirmados que escaparon al control.
4. Publica numerador, denominador y alcance: controles ejecutados/aplicables;
   hallazgos confirmados que detectó la skill/total de hallazgos confirmados
   en la revisión; alertas descartadas/alertas evaluadas; y PR con defectos
   escapados/PR fusionados con ventana completa. Si falta evidencia o el
   denominador es cero, marca **no medido**. Una segunda revisión tampoco
   demuestra que no existan defectos desconocidos.
5. Para comparar tiempos o consumo, usa ejecuciones equivalentes y datos
   de facturación o uso del proveedor cuando estén disponibles. No
   extrapoles a tokens, minutos ahorrados o vulnerabilidades evitadas.

La línea base demuestra resultados de pruebas de entrega en este repositorio.
La tasa de detección de vulnerabilidades y el ahorro real de cuota todavía
no están medidos.
