# Security review (done by Claude, not an independent audit)

## Fixed

- Rate limits on sign-in, entries and reflections; 64 KB request limit.
- Database errors no longer include query parameters.
- Short JWT secrets are refused. Security headers added. API port bound to localhost.
- React Router upgraded after `npm audit` reported a high-severity issue.

## Checked

- Data routes require a signed-in user and filter by that user (tests cover entries and memories).
- Logs contain IDs and failure types, not journal text.
- `pip-audit` and `npm audit` reported no known vulnerabilities on 2026-12-16.

## Open

- No HTTPS in the Compose file: put a TLS proxy in front before any real use.
- Rate limits are per process and in memory.
- The token is kept in sessionStorage and cannot be revoked before it expires (60 minutes),
  except by deleting the account.
- Registration reveals whether an email is already used.
- No email verification, password reset or key rotation.
