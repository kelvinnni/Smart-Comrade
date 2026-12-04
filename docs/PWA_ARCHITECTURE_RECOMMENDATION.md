# Smart Comrade PWA - Architecture Recommendation

**Purpose:** a staged recommendation from the Phase 1 source audit. This is not an implementation plan authorization; no application code or database was changed.

## Target architecture

Keep **one React PWA** and **one shared FastAPI/PostgreSQL backend**. Administration remains a protected route family and set of capabilities inside the same React application and deployment. Users share the existing identity/session service; dashboards and operations are selected from backend-issued active roles, permissions and jurisdiction. React checks guide navigation; every read/write remains authorized by FastAPI.

Keep the Flutter student app as the primary place for everyday student academic and collaboration work. Use the same API and identity model. Formal assessment creation, scheduled assessment execution, submissions, grading/moderation and result release remain PWA/backend workflows. Flutter may show assessment status/results summaries where the contract permits, but should not duplicate the execution or marking system.

## Recommended sequence

### Phase 0 - Establish repository source of truth

Resolve the current Git state before coding: `smart-comrade-pwa/` is deleted in the working tree, while `frontend/pwa/` is present but untracked. Compare with the intended remote/commit and decide whether to restore the old tree or track the new location. Preserve the single React application; do not create a separate Admin PWA. Establish a clean baseline commit or branch before interpreting current files as canonical.

### Phase 1 - Make the backend auditable and runnable

1. Restore/install backend dependencies in a controlled environment and configure a disposable PostgreSQL database.
2. Generate runtime OpenAPI from the actual FastAPI app and compare it to [PWA_BACKEND_API_INVENTORY.md](PWA_BACKEND_API_INVENTORY.md); validate route composition, schemas, auth dependencies, migration head and migration upgrade/downgrade on a disposable database.
3. Add CI checks for imports, route/schema generation, migrations, permission-negative tests and module/tenant isolation. Preserve the existing canonical `/api/v1` surface while inventorying consumers of root aliases.
4. Require safe production configuration at startup; remove development secret defaults from production paths, add security regression tests and verify audit coverage before exposing additional admin workflows.

### Phase 2 - Stabilize shared identity and authorization

1. Treat backend user/session responses as the only source for current account status, roles and permissions. Keep email/phone/registration verification, role assignment, permission, jurisdiction and subscription as separate state dimensions.
2. Use shared client helpers for auth refresh/expiry and permission-aware navigation, but maintain API checks for every operation and resource.
3. Test one user with multiple roles and scopes, regional vs institution-level admins, role revocation, suspension, pending verification and subscription transitions. Avoid copying role grants into a second frontend or local authority store.

### Phase 3 - Implement the global theme system

1. Introduce semantic CSS tokens for the required **black/gold default** and **teal/white optional** themes; use a preference independent of role and account type.
2. Replace hard-coded colors across public pages, authentication, student/lecturer screens, admin pages, forms, tables, modals, charts, navigation, toasts and status components.
3. Preserve a user's selection across logout/session restart. Design a backend preference contract only if cross-device sync is required; do not use theme to infer or grant permissions.
4. Add visual/accessibility tests for contrast, keyboard focus, chart colors and both themes at responsive breakpoints.

### Phase 4 - Complete role-aware unified administration

Reuse `AdminLayout`, current admin pages and `adminService.js`; do not fork them into a second app. Add permission-aware navigation/action states from backend permission codes and test denials against actual API routes. Complete institution/regional workflows and ensure sensitive changes require the correct step-up scope and durable audit event.

### Phase 5 - Formal assessment lifecycle in PWA

Build on existing assessment models, schemas, services, React pages and API wrappers. Define and test lifecycle states from draft - scheduled/published - attempt - submission - grading/moderation - official result/release - appeal/correction. Verify timer/reconnect/idempotency, attempt ownership, question/answer disclosure, rubric/mark authorization, result privacy and version/audit history. Keep execution and evaluation out of the Flutter student workflows.

### Phase 6 - Fill integration gaps by product priority

Use the implementation matrix to prioritize missing React communication/forum workflows and verify project/portfolio, mentorship, opportunities, files, events, subscriptions and notifications. For each workflow, first confirm the actual contract/schema and entitlement/permission rules; avoid mock records or duplicate endpoints. Maintain Flutter as the primary daily student client and share the established backend contracts.

### Phase 7 - PWA and production quality

Decide installation/offline acceptance criteria. If installability/offline is required, add a manifest and service worker with a deliberate cache allowlist, no caching of sensitive assessment/admin data, and safe update/logout behavior. Add route-level code splitting, reduce the large initial JS chunk, resolve lint warnings, expand React component/API integration coverage and verify production CSP/CORS/HTTPS/deployment.

## Reuse

- FastAPI module composition at `backend/app/api/v1/modules.py`, versioned surface `/api/v1`, shared SQLAlchemy model/service/schema layers and Postgres migrations.
- Existing session/authentication, scoped RBAC, jurisdiction checks, step-up, admin audit, verification, rate-limit, and module gate services.
- Current React `frontend/pwa` route tree, API client/service wrappers, public/app/admin layouts, reusable `AppUI`/`AdminUI`, assessment screens and cache unit tests-after repository source-of-truth review.
- Existing Flutter API/auth client for everyday student modules; keep native and PWA responsibilities distinct but backend contracts shared.

## Refactor or add later

- Repair Git provenance and baseline first; do not merge a duplicate frontend tree.
- Generate/validate API clients or contract tests from FastAPI OpenAPI after runtime imports work; current handwritten service functions are vulnerable to drift.
- Centralize permission-aware navigation/actions and theme tokens; migrate hard-coded colors.
- Add frontend integration tests and backend role/jurisdiction negative tests before relying on route screens as complete workflows.
- Add strict production config validation, hardened CSP, production rate-limit/cache configuration, secure file signature validation, and explicit session/cache cleanup.
- Add PWA manifest/service worker only after a cache/data-classification policy is approved.

## Must not be duplicated

- Do not create an Admin PWA, separate admin login/identity store or separate role database.
- Do not copy assessment lifecycle/results into a new backend or implement formal assessment execution/marking in Flutter.
- Do not create parallel API endpoints/models for features already present before confirming whether existing services/contracts can be reused.
- Do not make client-side role state, theme choice, local storage, or subscription UI authoritative.

## Dependencies and blockers

- The PWA tree is currently untracked while the previous `smart-comrade-pwa/` path is deleted in Git; canonical source/history must be resolved.
- FastAPI dependencies are missing in the audit environment; runtime OpenAPI, backend tests and PostgreSQL migration execution could not be performed.
- Production environment variables and deployed CORS, PostgreSQL, Redis, object storage, email/SMS, payment, CAPTCHA and KMS configuration cannot be verified from source alone.
- Cross-device theme persistence requires a product/API/storage decision and likely backend support; no contract was found.
- No PWA manifest or service worker currently exists; installation/offline behavior requires explicit acceptance criteria.

## Audit basis

See [PWA_CODEBASE_AUDIT.md](PWA_CODEBASE_AUDIT.md), [PWA_BACKEND_API_INVENTORY.md](PWA_BACKEND_API_INVENTORY.md), [PWA_FEATURE_IMPLEMENTATION_MATRIX.md](PWA_FEATURE_IMPLEMENTATION_MATRIX.md) and [PWA_SECURITY_AUDIT.md](PWA_SECURITY_AUDIT.md). The API inventory is static and points to actual handler/schema/dependency source. This audit did not modify application code, install packages, change database structures or create screens.
