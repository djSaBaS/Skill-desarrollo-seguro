# Candidato con procedencia atestada

El flujo manual **Attest Sabas release candidate** solo se ejecuta en
`main` del repositorio de origen. Empaqueta el commit exacto, comprueba el
manifiesto y las pruebas, y solicita a GitHub una atestación de procedencia
y otra para el inventario de archivos CycloneDX del ZIP. Solo crea un artefacto
temporal para revisión; no crea tags, releases ni despliega. El inventario
no incluye dependencias instaladas fuera del ZIP y no sustituye al análisis
de licencias o vulnerabilidades.

## Verificar antes de extraer

Descarga el ZIP del candidato ya seleccionado y toma el SHA Git completo
de la revisión aprobada por un canal de confianza. Verifica los bytes con
[GitHub CLI](https://cli.github.com/manual/gh_attestation_verify):

```bash
gh attestation verify sabas-candidate.zip \
  --repo djSaBaS/Skill-desarrollo-seguro \
  --signer-workflow djSaBaS/Skill-desarrollo-seguro/.github/workflows/attest-candidate.yml \
  --source-ref refs/heads/main --source-digest "$APPROVED_COMMIT" \
  --deny-self-hosted-runners
```

Para comprobar la atestación del inventario sobre el mismo ZIP, añade
`--predicate-type https://cyclonedx.org/bom` y coteja la copia descargada
con el predicado verificado. El archivo `SHA256SUMS` detecta discrepancias
de transferencia; no sustituye a la validación del firmante ni al pin del
commit. Si falla la verificación, no extraigas ni ejecutes nada.

El ZIP atestado es el que genera ese flujo, no un ZIP automático de «Source
code» en GitHub. El actualizador Community continúa usando el archivo de
código fuente: no se le debe pasar el SHA-256 de estos bytes diferentes.
