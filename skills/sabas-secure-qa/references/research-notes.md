# Why these controls were added

Research snapshot: 2026-12-09. Community reports and talks surface failure
patterns; use the corresponding primary specification/provider documentation
for implementation and re-check version/plan assumptions at deployment.

| Material reviewed | Decision in this skill |
| --- | --- |
| [Secure Vibe Coding interview transcript](https://appsecpodcast.com/tanya-janca-secure-vibe-coding/) (18:06–22:48, 25:32–32:30) and [OWASP Secure Coding with AI](https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html) | Write observable security outcomes **before** high-risk AI changes; limit what the agent can execute and give independent evidence of success. |
| [AI security review case transcript](https://appsecpodcast.com/we-took-the-keys-away-from-the-llm-how-robinhood-built-ai-security-review-that-scales/) (16:34–21:45) and [OWASP SAMM AI guidance](https://owaspsamm.org/docs/guides/ai-assisted-development/) | Keep scope, SHA and test evidence deterministic. The model neither certifies itself nor grants deployment permission. |
| [GitHub Community discussion](https://github.com/orgs/community/discussions/210436) and [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) | Treat denied fork write access as a trust boundary, not a reason to run untrusted code with secrets/write tokens. Forum replies are not a security policy. |
| [OpenSSF SLSA talk materials](https://openssf.org/resources/tech-talks/slsa/) and [SLSA verification](https://slsa.dev/spec/v1.2/verifying-artifacts) | A digest or signed statement is useful only when linked to the expected source, build and artifact. |
| [OpenSSF podcast transcript on dependency debt](https://openssf.org/podcast/2026/09/22/whats-in-the-soss-podcast-73-s3e25-securing-the-source-navigating-ai-velocity-cra-compliance-and-dependency-debt-with-abby-kearns/) (02:12–07:20) and [NIST SSDF](https://csrc.nist.gov/Projects/ssdf) | Verify proposed packages and execute their install hooks only within an appropriate trust boundary. |
| [Drupal community cache report](https://www.drupal.org/project/cfpurge/issues/2623038) and [Cloudflare cache behavior](https://developers.cloudflare.com/cache/concepts/default-cache-behavior/) | Verify what the edge actually caches using synthetic accounts; do not infer effective policy from origin headers alone. |
| Cloudflare Workers, Cloudflare One and Turnstile skills; [Workers official security guidance](https://developers.cloudflare.com/workers/best-practices/) and linked provider docs | Add an optional perimeter review for origins, provider-generated URLs, previews, WAF exceptions, private cache and server validation. |

Practices and checks are original summaries, not copied transcripts. This
research log is not loaded by default and is not proof of security for an
individual deployment.
