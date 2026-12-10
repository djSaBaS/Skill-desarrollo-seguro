# Evidencia ejecutable de escáneres defensivos

La skill coordina evidencias; no instala ni ejecuta escáneres por su cuenta.
Usa primero la configuración local aprobada que el proyecto ya tenga, con
una versión fijada, el menor alcance útil y sin transmitir código ni
informes a servicios externos sin autorización. No añadas un trabajo de
CI por escáner por defecto.

| Qué cambió | Herramienta que puede aportar evidencia |
| --- | --- |
| Exposición accidental de secretos | [Gitleaks](https://github.com/gitleaks/gitleaks#usage); activa la redacción y protege también el informe original. |
| Patrones inseguros en código | [Semgrep](https://semgrep.dev/docs/cli-reference/) con reglas locales revisadas y sin envío de métricas; para Python, [Bandit](https://bandit.readthedocs.io/en/latest/man/bandit.html) si cubre el cambio. |
| Dependencias o configuración local | [Trivy](https://trivy.dev/latest/docs/configuration/reporting/) solo en los archivos autorizados; registra la versión y antigüedad de su base cuando aplique. Un acceso remoto necesario debe aprobarse aparte. |
| Contexto de una aplicación web en pruebas | Si ya hay un informe de revisión pasiva de [ZAP](https://www.zaproxy.org/docs/desktop/start/features/pscan/) sobre tráfico de un entorno autorizado, revísalo por separado. El importador no ejecuta ZAP ni pruebas dinámicas. |

## Registro mínimo por comprobación

| Campo | Qué conservar |
|---|---|
| Control y alcance | ID, rutas o flujo aplicable, revisión/base y huella si está disponible |
| Ejecución | Comando exacto sin credenciales (usa variables), o pasos manuales precisos; entorno y versión de herramienta/runtime relevantes |
| Observación | Código de salida si existe, resultado esperado y observado, más referencia a una salida saneada; si hay evidencia anterior y posterior, identifica ambas revisiones |
| Estado | `PASS`, `FAIL`, `NOT_VERIFIED` o `NOT_APPLICABLE`, con motivo |

Si no hay red, permisos, herramienta o entorno, indica lo que faltó y la
parte que sí pudiste revisar. No sortees permisos ni conviertas una
inspección estática en prueba de ejecución. Si el control requerido
queda sin verificar, no lo marques como aprobado. Un hash de alcance liga
el recibo al cambio, no demuestra que se ejecutara un comando. Si cambia
el ámbito identificado, invalida el recibo anterior, verifica de nuevo
los controles afectados y vincula cualquier evidencia reutilizada a su
alcance original. No inventes un fallo previo si esa revisión no se probó.

## Ejemplo: informe local de Bandit

Ejecuta desde el repositorio analizado con un Bandit ya instalado y revisado.
`$approved_commit` contiene el SHA completo aprobado, `$bandit_version`
su versión y `$evidence_dir` una carpeta privada fuera del repositorio.
`app/example.py` es un ejemplo de ruta versionada. Sustituye también
`$sabas_qa` por la ruta de la skill instalada.

```bash
scan_exit=0
bandit -q -f json -o "$evidence_dir/bandit.json" app/example.py || scan_exit=$?
python -B "$sabas_qa/scripts/scan_evidence.py" --repo . \
  --tool bandit --version "$bandit_version" --commit "$approved_commit" \
  --scope selected-paths --path app/example.py --exit-code "$scan_exit" \
  --report "$evidence_dir/bandit.json"
```

El mismo importador admite `gitleaks`, `semgrep`, `trivy-config` y
`trivy-fs` con sus informes JSON soportados. Declara `tracked-tree` solo
si el alcance del escáner coincide con ese árbol; no declares archivos
ignorados como parte del commit. Se puede aportar un SHA-256 esperado del
informe con `--report-sha256` para detectar un informe distinto.
En Trivy, tanto si incluyes los controles aprobados en el detalle como si
los dejas solo en el resumen, únicamente los controles fallidos se añaden
a los hallazgos de configuración. Las excepciones se cuentan aparte;
si no hay hallazgos y sí excepciones, el resultado queda `NOT_VERIFIED`
hasta revisarlas. El importador no decide la severidad.
Un informe vacío de Gitleaks no declara cobertura y queda como
`NOT_VERIFIED` en el recibo.

Códigos del importador: 0 = sin hallazgos *reportados* con cobertura
observada; 1 = hay hallazgos reportados; 2 = error o no verificado. Ninguno
sustituye el veredicto de la skill. El recibo registra la cobertura
observada según la unidad del escáner, no infiere cobertura total.

## Capturar e importar

1. Usa una copia limpia del commit aprobado. Guarda el informe JSON fuera
   del árbol analizado. Registra la versión del ejecutable, el alcance
   declarado y el código de salida en cuanto termine el escáner.
2. Importa el informe del trabajo real, no un ejemplo de la documentación.
   La normalización sirve para comparar evidencias y no reemplaza el
   registro de ejecución ni acredita por sí sola el origen del informe.
3. No publiques los informes originales: incluso con redacción pueden
   contener nombres internos, rutas o fragmentos. La salida normalizada
   excluye esos datos. Conserva el informe original en ubicación autorizada.
4. Vincula cada recibo al control aplicable. «Sin hallazgos reportados»
   describe solamente lo observado; revisa exclusiones, cobertura y errores.
   Si el alcance no se inspeccionó o no hay datos confiables, marca
   `NOT_VERIFIED` y no cierres un control obligatorio solo con ese recibo.

Las pruebas incluidas usan informes sintéticos para validar el contrato; no
son resultados de escaneo del proyecto ni añaden trabajos de CI.

## Compatibilidad comprobada (9 de diciembre de 2026)

Pruebas con archivos ficticios y escaneo local, no auditorías de un proyecto:

| Escáner | Versión | Resultado observado |
| --- | --- | --- |
| Bandit | 1.9.4 | Archivo Python inocuo: sin hallazgos reportados, con cobertura. |
| Gitleaks | 8.30.1 | Regla local detecta un marcador ficticio; en otro archivo devuelve `[]`, sin cobertura declarada en el JSON. |
| Semgrep | 1.189.0 | Regla local detecta una asignación de ejemplo; el recibo registra un hallazgo y un archivo. |
| Trivy `config` y `fs --scanners misconfig` | 0.77.0 | 27 controles aprobados y cero hallazgos, con detalle completo o filtrado. |

La prueba de Trivy fs cubre configuración, no la base de vulnerabilidades de
dependencias. No se hicieron pruebas dinámicas ni se añadió un escáner al CI.
