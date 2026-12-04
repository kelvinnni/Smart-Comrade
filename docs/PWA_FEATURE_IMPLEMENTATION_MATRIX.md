# Smart Comrade PWA - Feature Implementation Matrix

**Audit date:** 24 November 2026. **Scope:** current source only; no application changes. -Operational- is reserved for runtime evidence. As the FastAPI dependencies and PostgreSQL service were unavailable, backend-backed features are classified as partial or unverified even when substantial implementation exists.

## Status meanings

- **Operational:** verified end to end in the target environment.
- **Partial:** implementation exists in one or more layers, but completeness or cross-layer behavior is missing/unverified.
- **Frontend missing:** backend capability exists, but the React PWA has no corresponding routed user workflow identified.
- **Backend missing:** no relevant backend model/API implementation was found for the stated requirement.
- **Unverified:** static code exists or a dependency is configured, but runtime behavior cannot be established from this checkout/environment.

No row is labeled operational because no live PostgreSQL-backed API/browser session was available. The PWA source build is successful; that verifies compilation only.

## Matrix

| Feature | Backend evidence | React PWA evidence | Flutter evidence | Classification |
|---|---|---|---|---|
| Shared identity, registration, sign-in, reset, logout | `api/v1/identity/auth.py`; `models/user.py`; session and verification services | `AuthContext.jsx`, auth pages, `/auth/*` service wrappers | Existing auth screens and `state/auth.dart` use same auth API | **Partial** - flows are coded; production delivery and database behavior unverified |
| One account with multiple scoped roles | `models/role.py` has user-role, role-permission and jurisdiction fields; `role_service.py`; `api/deps.py` | Stores backend `role_codes`/`permission_codes`; uses UI route gates | Auth bridge loads permission codes for client route policy | **Partial** - backend RBAC code exists; role assignment and real jurisdiction enforcement need runtime/negative tests |
| Role-specific dashboards within one PWA | Role resolution/dependencies in backend | `/app` and `/admin/*` exist in same `App.jsx`; `RequireAuth` and `AdminLayout` gate role groups | Student-only app has separate native navigation | **Partial** - single React application is present; route access is not full permission-aware navigation |
| Institution, school, course, unit and academic year/semester hierarchy | `models/academic.py`; academic API; seed/migration history | Academic structure, institutions, schools/courses/units, years/semesters and enrollments admin pages | Academic profile and institution-facing routes/services | **Partial** - code spans both clients and backend; live database completeness unverified |
| Student and lecturer verification | user and verification models, registration/lecturer affiliation models, registration verification and lecturer API/services | Verify-email flow; regional approval screens; lecturer teaching routes | Registration flow and account status routes exist | **Partial** - distinct verification paths exist; operational institution review and edge cases unverified |
| Formal assessment authoring and scheduling | `models/assessment.py`, assessment schemas/service/API | Assessment builder and management routes, service wrappers | Awareness summaries only in current screen calls | **Partial** - PWA is the intended authoring environment; API integration/runtime authorization unverified |
| Assessment execution, assignment submission and attempt state | Attempt/response/submission models and assessment API/services | `AssessmentTakePage`, `AssignmentsPage`, browser answer draft storage, attempt/submit calls | Current screens query `/me/assessments` and summaries; no attempt execution call found | **Partial** - implementation is in PWA/backend; timer, recovery, concurrency and real submission behavior unverified |
| Marking, moderation and results release | grading, result, appeal and assessment services/models/API | Grading and Results pages; grade/finalize/correct/appeal wrappers | No execution or marking calls found | **Partial** - PWA authoring/evaluation path exists; moderation policy and end-to-end release need proof |
| Academic day-to-day work, resources and collaboration | academic, files, groups, communications, events and productivity APIs | Some events/projects/productivity/notifications; no dedicated full academic or collaboration route surface | Existing academic/group/community route foundations and API-connected screens | **Partial** - aligns with native app as primary daily environment; Flutter foundations include non-live areas |
| Groups, forums, discussion and direct messages | group/community/forum/messaging models and API modules | No dedicated messages/forum/community route found in `App.jsx`; group calls may exist in shared services | Group routes/screen implementations call `/groups/*`; forum/message completion varies | **Frontend missing** for React PWA dedicated forum/direct-message workflow; backend code exists |
| Portfolio and innovation projects | project, project innovation, portfolio/workspace models/services and `/projects/*` API | `ProjectsPage` and service wrappers | Projects feature routes/screens and backend calls | **Partial** - project workflow is represented; portfolio completeness/visibility and runtime unverified |
| Mentorship | mentorship models, API, certification and lifecycle services | `MentorshipPage` and service wrappers | Foundation route plus limited endpoint coverage | **Partial** - API and React surface exist; delivery/integration gated by modules/subscription and not runtime-tested |
| Opportunities, external partners and institutional engagement | external profile/opportunity models/services and external API module | `OpportunitiesPage` and corresponding service calls | Feature foundation documents endpoints still required | **Partial** - React workflow/API code exists, partner verification and transactions unverified |
| Events, classes and teaching | event/class models, event and event-class APIs/services | Events, teaching classes and admin/creator pages | Event routes and several backend-connected screens | **Partial** - substantial code exists; provider/webhook, attendance and institutional authorization unverified |
| Notifications | notification/preference models, API and notification services | Notifications page, toast UI and service wrappers | Notifications screen/calls exist | **Partial** - in-app API code exists; delivery channels/scheduling not proven in this runtime |
| File upload/download and shared documents | upload/file models, `upload_service.py`, files API, size/extension configuration | API wrappers and feature calls; breadth of working upload/download UI unverified | Dio upload/download primitives and feature calls | **Partial** - backend code exists; content-signature validation and safe storage/delivery require security review |
| Platform and institution administration | admin/platform/academic APIs; scoped RBAC and audit services/models | Extensive admin pages in the same React SPA | No separate admin PWA; student feature shell only | **Partial** - single-app principle met in React source; backend actions need permission/step-up acceptance testing |
| Administrative audit records | `admin_action.py`, `admin_audit_service.py`, auth audit model/service; admin audit API/page | Audit page and step-up wrapper | Not a core native student workflow | **Partial** - record and UI code exist; verify every sensitive mutation writes a durable record |
| Subscription and payment management | subscription, institution subscription, financial models, provider/service modules and APIs | Pricing, fee/environment and institution subscription administration pages | Entitlement-aware access has backend contract dependencies | **Partial** - extensive code, but provider callbacks, reconciliation and production configuration are unverified |
| Black/gold default and teal/white optional theme | No user-theme persistence model/API found | Existing light teal and dark teal CSS variables; local-only toggle | Flutter theme is a separate app theme and does not satisfy PWA preference | **Backend missing** for cross-device theme preference; **frontend partial** but wrong palettes/default and hidden signed-out toggle |
| Theme persistence across sessions/devices | No preference contract/model/API identified | `localStorage` theme key; reset to light on logout/bootstrap when unauthenticated | No evidence this stores PWA preference | **Backend missing** for cross-device sync; current local persistence is partial and reset behavior conflicts with requirement |
| Installable PWA and offline support | Not applicable to backend | No manifest/service worker found; local GET cache only | Native app is distinct | **Frontend missing** for verified installability/service-worker offline behavior |
| PostgreSQL schema and migrations | 51 ORM model files; 35 Alembic migration files; static revision scan found one head and no duplicate revision IDs | No direct DB access | No direct DB access | **Unverified** - schema/migration code is present; migration execution and live schema state not inspected |

## What this matrix does not establish

- A route or service wrapper is not proof that the connected workflow succeeds.
- A model is not proof that the relevant table exists in the deployed database.
- A frontend role check is not a substitute for backend authorization.
- No endpoint is proposed in this document. Requirements that lack a contract must be designed in a later phase.

## Evidence locations

- React route tree and page evidence: `frontend/pwa/src/App.jsx`, `src/pages/app/`, `src/pages/admin/`, `src/services/appService.js`, `src/services/adminService.js`.
- Flutter evidence: `frontend/flutter/lib/screens/`, `lib/features/`, `lib/core/api.dart` and `lib/core/constants/api_endpoints.dart`.
- Backend model/API evidence: `backend/app/models/`, `backend/app/schemas/`, `backend/app/api/v1/`, `backend/app/services/`, `backend/alembic/versions/`.
- Full static route declaration inventory and schema/dependency references: [PWA_BACKEND_API_INVENTORY.md](PWA_BACKEND_API_INVENTORY.md).
