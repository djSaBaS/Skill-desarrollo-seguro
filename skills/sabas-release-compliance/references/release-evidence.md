# Evidencia para publicar un artefacto

## Qué debe quedar comprobado

| Control | Evidencia aceptable | Qué no vale |
| --- | --- | --- |
| Pruebas | CI o prueba local del commit candidato; resultado de casos críticos | Un verde de otro commit o no haber ejecutado la prueba |
| SAST | Informe local con versión, reglas y archivos examinados, o justificación verificable si no hay superficie analizable | Descargar reglas no revisadas por defecto o equiparar un patrón a una vulnerabilidad |
| Secretos | Resultado saneado de un escáner, por ejemplo [Gitleaks](https://github.com/gitleaks/gitleaks) | Meter credenciales o fragmentos reales en informes |
| Dependencias | Escaneo del lockfile/evidencia de lo desplegado; por ejemplo [OSV-Scanner](https://google.github.io/osv-scanner/) para los ecosistemas admitidos | Cambiar a otra herramienta solo para conseguir verde |
| Licencias | Inventario y avisos revisados; fuente y justificación de material distribuido | Asumir que la licencia del repositorio cubre cualquier tercero |
| Integridad | SHA-256 reproducido sobre los bytes que se publicarán | Comparar el archivo consigo mismo como garantía de origen |
| SBOM (perfil firmado) | SBOM CycloneDX o SPDX asociada al artefacto distribuido | SBOM genérica de una etapa distinta del build |
| Procedencia (perfil firmado) | Verificación de identidad, emisor, repositorio, flujo autorizado y digest. [GitHub Attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) y [Cosign](https://docs.sigstore.dev/cosign/verifying/verify/) son opciones | Meramente publicar una firma o aceptar cualquier firmante válido |

Selecciona herramientas según stack y superficie: un SAST local como
[Semgrep](https://semgrep.dev/docs/) con reglas de origen aprobado, y el
escáner de dependencias del ecosistema o uno transversal. No instales todas las
herramientas simultáneamente ni envíes código, inventarios u otros datos a
servicios nuevos sin autorización. Fija las versiones, revisa capacidades y
usa los jobs presentes antes de crear más. El modo RELEASE no desactiva
ningún control obligatorio.

No uses un **CVSS arbitrario** como sustituto de exposición y alcance. Un
Critical o High confirmado y alcanzable bloquea según la política de QA; si no
hay evidencia de alcanzabilidad, se investiga y no se convierte
automáticamente en un falso positivo. Una excepción requiere aceptación con
responsable, alcance exacto, motivo y caducidad; un escáner no la acepta por sí
solo. El validador de recibos no pasa automáticamente un fallo por existir una
excepción.

## Validador reproducible

```bash
python skills/sabas-release-compliance/scripts/release_evidence.py bundle.zip < release.json
```

El JSON tiene `profile` (`community` o `signed`), `commit` (SHA Git completo
en minúsculas), `artifact_sha256` y `checks`. Usa estos identificadores:
`tests`, `static_analysis`, `secrets`, `dependencies`, `licenses`,
`integrity` y, para firmado, `sbom` y `provenance`. Cada control debe declarar
el `status`, un `evidence_id` opaco (sin secretos ni datos del proyecto),
el `commit` y el `artifact_sha256` del candidato. Estados: `pass`, `fail`,
`not_verified`, `not_applicable`. Esta última opción solo admite SAST o
dependencias con `reason` explícito, por ejemplo un paquete exclusivamente
documental. Un hallazgo descubierto en el código se liga al artefacto solo si
se verificó que el artefacto corresponde a esa revisión.

Códigos: 0 = expediente coherente, listo para **revisión**; 1 = faltantes,
fallos o evidencias de otro artefacto; 2 = entrada incorrecta. El CLI no
verifica firmas, no interpreta resultados ni publica nada. Una persona o el
flujo autorizado debe ejecutar las verificaciones y validar los informes.
No hay un flujo de releases firmadas activo por añadir esta guía.

Métricas sugeridas por versión: casos cubiertos, hallazgos confirmados por
severidad, falsos positivos confirmados, controles no verificados y bloqueos
resueltos. Usa denominadores y versión de la batería; no inventes cifras ni
publiques detalles de proyectos auditados sin permiso.
