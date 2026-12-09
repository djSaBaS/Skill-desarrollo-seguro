# WordPress profile v1

Load for changes to a plugin, theme, REST/AJAX handler, shortcode, settings
page or data migration. Review only touched surfaces and representative
callers. Run benign tests in a disposable site or use existing doubles.

| ID | Control | Acceptable evidence |
| --- | --- | --- |
| WP-01 | Route or action checks an appropriate capability and object scope server-side. A nonce is a CSRF measure, not authentication or authorization. | An authorized fixture saves; a lower-role fixture cannot and leaves stored state unchanged. For REST, review `permission_callback`; keep genuinely public reads explicit. |
| WP-02 | Validate inputs by domain; sanitize content for its intended use. Escape at render time using context-appropriate `esc_html`, `esc_attr`, `esc_url` or a constrained `wp_kses` policy. | Test plain text, an attribute and permitted rich text separately; legitimate formatting remains and disallowed markup is not rendered. |
| WP-03 | Use WordPress data APIs or parameterized queries with `$wpdb->prepare` and an allowlist for dynamic identifiers. | Review the query construction and verify a valid fixture returns only the expected rows. |
| WP-04 | Apply capabilities and storage boundaries to AJAX, media, downloads, cron and hooks, not just menus. | A media or export fixture is visible only to the intended audience; direct entry points enforce the same policy. |
| WP-05 | On multisite, separate site vs. network permissions, data and caches; restore the previous blog context after switching. | Two fictional sites can each read their fixtures, and background operations stay within the intended site. |

Primary sources: [WordPress Plugin Security](https://developer.wordpress.org/plugins/security/)
and [REST API route permissions](https://developer.wordpress.org/rest-api/extending-the-rest-api/adding-custom-endpoints/).
