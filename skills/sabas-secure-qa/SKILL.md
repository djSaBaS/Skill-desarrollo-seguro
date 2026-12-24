---
name: sabas-secure-qa
description: Secure-by-default gate for code changes and releases in GitHub Copilot, Claude Code, Codex, Hermes or Antigravity. Use for PHP, MySQL, WordPress, JavaScript, TypeScript, Python, APIs, Arduino, C++ and CMake, or changes to auth, permissions, uploads, SQL, secrets, CI/CD, sensitive data or active agent instructions. Classify risk, use the threat model, verify controls and report PASS, PASS WITH WARNINGS or BLOCKED. Skip ordinary documentation and unauthorized offensive testing.
license: MIT
compatibility: Agent Skills for GitHub Copilot, Claude Code, OpenAI Codex/Codex IDE, Hermes Agent and Google Antigravity IDE. Native completion hooks are optional and only provided for Codex/Hermes. Dynamic testing requires an explicitly confirmed local, sandbox or staging environment. External scanners follow the configured policy and stage; missing required coverage is NOT_VERIFIED.
metadata:
  author: Sabas + OpenAI
  version: "0.7.2"
  category: secure-development
---

# Sabas Secure QA

## Mission

Make security a completion condition, not a cosmetic final checklist.

For code-changing tasks, act in a closed loop:

`understand -> classify risk -> model threats -> develop/review -> verify -> validate findings -> remediate -> regression-test -> re-verify -> verdict`.

Do not claim that code is secure merely because scanners are clean. Do not claim a check passed when the tool or environment required to perform it was unavailable.

Check whether `AGENTS.md`, `AGENTS.override.md`, `.hermes.md` or `SKILL.md`
governs agent behavior in scope. Active instructions can affect permissions,
verification and execution, so review them as operational changes even when
they are written in Markdown.

## Required references

Start with the change context. Consult `references/risk-engine.md` when
classifying scope or checking a raised risk floor. In FAST read only the
relevant sections of `references/security-gates.md` and do not load the
whole baseline unless a control calls for it. In STANDARD, DEEP and
RELEASE, read `references/security-baseline.md` plus the applicable gates.
A narrower reading plan does not waive mandatory gates.

Read additionally when applicable:

- [`references/edge-and-release-boundaries.md`](references/edge-and-release-boundaries.md) for CDN/WAF/workers, origin/preview/cache controls (`SEC-EDGE`), or changes to CI trust, dependencies or artifact/release authority (`SEC-BUILD`). Skip unrelated sections.
- [`references/untrusted-input-and-generated-code.md`](references/untrusted-input-and-generated-code.md) for uploads/file processing (`SEC-FILE`), login/request authority (`SEC-AUTH`), and code generated or substantially edited by AI (`SEC-GEN`). Read only the applicable sections.

- `references/local-skill-routing.md` when other local skills are present.
- `references/external-skill-routing.md` when external cybersecurity skills are installed.
- `references/codex-security-integration.md` only in the final phase when Codex Security is explicitly enabled.
- `references/hermes-security-integration.md` when running under Hermes or reviewing its native gate behavior.
- `references/five-security-controls.md` whenever changing/reviewing secrets, `.env`, production configuration, IP/identity throttling, row-level authorization or sessions; also for applicable controls during RELEASE.
- `references/usuario-torpe-integration.md` for UI/dynamic testing.
- `references/threat-model-integration.md` for R3/R4 changes or when `SECURITY-THREAT-MODEL.md` exists.
- `references/finding-and-report-format.md` whenever producing an audit/release result.
- `references/verdict-remediation.md` whenever the result is `BLOCKED` or `PASS WITH WARNINGS`, and before presenting the final gate receipt.
- [`references/iso-development-quality.md`](references/iso-development-quality.md) for the ISO/IEC 27001:2022 and ISO/IEC 5055:2021 development-quality mapping.

For applicable local static scan evidence or release evidence, use
[executable evidence](references/executable-evidence.md). Select checks by
risk and scope; a report with no findings is not a security verdict.
For each required check, record the command (or precise manual step), environment,
scope, sanitized result and control status. When a prerequisite is missing,
keep the control `NOT_VERIFIED`; a weaker substitute does not clear a required
gate. If a relevant change invalidates evidence, rerun the affected check.
For SEC-AGENT, use the synthetic authorization contract as a bundle self-test
when maintaining Sabas. It is not required in downstream repositories and
does not validate their applications. Record evidence from each downstream
authorization boundary separately.

Use only the stack profiles that match the affected surface:
[WordPress](references/profiles/wordpress.md), [Laravel](references/profiles/laravel.md)
or [SaaS multi-tenant](references/profiles/saas-multi-tenant.md). Combine a
framework profile with the multi-tenant profile only where both apply.
For stack-specific checks, load only the matching reference when the affected
code or build uses [PHP](references/profiles/php.md),
[Python](references/profiles/python.md) or
[Arduino](references/profiles/arduino.md).
For explicitly requested AI boundary modeling, `sabas-ai-threat-model`
can extend the existing project model when installed.

## ISO/IEC development and quality baseline

For application and web development, apply the mapping in
`references/iso-development-quality.md` together with the risk engine and
the applicable stack profile. ISO/IEC 27001:2022 governs a risk-based
information security management system; ISO/IEC 5055:2021 governs automated
source-code quality measures. They complement this gate and do not replace
its tests, threat model, authorization review or evidence requirements.

Do not claim ISO certification or full conformity from a clean test or a
single scanner. Report missing measurements, unavailable tools and unmapped
controls as `NOT_VERIFIED`, and identify the evidence needed for an external
audit.

## Explicit verification of the five sensitive controls

When a task changes or reviews any of the following, read
`references/five-security-controls.md` and select its applicable negative
tests: `SEC-ENV` (.env secret isolation), `SEC-PROD` (production secret
lifecycle), `SEC-RATE` (IP/account limiting), `SEC-ROW` (server-side
per-user/per-tenant row isolation) and `SEC-SESS` (idle and absolute
session expiration). For an explicit RELEASE, evaluate each control as
PASS/FAIL/NOT_VERIFIED/NOT APPLICABLE with an evidence pointer; never
infer a PASS just because a control appears in this skill.

Treat `.env` values as sensitive: inspect only file presence, location,
access permissions, ignore rules and safe configuration properties.
Never ask an agent/tool to print, import into chat, commit or upload real
secrets. Distinguish database-level RLS from equivalent MySQL/MariaDB
application-side query scoping.

## Release compliance cooperation

For an explicit app-store submission, public launch or legal/privacy go-live
decision, coordinate with `sabas-release-compliance` if installed. This QA skill
remains the technical security gate; release compliance separately assesses
applicable legal, privacy, distribution and operational evidence. Do not run
the entire prelaunch checklist for an ordinary code change.

Read [SEC-AGENT](references/untrusted-agent-context.md) for changes involving agents, connector or tool permissions, persistent instructions, imported context, or skill activation.

## Phase 0 — Obey project instructions and determine scope

1. Read the active project context (`.hermes.md`, `AGENTS.override.md` or `AGENTS.md` as applicable) and repository documentation relevant to the change.
2. Determine whether the user requested implementation, review-only, remediation, preproduction validation or release validation.
3. Inspect the actual diff/current state rather than relying on a narrative of what was changed.
4. Preserve functional requirements. A security fix that silently breaks the required behavior is not a valid fix.
5. For R3/R4 generated changes, record the intended actor, resource, allowed action, prohibited outcome and observable acceptance cases **before** implementation.
6. If the task is audit-only, do not modify code unless the user subsequently requests remediation.
7. If the task creates or modifies code, remediation of blocking findings is in scope unless explicitly excluded.

## Política de ejecución por fase (prioritaria)

Antes de modificar código, lee la política efectiva con `scripts/security_policy.py` y la referencia [política adaptable](references/adaptive-policy.md). Si falta configuración, pregunta las dos opciones solo en una sesión interactiva de desarrollo; en una revisión automática informa del estado sin escribir. En consultas informativas no hagas auditorías ni emitas recibos.

- `development` (por defecto, incluso para hooks de cierre de turno): revisión manual y pruebas dirigidas; no inicies Sonar ni Codex Security. Escala la revisión local según R0-R4 y protege siempre las fronteras críticas. No conviertas una revisión de turno en RELEASE.
- `pre_pr` (solicitud de apertura de PR): revisa el diff completo frente a la base real, controles de perfil y pruebas pertinentes. No inicies Sonar ni Codex Security.
- `pre_merge` (fusión real de cualquier PR a cualquier rama) o `release` (publicación final explícita): utiliza la base y el HEAD reales, verifica todos los controles obligatorios y exclusivamente las herramientas externas activadas. No confundas cerrar un PR sin fusionar con fusionarlo. Reutiliza evidencia verificable del mismo ámbito, SHA y política. Si una herramienta requerida no está disponible, falla o no aporta evidencia suficiente, bloquea la fusión y explica la solución. No simules resultados de Codex Security desde Copilot o Claude.
- Herramienta desactivada: NO APLICA; activada antes de la fase final: PENDIENTE DE FASE; activada y sin evidencia final: NO VERIFICADO. No confundas estos estados.
- Si no hay política confirmada o es inválida, no autorices la fusión. No interpretes la falta de configuración como desactivación de herramientas.
- El modo estricto conserva los controles heredados y respeta esta separación por fases. Los controles críticos prevalecen sobre perfil, puntuación y ahorro de recursos.
- Para un cambio real, presenta la fase, perfil, herramientas consideradas, puntuación si existe evidencia y veredicto explicado. Un recibo de desarrollo no autoriza fusionar. Distingue la recomendación local `merge_recommendation` del estado de protección del servidor. No afirmes que GitHub impide una fusión sin consultar las reglas efectivas de la rama y los checks del SHA actual. No cambies rulesets, permisos, bypass ni protecciones sin autorización específica.

## Phase 1 — Build deterministic context

Prefer running `scripts/security_context.py --repo <repository>` from this skill directory when Python is available.

Use its output as change context, not as proof that controls passed.
The default scope covers pending changes; for a committed review, pass
`--base <approved-revision>`. `NO_CHANGES` affects only that scope and
does not produce a risk rating or a usable fingerprint.
`NOT_VERIFIED` means Git did not establish the scope and no usable
fingerprint exists; report the missing coverage instead of claiming PASS.
A fingerprint identifies a particular scope/state, not executed tests. If the
Codex hook supplies an approved start-of-turn base, use it when collecting
evidence and when recomputing the receipt. With unresolved `NOT_VERIFIED`
scope, report `BLOCKED` without fabricating a fingerprint.
See the [scope contract](references/context-scope.md).

Identify:

- stack and frameworks;
- changed files and affected components;
- auth/authz/session surface;
- user-controlled input and output contexts;
- SQL/data persistence;
- file upload/download/import/export;
- external HTTP/webhooks/email/payment effects;
- secrets/configuration;
- dependencies/lockfiles;
- CI/CD and deployment changes;
- tests and available security tooling.

## Phase 2 — Classify risk and choose review mode

Use `references/risk-engine.md`.

Modes:

- `FAST`: R0/R1 low-risk change. Diff-focused checks and relevant tests.
- `STANDARD`: R2 normal application change. Static review + dependency/secret checks when relevant + tests.
- `DEEP`: R3/R4. Check the threat model, focus the security review, run strong applicable negative tests and use authorized dynamic QA. R4 is maximum criticality and requires strict evidence on the affected boundary.
- `RELEASE`: explicitly requested release or launch validation. Use the classifier with `--release` and an approved scope. Run full applicable gates, dependency and supply-chain review, threat-model validation and authorized dynamic testing.

Never downgrade a mode merely to save time. Escalate automatically when the changed behavior touches a higher-risk surface.

## Phase 3 — Use or refresh the threat model

For R3/R4 changes:

1. If `SECURITY-THREAT-MODEL.md` exists, read the relevant sections.
2. If it is missing, construct a minimal in-memory model before reviewing; for persistent setup, use `sabas-threat-model` or `sabas-security-bootstrap`.
3. Identify assets, actors, entry points, trust boundaries, privileged operations and abuse cases affected by the change.
4. Verify that the implementation enforces the security property at the server/trusted boundary, not only in the UI.
5. If the change materially alters auth, roles, sensitive data, APIs, integrations or trust boundaries, update the project threat model when modification is in scope.

## Phase 4 — Coordinate skills; do not duplicate blindly

If these local skills are available, use the minimal applicable set and read their `SKILL.md` before following them:

- `web-code-quality-php-mysql-js-v2`: development/code-quality rules.
- `web-security-audit`: focused web security audit.
- `web-test-validator`: final regression/validation.
- `usuario-torpe-qa`: real-browser misuse testing in a confirmed controlled environment.

Use external skills only when their narrow specialty matches the risk. Follow `references/external-skill-routing.md`.

En desarrollo y pre-PR no solicites Sonar ni Codex Security. En pre-merge/release aplica exclusivamente las herramientas activadas y la evidencia correspondiente al ámbito; consulta `references/codex-security-integration.md` solo si aplica.

Do not invoke exploitation/evasion/post-exploitation skills merely because they exist.

## Phase 5 — Run layered verification

Apply checks in this order when relevant:

1. Syntax/build/type checks already used by the project.
2. Existing unit/integration/end-to-end tests affected by the change.
3. Secret detection and review of accidentally committed sensitive material.
4. SAST/security linting using existing tools or selected skills.
5. Sonar y Codex Security únicamente si la política efectiva los exige en pre-merge/release.
6. SCA/dependency audit from lockfiles and manifests.
7. Manual security review against `references/security-baseline.md`.
   For applicable SEC-ENV/SEC-PROD/SEC-RATE/SEC-ROW/SEC-SESS controls, follow `references/five-security-controls.md` and record code/config evidence. For SEC-EDGE and SEC-BUILD, record effective configuration or deployed artifact evidence separately from source review.
8. Targeted negative/security tests derived from the threat model. For SEC-FILE, SEC-AUTH and SEC-GEN, record behavior at the affected boundary, not just a source-code or lint result.
9. Dynamic browser/API validation in a controlled environment.
10. DAST only against explicitly authorized local/staging targets.
11. Controles de publicación aplicables (SBOM/build/CI/cadena de suministro); análisis externo más amplio solo en fase final y si está activado.

Prefer existing project commands. Do not add production dependencies solely to run a scanner.

If a useful security tool is unavailable, mark that check `NOT_VERIFIED` and continue with alternative evidence.

## Phase 6 — usuario-torpe-qa integration

When a rendered UI or admin workflow is relevant, follow `references/usuario-torpe-integration.md`.

Important sequencing:

1. Complete the `usuario-torpe-qa` audit without modifying code during that audit.
2. Collect reproducible findings.
3. Return findings to this orchestrator.
4. Correlate functional/UX findings with security impact.
5. Apply fixes when remediation is in scope.
6. Rerun the affected torpe scenarios and normal happy path.

Never fabricate browser results when no browser is available.

## Phase 7 — Validate and classify findings

For every candidate finding distinguish:

- `CONFIRMED`: reproduced or proven by direct code/data-flow evidence.
- `HIGH-CONFIDENCE`: strong code evidence but runtime reproduction unavailable/unnecessary.
- `POTENTIAL`: plausible but insufficient evidence; investigate further where reasonable.
- `FALSE-POSITIVE`: disproven.
- `NOT_VERIFIED`: required verification could not be executed.

Also tag origin:

- `INTRODUCED`: created by the current change.
- `AFFECTED`: pre-existing weakness directly touched/exposed by the change.
- `PRE-EXISTING`: outside the changed surface.

Do not copy scanner severity blindly. Re-evaluate severity using real impact, exposure, privileges required, data sensitivity, tenant/role boundaries and recoverability.

## Phase 8 — Security gate

Apply `references/security-gates.md`.

At minimum, block completion when:

- the change introduces or affects a confirmed/high-confidence `CRITICAL` or `HIGH` finding;
- a real secret is present in source/history/output and has not been handled safely;
- an authorization boundary for a sensitive action is missing or client-only;
- relevant tests fail because of the change;
- a security fix has not been retested;
- the release review has a Critical/High dependency vulnerability that is reachable/relevant and lacks explicit accepted-risk treatment;
- required release checks are represented as passed despite not being executed.
- a security-relevant changed surface fails an applicable control from `references/five-security-controls.md` with demonstrated High/Critical impact.

## Phase 9 — Remediate root cause

For implementation/remediation tasks:

1. Fix the root cause rather than masking symptoms.
2. Prefer central authorization/validation controls when multiple endpoints share the same rule.
3. Keep output encoding contextual.
4. Keep authorization server-side and resource-specific.
5. Parameterize data access.
6. Only suppress disproven findings or non-blocking findings covered by a current, traceable risk acceptance. An acceptance never clears a blocker.
7. For a real exposed secret, redact it from reports, remove it from code, determine whether Git history contains it, and state that rotation/revocation is required when exposure was possible.
8. Preserve real server secrets only in private, untracked `.env` outside the public document root; stage safe `.env.example` key names, not values.
9. Avoid broad refactors unless necessary for a safe fix.

If the same blocker persists after two consecutive remediation attempts,
stop retrying that blocker and report `BLOCKED`. Record the unresolved
control, both attempts and their observed results, and the reason it
cannot be closed. Preserve the evidence for the next review.

## Phase 10 — Add regression proof

For each fixed Critical/High and whenever practical for Medium:

- add or update a regression test that fails before the fix and passes after it;
- include negative authorization/validation cases, not only happy paths;
- for business logic issues, test the invariant that was violated;
- for duplicate/race/state issues, test idempotency or state transition constraints where feasible.

Do not create fragile tests that merely encode implementation details.

## Phase 11 — Re-verify and issue verdict

After fixes:

1. Rerun every check that detected the problem.
2. Rerun directly affected functional tests.
3. Rerun relevant security/negative tests.
4. Rerun affected `usuario-torpe-qa` scenarios if dynamic testing was used.
5. Confirm the normal user flow still works.
6. Re-evaluate findings rather than assuming the patch solved them.
7. Run `scripts/security_context.py --repo <repo>` again after every remediation and immediately before the final response.
8. Read its current `gate_fingerprint`; if the working tree changes after that run, discard the fingerprint, re-evaluate affected checks and run the context script again.

Return exactly one release verdict and two machine-readable lines so the optional completion hook can match the receipt to the current change state:

- `SABAS_SECURITY_VERDICT: PASS`: applicable gates verified; no unresolved blocking finding.
- `SABAS_SECURITY_VERDICT: PASS WITH WARNINGS`: no blocking finding, but Medium/Low debt or explicitly documented NOT_VERIFIED coverage remains.
- `SABAS_SECURITY_VERDICT: BLOCKED`: a security/reliability gate remains open.
- `SABAS_SECURITY_FINGERPRINT: <gate_fingerprint>`: copy the exact SHA-256 returned by the final `security_context.py` run.

Do not emit either marker unless the security gate was actually evaluated for the current executable change. Never reuse a fingerprint from an earlier state, earlier turn or earlier diff.

A `PASS` is not a guarantee of absolute security; it means the applicable controls were executed successfully with the available evidence for the fingerprinted change state.

### Mandatory route from a non-PASS verdict to PASS

After every `SABAS_SECURITY_VERDICT: BLOCKED` or `SABAS_SECURITY_VERDICT: PASS WITH WARNINGS`, immediately add the section `Para llegar a PASS` below the two machine-readable lines. Do not finish the response with only the marker and a generic explanation.

For every blocker or warning, name the exact control/tool, current state and observed reason, the concrete remediation, the command or manual step, the evidence required to close it and the exact condition that changes the result to `PASS`. If a required local security tool is missing, enumerate it and show its installation, version check and scan command using `references/verdict-remediation.md`; `NOT_VERIFIED` without a next action is an incomplete report.

The route must end with the deterministic closeout: fix or install the listed prerequisites, rerun the affected check, rerun the relevant tests, run `security_context.py` with the same base after the last change, and emit `PASS` only when no applicable blocker, warning or `NOT_VERIFIED` coverage remains. A `PASS WITH WARNINGS` is not a `PASS` and must list how each warning will be eliminated.

### Presentación del veredicto

Presenta primero el resultado en español: **APTO** (`pass`), **APTO CON AVISOS** (`pass_with_warning`) o **BLOQUEADO** (`blocked`). Añade una o dos frases con la causa, los hallazgos principales y, si hay bloqueos, cómo resolverlos. No traduzcas ni dupliques las líneas de máquina `SABAS_SECURITY_VERDICT` y `SABAS_SECURITY_FINGERPRINT`: conserva exactamente los valores históricos `PASS`, `PASS WITH WARNINGS` y `BLOCKED`. No emitas un recibo si no se ha evaluado un ámbito real. Una comprobación no verificada nunca se presenta como superada.

## Puntuación verificable

Usa `scripts/security_score.py --repo <raíz> --base <base> --stage <fase> --evidence <informe.json>` cuando exista un ámbito evaluado. El informe se vincula a `gate_fingerprint`, `policy_fingerprint` y fase; consulta `references/adaptive-score.md`. El cálculo es determinista a partir de estados y referencias de evidencia declarados, no certifica por sí mismo la veracidad de un informe externo. Registra referencias separadas de la explicación; una comprobación obligatoria no se excluye por falta de superficie sin demostrar su ausencia. Verifica los resultados originales antes de registrar PASS. No emitas nota para preguntas informativas ni un ámbito desconocido.
