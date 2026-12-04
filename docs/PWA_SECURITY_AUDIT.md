# Smart Comrade PWA - Security Audit

**Audit date:** 24 November 2026. Static inspection only; no code or configuration was changed. Findings below describe current source, not a penetration test or deployment certification. No credential values are reproduced in this report.

## Priority findings

### High - enforce production secret/configuration requirements

`backend/app/core/config.py` contains development defaults for the signing key, debug mode and object-store credentials. `Settings` reads `.env`, but the inspected class has no startup validator that rejects development defaults, debug mode, unsafe object-store values or incomplete production provider configuration when `ENVIRONMENT=production`. If a deployment omits overrides, tokens and stored files may be exposed or the application may disclose debug details. Require production configuration validation and rotate any values that were ever used outside local development. The repository `.env` was not printed or included in this report.

### High - XSS impact includes active bearer-token and cached-data theft

`frontend/pwa/src/services/api.js` keeps the bearer token in `sessionStorage`; `AuthContext.jsx` persists the user/role snapshot in `localStorage`; the GET cache uses memory and `sessionStorage` (`cache.js`). These locations are accessible to same-origin JavaScript. The PWA `index.html` CSP permits `unsafe-inline` scripts and styles, reducing CSP protection if injection occurs. Keep the current token design in mind while reviewing every rendered user-controlled value, rich-text field and URL; consider a stricter CSP and an HttpOnly-cookie/BFF option as a separately designed security change. The current backend uses bearer sessions and request-time session validation.

### High - upload type checking is extension-led

`backend/app/services/upload_service.py:add_file` validates a file extension, configured maximum byte size and detected page count. The stored MIME value can come from the request or filename guess; no magic-byte/content-signature validation is visible in this ingestion path. `backend/app/api/v1/academic/upload.py` accepts multipart data. Verify content by signature, isolate/scan stored files and ensure local/object-store paths cannot be served as executable content before exposing this workflow broadly. This is an inspection finding; other scanning logic may exist outside the inspected path.

### Medium - verify every sensitive mutation has authorization, jurisdiction and audit coverage

The backend has centralized `get_current_user`, role/permission and jurisdiction dependencies in `backend/app/api/deps.py`; step-up tokens are scope- and request-context-bound; auth/admin audit services and `AdminActionLog` exist. However, 957 route declarations were inspected statically, and FastAPI could not be imported to inspect the effective dependency graph. Audit high-impact handlers individually, especially data exports, institution-scoped operations, role assignment, financial actions, break-glass and recovery paths. Verify every sensitive mutation both rejects unauthorized users and writes an audit record.

## Controls present in source

- Password hashing uses bcrypt (`backend/app/core/security.py`); JWTs include subject and expiry and use a configured algorithm/key. Backend request auth also validates a session record, account status and active user (`backend/app/api/deps.py`, `services/session_service.py`).
- Auth includes OTP/email/phone verification, password reset, session listing/revocation, optional 2FA and scoped step-up flows (`api/v1/identity/auth.py`, verification and 2FA services). Login/session, OTP and step-up routes reference rate-limit dependencies.
- Backend role/permission resolution supports multiple scoped roles (`models/role.py`, `services/role_service.py`); authorization helpers include roles, permissions, jurisdiction and super-admin checks.
- Admin action and authentication audit models/services exist (`models/admin_action.py`, `models/auth_audit.py`, `services/admin_audit_service.py`, `services/audit_service.py`).
- The PWA sends bearer authorization, does not send cross-origin cookies, clears state after many non-auth 401 responses, and applies a 30-minute client idle timeout. Backend session validation remains authoritative.
- `backend/app/main.py` adds content-type, frame, referrer and permissions headers, and sets HSTS when the forwarded/request scheme is HTTPS. It configures CORS from `CORS_ORIGINS`.
- Pydantic schemas declare field constraints in many domains. Upload service applies extension, size and page-count limits. The configured upload limit is not a substitute for content validation.

## Additional risks and verification items

1. **Password maximum length:** `security.py` truncates bcrypt input to the algorithm's 72-byte limit. Distinct passwords sharing the same first 72 UTF-8 bytes are therefore equivalent. Enforce a documented maximum/rejection rule or use a pre-hash scheme and migrate carefully.
2. **Client-side authorization:** `RequireAuth` and `AdminLayout` rely on a cached user snapshot for rendering and redirects. Browser storage is user-editable. Treat these checks only as navigation UX; ensure every API and object access checks current server-side role, permission and jurisdiction.
3. **Frontend role overreach:** `/app` permits multiple `user_type` values and app navigation is largely built from type/role labels. Granular permission codes are not consistently used to hide/disable each operation. Backend enforcement must cover all mutations.
4. **CORS and proxy settings:** defaults in `config.py` are local-development origins. Production must set a narrow origin allowlist. `allow_credentials=True` is configured although the React client uses bearer auth and `withCredentials: false`; do not replace the allowlist with `*`. `TRUST_PROXY_HEADERS` defaults off; enable only behind a trusted proxy that overwrites forwarding headers.
5. **Rate-limit topology:** configured rate-limit backend defaults to in-memory. The source provides a Redis implementation, but multi-worker/replica deployments need shared storage or limits can be bypassed across workers. Verify deployment configuration.
6. **Logout/cache lifecycle:** API 401 handling clears session and cached GET data. `AuthContext.logout` clears token/user/theme after the logout request but does not itself call the API cache clearer; user-scoped keys reduce cross-account reuse, but explicit cache clearing on logout is preferable for shared devices.
7. **Theme/user data storage:** user snapshot and theme preference are in local storage. Do not put secrets or authorization decisions there. Theme sync across devices does not exist.
8. **Assessment answer drafts:** `AssessmentTakePage.jsx` writes in-progress answers to `localStorage` under an attempt-specific key and removes them after submit. Same-origin JavaScript and anyone using the same browser profile can inspect drafts before submission. Review whether this persistence is acceptable for formal assessments; clear it on logout/attempt termination and avoid storing assessment content beyond the required recovery window.
9. **CSP:** the PWA's HTML meta policy has `unsafe-inline` for scripts and styles and allows broad HTTPS image sources. Prefer response-header CSP with nonces/hashes and a narrow asset policy, validated against the deployment.
10. **Logging:** development Vite proxy logs method/path/target. Review path/query logging in production and avoid logging tokens, reset codes, personal query strings or uploaded filenames. Backend request metrics aggregate paths/status but should be reviewed for cardinality and privacy.
11. **Database configuration:** SQLAlchemy sessions use PostgreSQL `DATABASE_URL` from settings and Alembic has 35 revision files. No live connection, least-privilege role, TLS, backup or migration state could be checked.
12. **Dependency risk:** React lint/build/tests ran using existing `node_modules`. No network-backed vulnerability scan (`npm audit`) was run. Backend Python dependencies could not be imported in this environment, so neither dependency audit nor API runtime tests were performed.
13. **Security docs/product terms:** public terms/privacy pages exist; this audit does not establish regulatory, institutional data-retention or consent compliance.

## Security test plan before release

- Start from a production-like configuration and prove the app refuses startup with development secrets/debug values and incomplete CORS/storage/provider configuration.
- Run negative tests for anonymous, wrong-role, wrong-jurisdiction, revoked-session, expired-token, wrong-step-up-scope and replayed-step-up access on every sensitive route.
- Confirm tenant/institution isolation for list, detail, export, upload and assessment/result APIs.
- Test file signature mismatches, malformed documents, size/page limits, archive/path tricks, storage ACLs and download authorization.
- Test XSS and CSP behavior in user names, announcements, messages, project descriptions, reports and files; ensure token/session invalidation and cache clearing across login/logout/account switch.
- Verify audit logs are durable, attributable and do not contain passwords, tokens, OTPs or sensitive payloads.
- Verify production CORS, reverse-proxy forwarded headers, HTTPS/HSTS, rate-limit Redis and Postgres TLS/least privilege in deployment configuration.

## Evidence locations

- React auth/API/cache/CSP: `frontend/pwa/src/context/AuthContext.jsx`, `src/services/api.js`, `src/services/cache.js`, `index.html`, `src/components/auth/RequireAuth.jsx`, `src/components/layout/AdminLayout.jsx`.
- Backend auth/config/RBAC/audit: `backend/app/core/config.py`, `core/security.py`, `api/deps.py`, `api/v1/identity/auth.py`, `services/session_service.py`, `services/role_service.py`, `services/admin_audit_service.py`, `models/role.py`, `models/admin_action.py`.
- Upload: `backend/app/services/upload_service.py`, `backend/app/api/v1/academic/upload.py`, `backend/app/core/config.py`.
- Route source/dependency expressions: [PWA_BACKEND_API_INVENTORY.md](PWA_BACKEND_API_INVENTORY.md).
