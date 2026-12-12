# Puntuación por perfil

| Criterio | Personal | Interno | Público |
| --- | ---: | ---: | ---: |
| Secretos | 25 | 20 | 15 |
| Entradas e inyecciones | 25 | 20 | 15 |
| Dependencias | 15 | 15 | 15 |
| Errores | 15 | 10 | 10 |
| Pruebas y regresiones | 15 | 15 | 15 |
| Arquitectura/permisos | 0 | 10 | 15 |
| Sonar | 3 | 5 | 7 |
| Codex Security | 2 | 5 | 8 |

Nota = 10 × peso superado / peso aplicable. Un control no verificado o fallido no suma; no aplica y pendiente de fase se excluyen. Una mejora no bloqueante (`advisory`) resta su peso. Nunca declares no aplicable un control por falta de herramienta o de evidencia. Los controles obligatorios marcados como no aplicables se convierten en no verificados, mantienen su peso y bloquean. Si no existen dependencias externas, rutas de entrada u otra superficie, documenta la comprobación de ausencia como superada con evidencia; no excluyas el control obligatorio. Las herramientas adicionales tienen peso cero para no duplicar evidencias; si se activan, su evidencia es obligatoria en fase final.

La nota no autoriza fusionar. Secretos y entradas, hallazgos bloqueantes y controles obligatorios fallidos prevalecen sobre cualquier nota. Los controles obligatorios sin verificar bloquean la fase final. R3/R4 pueden exigir controles de arquitectura aunque su peso sea cero. Los resultados son comparables dentro de su perfil y fase, no equivalentes en garantías entre perfiles.

## Informe

Ejecuta `security_context.py --repo . --base <base-real> --stage pre_merge`, registra los resultados originales verificables y utiliza la huella y política exactas. El informe JSON contiene `gate_fingerprint`, `policy_fingerprint` (dentro de policy en el contexto), `stage`, `criteria` (mapa nombre -> {status, reason, evidence}) y `blocking_findings` (lista explícita). Los nombres son secrets, inputs, dependencies, errors, tests, architecture, sonar, codex_security y las herramientas adicionales configuradas. En reason explica el resultado o la justificación de aplicabilidad. En evidence añade una lista de referencias no vacías (rutas de informes, identificadores de ejecución, hashes, pruebas o revisión manual reproducible). PASS y advisory sin referencias se convierten en not_verified; un control obligatorio sin verificar bloquea pre_merge/release. Las referencias son declaraciones y deben contrastarse con el resultado original. No inventes evidencia.

Ejemplo de uso: `python security_score.py --repo . --base <base-real> --stage pre_merge --evidence <informe.json>`. Mantén el informe fuera del árbol de trabajo evaluado para no invalidar la huella. Los códigos de salida son 0 (apto o apto con avisos), 1 (bloqueado) y 2 (datos inválidos). La herramienta no ejecuta ni certifica resultados de Sonar o Codex Security; valida el vínculo de la declaración con la política y el ámbito actual.

Mismo proyecto con una mejora no bloqueante de registro de errores: personal sin herramientas, 8,42; interno sin herramientas, 8,89; público sin herramientas, 8,82; público con Sonar superado, 8,91; con ambos superados, 9,00. Codex activado y sin verificar: 8,20 y BLOQUEADO.

Salidas de ejemplo:
- Personal, desarrollo, sin herramientas externas: APTO · 10/10 provisional. Controles aplicables superados. Sonar y Codex Security: no aplica.
- Interno, apertura PR, Sonar activado: APTO CON AVISOS · 8,89/10 provisional. Mejorar registro de errores. Sonar: pendiente de fase; Codex: no aplica.
- Público, fusión, Sonar superado y Codex no verificado: BLOQUEADO · 8,20/10. Aporta evidencia de Codex Security del mismo commit desde una superficie compatible. No se autoriza la fusión.

Los marcadores de máquina mantienen PASS, PASS WITH WARNINGS y BLOCKED; el campo verdict ofrece pass, pass_with_warning y blocked.

## Separación de la fusión

`merge_recommendation` vale `eligible` o `blocked` únicamente en pre_merge; en otras fases vale `not_evaluated`. No equivale a una autorización del propietario ni al permiso de GitHub. `github_branch_protection` permanece `not_verified` porque el evaluador es local y no consulta ni modifica reglas remotas. `evidence_verification: declared_references_only` indica que el evaluador valida el contrato, no la autenticidad de cada referencia. Consulta [SECURITY.md](../../../SECURITY.md) para aplicar una protección de servidor separada.
