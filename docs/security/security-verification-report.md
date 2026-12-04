# Security verification report

**Scope: code-level checks only. No penetration test was performed.**

## Checked

- External accounts cannot obtain a Flutter session: `AuthProvider.login`
  detects `is_external`, clears the stored session and returns before setting a
  user; the login screen only opens the PWA URL.
- Route protection: everything under `/app` requires authentication; suspended,
  restricted and deactivated accounts are redirected to account readiness.
- Representation actions (`meetings`, `announcements`, `impeachment verdict
  votes`, `reports`, `elections`) are authorized by the backend dependencies; the
  app does not send role or permission claims.
- Report submission validates the reason server-side and stores the reporter
  from the authenticated session, not from the request body.
- PWA API client refuses a non-HTTPS `VITE_API_URL` outside development and
  never sends credentials cross-origin.
- Cache is scoped per user and cleared on account switch (covered by PWA tests).

## Not checked

- No authorization matrix test for cross-institution, cross-school,
  cross-group or cross-county access.
- No review of CORS origins beyond the development configuration.
- No rate-limit, CSP, upload-validation or dependency-vulnerability scan
  (`pip-audit` unavailable).
- No test of step-up authentication or 2FA completion paths.
- Audit coverage for the new representation/report operations was not verified.

## Known risk

`backend/.env` contains a plaintext AI provider key and a database password.
Values are not reproduced here. Rotate both credentials and load them from a
secret manager before any shared deployment.

## Declaration

Not a security certification. The checks above passed by inspection; the
unchecked items must be completed before a production claim.
