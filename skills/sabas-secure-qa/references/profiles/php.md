# PHP

Read this profile for affected PHP code. Apply only the checks relevant to
the application and its extensions.

- If using PDO, bind input as values in prepared statements. For dynamic
  identifiers or sort directions, map user choices to fixed SQL fragments.
  [PHP manual: PDO::prepare](https://www.php.net/manual/en/pdo.prepare.php)
- If the change handles passwords, use PHP's password hashing and verification
  APIs. Check storage capacity for hashes before changing algorithms.
  [PHP manual: password_hash](https://www.php.net/manual/en/function.password-hash.php)
  · [password_verify](https://www.php.net/manual/en/function.password-verify.php)
