# Finding and report format

## Finding fields

Each material finding should include:

- `ID`
- `Title`
- `Severity`: CRITICAL/HIGH/MEDIUM/LOW/INFO
- `Confidence`: CONFIRMED/HIGH-CONFIDENCE/POTENTIAL/NOT_VERIFIED
- `Origin`: INTRODUCED/AFFECTED/PRE-EXISTING
- `Component/endpoint/file`
- `Security property violated`
- `Evidence`
- `Reproduction/verification`
- `Impact`
- `Root cause`
- `Remediation`
- `Regression test`
- `Retest status`
- `Risk acceptance ID` when applicable

Never include full secrets, session cookies, private tokens or sensitive test data.

## Final report skeleton

```text
# Sabas Secure QA
Mode: FAST | STANDARD | DEEP | RELEASE
Risk: R0-R4
Verdict: PASS | PASS WITH WARNINGS | BLOCKED

## Scope
...

## Threat-model impact
...

## Verification matrix
| Check | Status | Evidence |
| ... | PASS/FAIL/NOT_VERIFIED/N/A | ... |

## Findings
...

## Remediation applied
...

## Regression/retest
...

## Remaining debt / accepted risks
...

## Dynamic usuario-torpe-qa
Executed / Not applicable / NOT_VERIFIED (reason)
```

## Concision

For ordinary code changes, keep the user-facing report compact and link/reference detailed artifacts if the repository workflow stores them. For `RELEASE`, provide enough evidence to support the gate decision.

### Presentación del veredicto

Presenta primero el resultado en español: **APTO** (`pass`), **APTO CON AVISOS** (`pass_with_warning`) o **BLOQUEADO** (`blocked`). Añade una o dos frases con la causa, los hallazgos principales y, si hay bloqueos, cómo resolverlos. No traduzcas ni dupliques las líneas de máquina `SABAS_SECURITY_VERDICT` y `SABAS_SECURITY_FINGERPRINT`: conserva exactamente los valores históricos `PASS`, `PASS WITH WARNINGS` y `BLOCKED`. No emitas un recibo si no se ha evaluado un ámbito real. Una comprobación no verificada nunca se presenta como superada.

Después de `SABAS_SECURITY_VERDICT: BLOCKED` o `SABAS_SECURITY_VERDICT: PASS WITH WARNINGS`, añade obligatoriamente `## Para llegar a PASS` con una fila o paso por cada bloqueo/aviso: control, estado, causa, acción, comando o paso manual, evidencia necesaria y condición exacta de cierre. Un mensaje sin esa ruta accionable está incompleto.
