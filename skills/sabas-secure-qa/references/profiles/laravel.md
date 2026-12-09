# Laravel profile v1

Load for routes/controllers, Form Requests, models, jobs, files, webhooks
or signed links in Laravel. Confirm the installed framework major from the
lockfile before applying version-specific docs. Do not prescribe an upgrade.

| ID | Control | Acceptable evidence |
| --- | --- | --- |
| LA-01 | Verify Policies/Gates at each user-facing or job entry point; resource binding is not authorization. | A permitted user's fixture works; another actor cannot read or modify it, including through alternate routes. |
| LA-02 | Use Form Requests or explicit server validation; map only intended fields before writes. Do not treat validation or mass-assignment restrictions as authorization. | Valid fields persist; fields outside the intended contract stay unchanged. |
| LA-03 | For cookie-backed state changes, keep the applicable CSRF middleware. Exempted webhooks use their own verified authentication and idempotence. | Valid action executes, a request missing required proof has no effect, duplicate test webhook is applied once. |
| LA-04 | A signed URL proves a signature and, if temporary, expiry. Sensitive files still need appropriate user, resource and tenant checks. | The intended fixture works; expired grants and wrong actors cannot retrieve it. |
| LA-05 | Queued work carries an explicit resource and scoped identity; recover scope at execution and recheck when required. Keep payloads, logs and retries bounded. | Two synthetic jobs remain isolated, a revoked test grant follows policy, and a retry does not duplicate a write. |

Primary sources: [Laravel authorization](https://laravel.com/docs/13.x/authorization),
[validation](https://laravel.com/docs/13.x/validation), [Eloquent](https://laravel.com/docs/13.x/eloquent),
[CSRF](https://laravel.com/docs/13.x/csrf), [URLs](https://laravel.com/docs/13.x/urls)
and [queues](https://laravel.com/docs/13.x/queues). Switch the documentation
version to match the project.
