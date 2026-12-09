# Candidato con procedencia atestada

El flujo manual **Attest Sabas release candidate** solo se ejecuta en
`main` del repositorio de origen. Empaqueta el commit exacto, comprueba el
manifiesto y las pruebas, y solicita a GitHub una atestación de procedencia
y otra para el inventario de archivos CycloneDX del ZIP. Solo crea un artefacto
temporal para revisión; no crea tags, releases ni despliega. El inventario
no incluye dependencias instaladas fuera del ZIP y no sustituye al análisis
de licencias o vulnerabilidades.

## Actualizar directamente desde el candidato

1. Usa una copia **de confianza** del actualizador 0.6.3 o posterior y GitHub
   CLI con soporte de `gh attestation verify`. Autentícate en GitHub CLI si
   hace falta (`gh auth login --hostname github.com`); el actualizador no
   inicia sesión ni instala herramientas por ti.
2. Descarga el artefacto del flujo y extrae de su envoltorio solo el archivo
   interior `sabas-candidate.zip`. Obtén por separado el SHA Git completo
   del commit aprobado; no lo deduzcas del nombre del artefacto.
3. Ejecuta desde `scripts`:

   ```powershell
   .\Update-SabasSecureDev.ps1 -Target Codex -SignedCandidatePath $CandidateZip -Commit $ApprovedCommit
   ```

Ambas atestaciones se comprueban antes de extraer o ejecutar el candidato,
con repositorio, flujo firmante, rama `main`, commit y runner de GitHub
fijados. Ante cualquier fallo, se detiene sin recurrir a Community. Este
modo no instala directamente el JSON del inventario ni requiere su digest.

## Verificar manualmente antes de extraer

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

## Comprobación independiente de la versión 0.6.1

En la [ejecución del 9 de diciembre de 2026](https://github.com/djSaBaS/Skill-desarrollo-seguro/actions/runs/48313371254),
GitHub CLI 2.106.1 verificó los predicados SLSA y CycloneDX **sobre el mismo
ZIP**, con la raíz de confianza oficial de Sigstore/GitHub y exigiendo
repositorio, flujo firmante, rama `main`, ejecución en GitHub y commit
`56e706949efcdc0a5d5bbad68dcf1ccc6119f3a8`. También se comprobó que
el predicado CycloneDX autenticado coincide con el JSON descargado y con
las huellas de los 109 archivos contenidos en el ZIP. Un ZIP modificado
y un commit esperado distinto se rechazaron.

El JSON CycloneDX no es el sujeto de una atestación separada. Para cotejarlo,
pide el resultado en JSON con `--format json` al verificar el ZIP con
`--predicate-type https://cyclonedx.org/bom` y compara
`verificationResult.statement.predicate` del resultado exitoso con el
contenido de `sabas-candidate.cdx.json`. No uses el hash de este último
para buscar las atestaciones del ZIP.
