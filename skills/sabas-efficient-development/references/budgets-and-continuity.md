# Presupuesto de ejecución y continuidad

## Antes de lanzar CI

1. Clasifica el riesgo con Secure QA. Enumera las comprobaciones **obligatorias** (incluidos controles de rama y lanzamiento) y las opcionales. Ejecuta primero las comprobaciones locales dirigidas que permitan encontrar fallos sin consumir minutos. La ejecución local no sustituye un gate remoto exigido.
2. Lee el saldo y el reinicio del **titular** en GitHub Billing, si tienes permiso. Anota fuente, fecha y unidad. Si no está visible, usa `unknown`, no cero. Distingue runner, SKU, visibilidad, coste bruto, descuentos y pago neto. El tiempo de pared de un workflow no es su consumo.
3. Proyecta por job y runner comparables con las últimas ejecuciones relevantes: usa la duración efectiva del runner, no la cola. Incluye la matriz, push, PR, merge queue, main, reintentos previstos y cron cuando procedan. Para el tiempo de espera del usuario, estima la ruta crítica; para el presupuesto suma los trabajos y rondas. Distingue servicios externos como Cloudflare del contador de Actions.
4. Si comparten **la misma unidad de minutos** que muestra el saldo, pasa las muestras al planificador de abajo. Para SKUs distintos, presupuestos en USD, runners gratuitos o un saldo inseparable, informa por separado y compara solo usando precios oficiales vigentes y unidades equivalentes. No conviertas dinero ni minutos por aproximación opaca.
5. Con saldo ajustado, agrupa cambios compatibles antes de ejecutar CI, prioriza gates obligatorios y reserva una ronda de recuperación si es posible. Si no cabe una comprobación requerida o la cuota ya está bloqueada, no subas el gasto ni marques el cambio como listo para desplegar: conserva evidencia, registra `NOT_VERIFIED` y acuerda una alternativa autorizada.
6. Antes de reintentar, lee la primera anotación pertinente y verifica si el job arrancó. Si el mismo SHA pasó y ahora no hay pasos ni logs, comprueba cuota, presupuesto y estado del proveedor antes de modificar código. Reintenta únicamente los jobs afectados cuando proceda y la política lo permita.
7. Tras cada mejora, registra para la próxima: base y SHA, jobs ejecutados, duración efectiva, cantidad de jobs/matriz, diferencias frente a la previsión y resultado de los gates. Reutiliza evidencia solo si los insumos, configuración, dependencias, base y controles siguen siendo válidos. No estimes ahorro mensual sin históricos comparables.

### Optimización sin perder controles

- Evita duplicar PR/push cuando sea compatible con las reglas. Cancela ejecuciones obsoletas de la misma referencia si son idempotentes; no canceles migraciones ni despliegues no idempotentes.
- Mantén los checks requeridos y sus nombres. Omitir un workflow completo con filtros de rutas puede dejar un check requerido pendiente. Si difieres jobs en borrador, asegúrate de volver a ejecutar al pasar a listo y de conservar los controles exigidos siempre. No cuentes un job omitido como evidencia.
- Revisa eventos programados, matrices y cachés. No reutilices caché no confiable en un job con secretos y no cambies reglas, visibilidad, facturación o permisos para ahorrar sin autorización.

### Calculadora local opcional

`python skills/sabas-efficient-development/scripts/plan_budget.py plan.json`

```json
{
  "ci": {
    "remaining_minutes": 40,
    "reserve_minutes": 10,
    "jobs": [
      {"name": "integration (PR y main, mismo SKU)", "required": true, "runs": 2, "samples_seconds": [601, 628, 650, 645, 662]},
      {"name": "benchmark", "required": false, "fallback_seconds": 540}
    ]
  },
  "agent_windows_percent_remaining": {"session": 22, "weekly": 63}
}
```

Estima por job con percentil 90 de rango más cercano; con menos de cinco medidas usa el máximo de la muestra y la estimación declarada si resulta mayor. Redondea cada ejecución hacia arriba. Sin historia ni estimación se marca como desconocida, nunca gratis. `runs` incluye copias comparables de matriz y eventos; separa jobs con diferentes duraciones o requisitos. Usa `null` para valores no acreditados. Reconfirma los datos antes de lanzar CI; la salida es orientativa y no ejecuta ni autoriza nada.

### Diagnóstico y medición después de una ejecución

El mismo script admite una observación opcional. Copia solo la anotación del
proveedor pertinente, no el log completo ni credenciales:

```json
{
  "ci_observation": {
    "provider": "github_actions",
    "conclusion": "failure",
    "step_count": 0,
    "annotation": "The job was not started because recent account payments have failed or your spending limit needs to be increased."
  }
}
```

En este caso identifica un posible bloqueo de facturación/presupuesto previo
al arranque. Comprueba el saldo para saber cuál, sin editar código ni relanzar.
Para el timeout observado de Cloudflare, usa `provider: cloudflare_workers_builds`,
`stage: initializing` y la anotación del build; nunca lo suma a Actions.
Texto desconocido con cero pasos no demuestra falta de cuota.

Si conoces la ejecución efectiva de un job de Actions, indica `runner_seconds`
(sin cola) y, para comparar, su `planned_minutes` para ese mismo job y runner.
La diferencia describe ese job, no el ahorro mensual. La herramienta no
consulta APIs, no recupera logs y no modifica workflows.

## Antes de un lote de Codex o Claude

- Separa ventana de contexto, tokens observados, sesión (por ejemplo, cinco horas) y límite semanal. Consulta el panel oficial o el comando de estado/uso **si está disponible** en ese producto, versión, plan y superficie. No infieras porcentajes a partir de tokens, créditos, mensajes o tiempo conversado. Usa el menor saldo **conocido** de las ventanas relevantes y respeta cualquier ventana agotada. Si faltan datos, marca `unknown` y guarda un punto de reanudación temprano.
- Con un 25 % restante o menos, haz un lote pequeño y deja evidencia. Con un 10 % o menos, guarda el punto de reanudación antes de añadir trabajo opcional o lanzar verificaciones largas. Son umbrales de planificación configurables en el proceso, no límites del proveedor. Reserva espacio para validar y entregar; no cambies a modelos de menor capacidad cuando el riesgo requiera más revisión.
- Guarda el punto de reanudación en una ubicación local autorizada al empezar trabajo largo, al acabar cada lote, antes de compactar y antes de verificaciones largas. Incluye objetivo y exclusiones, repo/rama/base/SHA si existe, estado del diff, archivos, decisiones, comandos y resultados reales, checks pendientes y primer paso concreto. Guarda rutas a evidencia en vez de copiar logs completos. No incluyas secretos ni datos sensibles; no hagas commit del checkpoint por defecto.
- Para retomar, lee el checkpoint, verifica rama, SHA y diff contra el disco y reanuda el paso pendiente en el mismo repositorio. Revalida si cambió el candidato. Si no se puede finalizar, entrega lo verificado y lo pendiente; no prometas continuar sin una sesión o automatización autorizada. No compres créditos ni cambies de proveedor sin permiso.

Referencias: [tarifas y redondeo de Actions](https://docs.github.com/en/billing/reference/actions-runner-pricing), [checks omitidos en GitHub](https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-workflow-runs/skipping-workflow-runs), [límites de Codex por plan](https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-work-and-codex), [límites de uso de Claude](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work).
