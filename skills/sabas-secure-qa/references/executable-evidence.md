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
No uses la opción de Trivy que incluye controles no fallidos en el informe:
este importador cuenta sus registros exportados, no decide su severidad.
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
