# Security policy

Sabas Secure Development is a defensive development workflow for Agent Skills-compatible assistants including GitHub Copilot, Claude Code, OpenAI Codex, Hermes Agent and Google Antigravity IDE. It reduces risk through layered checks; it does not guarantee that software is vulnerability-free.

## Reporting a vulnerability in this repository

Do not publish real credentials, private keys, personal data, exploit payloads against third parties, or other sensitive evidence in a public issue. Prefer a private GitHub security advisory when the repository is public and that feature is available.

A useful report should include the affected component/version, security impact, the smallest safe reproduction, expected behaviour, observed behaviour, and a suggested mitigation when known.

## Runtime trust boundaries

The bundle has different enforcement levels depending on the agent:

- **Codex** can optionally install `sabas_secure_stop.py` as a Stop Hook. Codex correctly warns that hooks may execute outside the sandbox. Review the command before trusting it. The portable setup verifies that the installed hook is byte-identical by SHA-256 to the audited copy shipped in the bundle.
- **Hermes Agent** can install the native `sabas-secure-development` plugin. Its tool guard is defense in depth, not an operating-system sandbox.
- **GitHub Copilot and Claude Code** receive Agent Skills only; local file installation does not prove discovery or native enforcement.
- **Google Antigravity IDE** receives Agent Skills only. This repository does not install Codex hooks, Hermes plugins, MCP servers or additional Antigravity hooks as part of the Antigravity target.

A skill is an instruction layer, not a security boundary. Files, commands and network access available to the underlying agent remain governed by that agent and the operating system.

## Codex Stop Hook behaviour

The bundled Codex Stop Hook is deliberately narrow. It reads the hook event from standard input, invokes the local `security_context.py` classifier without a shell, applies a timeout, and evaluates the risk/fingerprint of the current repository state.

It does not download code, execute model-provided shell text or modify project files. The classifier disables Git fsmonitor, external diff drivers and text conversion; this does not make an untrusted repository or its Git configuration safe to execute. The fingerprint covers the staged Git objects as well as worktree changes. It is not a signature, a provenance attestation or proof of a security test. If its classifier cannot be executed reliably, it fails open rather than creating an infinite stop loop.

`hooks.json` is normalized by the portable setup to UTF-8 without BOM because current Codex parsing can reject a Windows PowerShell 5.1 UTF-8 BOM at byte zero.

The inverse path is equally conservative. `Uninstall-SabasSecureDev.ps1 -RemoveCompletionHook` decodes `hooks.json` from bytes using strict UTF-8, accepts an existing UTF-8 BOM only as input compatibility, removes only the Sabas Stop entry, preserves unrelated hooks and writes the resulting JSON as UTF-8 without BOM. This avoids silently corrupting non-ASCII commands, descriptions or status messages when uninstalling from Windows PowerShell 5.1.

## Uninstaller ownership boundary

The uninstaller removes only the four first-party Sabas skills installed by this bundle for the selected target: `sabas-efficient-development`, `sabas-secure-qa`, `sabas-threat-model` and `sabas-security-bootstrap`.

`usuario-torpe-qa` is removed only when the user explicitly passes `-RemoveBundledUsuarioTorpe` and the installed copy still contains the Sabas ownership marker. Optional third-party security skills are intentionally left installed because they can be used independently.

`Both` is retained as the legacy Codex + Hermes target. `All` additionally includes Google Antigravity IDE and removes the first-party Agent Skills from `~/.gemini/config/skills/`.

## Remote updater trust boundary

`Update-SabasSecureDev.ps1` downloads a public archive from `djSaBaS/Skill-desarrollo-seguro` and executes the included setup after extraction. Use it only when you trust that repository/ref.

`MANIFEST.sha256` detects accidental or partial modification inside a downloaded bundle, but it is not an independent cryptographic signature: the manifest and files are distributed from the same repository. For stronger change control, pin `-Ref` to a reviewed tag or commit and review the repository history before updating.

The updater does not use `curl | powershell`; it saves the archive to a temporary directory, requires a unique setup entrypoint and removes the temporary copy in `finally`.

## Safety boundary for dynamic tests

`usuario-torpe-qa`, DAST and destructive/error-recovery tests require explicit confirmation that the target is local, sandbox or staging under the tester's control, contains no real data that could be harmed, and permits create/modify/delete operations. Installation of this repository never grants that authorization.

## Efficiency is not a security bypass

`sabas-efficient-development` reduces redundant reads, scans, agents and tests, but it must not skip a required security gate, migration check, syntax/build check or regression test merely to reduce quota usage.

For localized remediation, reuse fresh Sonar/CI/test evidence and prefer focused verification. Repository-wide/deep scans remain appropriate for explicit release reviews, systemic risk or evidence that requires broader analysis.

## Supply chain

Optional third-party security skills are not vendored. Their repository and exact commit are pinned in `EXTERNAL-SKILLS.lock.json`, and only the allowlisted folders are installed after validation. Provenance is written alongside installed external skills.

The portable Antigravity target does not automatically install those external skills; they require separate runtime review before being enabled there.

## Security verdicts

A `SABAS_SECURITY_VERDICT: PASS` is scoped to the repository state named by `SABAS_SECURITY_FINGERPRINT`. Any relevant source change invalidates the prior receipt and requires re-evaluation.

A PASS is evidence that the applicable controls completed for that state. It is not proof that no unknown vulnerability exists.

## Recomendación de la skill frente a protección efectiva de GitHub

| Capa | Qué comprueba | Qué impide realmente |
| --- | --- | --- |
| Sabas pre_merge | Perfil, fase, huella y evidencia declarada | El asistente no debe fusionar si el resultado bloquea; no restringe GitHub por sí solo. |
| CI | Pruebas automatizadas del código y del paquete | Comunica resultados de checks; un CI verde no acredita todos los controles de Sabas. |
| Ruleset/protección de rama | Reglas y checks requeridos por el servidor | GitHub rechaza operaciones que incumplen las reglas efectivas, salvo bypass autorizado. |

El evaluador local no consulta ni altera reglas de GitHub: `github_branch_protection: not_verified`. No lo sustituyas por PASS a partir de un hook, un informe JSON o una ejecución correcta del CI. Para confirmar protección consulta reglas efectivas del repositorio y de la organización para la rama destino, fuente de cada check, excepciones/bypass y SHA actual. Si faltan permisos o datos, conserva NOT_VERIFIED. Un valor `merge_recommendation: eligible` tampoco concede permisos ni ordena fusionar.

### Activación voluntaria por repositorio (administrador)

1. En Settings → Rules → Rulesets, crea un ruleset de ramas con destino explícito (por ejemplo main, ramas de release o los destinos que acuerde el propietario). No apliques indiscriminadamente a ramas de trabajo.
2. Exige pull request antes de fusionar, prohíbe force pushes y borrado en los destinos protegidos, configura revisión independiente según el equipo y reduce los bypass al mínimo acordado. Para un mantenedor individual, no exijas una aprobación imposible sin acordar antes el flujo.
3. Exige los checks reales del repositorio por su nombre exacto y origen esperado. En este repositorio existen `Linux bundle validation` y `Windows PowerShell validation`. Estos checks validan el bundle, no la autenticidad de evidencia externa ni todos los controles de seguridad de otros proyectos. Mantén nombres únicos y checks que no se omitan ni reporten éxito por dependencia fallida. No habilites merge queue sin verificar el evento merge_group y los checks correspondientes.
4. Si necesitas impedir una fusión por política de Sabas, crea adicionalmente un check confiable independiente que valide evidencias originales del SHA/base y política aprobada. Protege la definición del workflow, scripts de validación y cambios de política mediante revisión independiente; un informe autodeclarado o un workflow manipulable desde el PR no es suficiente. No ejecutes código no confiable con credenciales privilegiadas ni uses pull_request_target para ejecutarlo.
5. Comprueba en una rama de prueba que un PR con check fallido o ausente no se puede fusionar, que uno válido sí cumple las reglas, que un nuevo commit invalida resultados anteriores y que no existe un bypass inesperado. Registra regla, alcance, SHA y resultados. No modifiques reglas de producción para realizar la prueba.

Este procedimiento no activa ninguna regla ni instala nuevos workflows. Las protecciones existentes se conservan; los cambios administrativos requieren autorización independiente. Documentación oficial: [rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository), [checks requeridos](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks).
