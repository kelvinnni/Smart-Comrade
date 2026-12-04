# Smart Comrade PWA - Codebase Audit

**Scope:** inspection only, based on the current checkout on 24 November 2026. No application code, dependencies or database structures were changed.

## Executive finding

The current React source tree is `frontend/pwa/`. It is a React 19/Vite single-page application with one public site, shared authentication, student/lecturer/external routes and administration routes in the same `App.jsx`. This matches the product decision to keep one PWA. However, in the current Git working tree the older tracked `smart-comrade-pwa/` tree is deleted and `frontend/pwa/` is untracked. Treat this as a repository/provenance blocker: confirm the intended source of truth and restore/track the correct tree before implementation. The audit did not restore or stage either tree.

The React PWA's installed dependency tree builds and its five cache tests pass. Lint exits successfully with 45 warnings. A production build emits a 1.26 MB minified JavaScript chunk. These are code/build checks only; the backend and PostgreSQL were not runnable here, so feature operation against real data is unverified.

## Framework, dependencies and structure

- **React 19.3.1**, React DOM 19.3.1, **React Router 7.18.6**, **Vite 8.3.8** (installed; `package.json` uses compatible semver ranges), Axios 1.21.1, Tailwind CSS 4.3.5, React Hook Form 7.92.0, Yup 1.7.1, Recharts 3.11.0, Framer Motion 14.14.0, Lucide React 1.76.0, React Hot Toast 2.6.1 and Turnstile React 1.6.3.
- `src/App.jsx`: route tree and shared providers.
- `src/context/`: authentication and step-up authentication contexts.
- `src/services/`: Axios API client, application/admin service wrappers and session-scoped GET cache.
- `src/components/auth/`: route gate and Turnstile widget.
- `src/components/layout/`: public, authenticated and administration shells; navigation and theme toggle.
- `src/components/app/`, `src/components/admin/`, `src/components/landing/`: reusable UI.
- `src/pages/auth/`, `src/pages/app/`, `src/pages/admin/`, plus public pages under `src/pages/`.
- `src/index.css`: Tailwind v4 import, design variables and shared utilities.
- `public/`: favicon and icon SVGs. `index.html` is the document shell.

## Routes and dashboards

Routes are declared directly in `frontend/pwa/src/App.jsx`:

- Public: `/`, `/projects`, `/resources`, `/terms`, `/privacy`.
- Shared authentication: `/login`, `/register`, `/verify-email`, `/forgot-password`, `/reset-password`.
- Authenticated app: `/app` and child routes for assessments, assessment execution, assignments, results, catalog, notifications, events, opportunities, productivity, mentorship, projects, profile, teaching, classes, grading and assessment authoring. `/assessment/:assessmentId` is another assessment execution entry.
- Administration, in the same SPA: `/admin/*`, including regional dashboard/approvals, platform dashboard, analytics, pricing, environments, idempotency, rollout, kill switches, encryption, reports, moderation, incidents, users, config, audit, roles, academic structure, institutions, schools/courses/units, academic years/semesters, enrollments, institution transitions/subscriptions, unit approvals, break-glass and invitations.
- `/hub/super-admin` directly nests `AdminLayout`; that layout itself checks the authenticated user and admin role. `/hub/:hub` redirects to `/app`.

`RequireAuth` gates the app by `user_type` and the admin route by role codes. `AdminLayout` also checks for `regional_admin` or `super_admin`, and narrows regional admins to regional pages. Most visibility is role-based, not permission-code-based. This is a UI boundary only; backend dependencies must remain authoritative. `AppLayout` uses `user_type` and external subtype to construct navigation.

## State, authentication and API integration

- State is managed with React Context (`AuthContext`, `StepUpContext`) and page-local React state. No Redux/Zustand/query cache library is present.
- The browser stores the bearer token in `sessionStorage` (`sc_token`) and a user/role snapshot in `localStorage` (`sc_user`). Startup validates `/auth/me` and `/auth/me/roles`; role and permission codes are fetched from the backend. Logout calls `/auth/logout`, then clears local state. The Axios client reacts to non-auth 401s by clearing state and navigating to login. Client-side idle timeout is 30 minutes; backend session validity is checked per request.
- API calls use Axios with a 20-second timeout, JSON headers, `withCredentials: false`, `VITE_API_URL` and an `/api/v1` base. The Vite proxy targets `VITE_PROXY_TARGET` and strips `/api/v1` in development, thereby exercising the backend's legacy unversioned aliases. Production configuration is checked to require HTTPS when `VITE_API_URL` is set.
- `appService.js` and `adminService.js` centralize many API calls. They are handwritten wrappers, not generated from OpenAPI. Route/request drift remains possible; runtime OpenAPI generation was unavailable in this audit.
- Forms use React Hook Form and Yup in registration/auth and assessment management pages; inspect each page for coverage. Browser validation also appears in ad-hoc forms. There is no single form abstraction across all modules.
- The API services expose assessment/file-related calls and backend upload endpoints exist. The breadth and completeness of end-user PWA upload/download UI was not established by wrapper presence alone.
- Communication surfaces include notification pages and toast feedback. The current route tree has no dedicated direct-message/forum route, though backend APIs/models exist.

## PWA, offline and responsive behavior

- No `manifest.webmanifest`, service worker, Workbox configuration, or service-worker source was found under `frontend/pwa/public` or `src`. The current project should be treated as a React SPA, not as a verified installable/offline PWA.
- `src/services/cache.js` implements a small in-memory plus `sessionStorage` GET cache with expiry and user-scoped keys; `cache.test.mjs` covers scoping, expiry, clearing and account switching. This is not a service worker or full offline mutation queue.
- Responsive behavior is present through Tailwind breakpoint utilities, mobile navigation, overflow handling and responsive page layouts. It has not been verified across devices/browser automation.
- Styling uses Tailwind utilities and CSS variables in `index.css`, with shared application/admin components. Some screens still contain direct utility colors such as `text-white`, `bg-black`, `bg-slate-*`, `bg-yellow-*`, and hardcoded chart/brand choices; variable coverage needs a full migration before global brand changes.

## Themes against the confirmed requirement

Current global tokens are **light teal/white** by default and a **dark teal** variant, not the required default black/gold plus optional teal/white. `ThemeToggle` is hidden while signed out, labels the choice `Dark/Light`, and stores only `smart_comrade_theme` in local storage. `AuthContext.resetTheme()` writes `light` on no-token bootstrap, logout and auth failure; therefore the selection is reset rather than preserved across logout. No server-side theme preference was found, so cross-device sync is absent. A theme attribute is global, but hardcoded utility colors mean full coverage across modals, forms, tables, charts and admin screens is not assured.

The required theme choice must stay independent from authorization. Current UI code does not appear to derive roles from the theme, but the target theme architecture is not implemented.

## Reusable UI, unfinished areas and technical debt

- Reuse `AppUI.jsx`, `AdminUI.jsx`, layout shells, form service wrappers and Axios interceptors. The authenticated and admin components already coexist in one source tree and should remain one deployment/application.
- `AppUI` and `AdminUI` are separate primitive systems; review for duplicated buttons/cards/modals/forms before adding more primitives.
- Several pages have substantive API wiring, but route presence is not proof of end-to-end functionality. No backend-backed browser integration tests are present. Test coverage is limited to `cache.test.mjs` (five tests).
- The public hero references a route (`/about`) not registered in `App.jsx`; it will reach the catch-all redirect to `/`. Verify whether this link is stale or the route is missing.
- Assets include generic Vite/React SVGs and a Vite favicon still referenced by `index.html`; branding cleanup is outstanding.
- `vite.config.js` logs proxied request method/path and target in development. The build currently creates a large initial JavaScript chunk; route-level lazy loading/code splitting is not present in the route declarations.
- The current working tree has a large amount of unrelated staged/unstaged/untracked material. Do not infer that `frontend/pwa/` is canonical or that existing deletions are intentional without repository-owner review.

## Validation performed

- `npm.cmd ls --depth=0`: installed dependencies match the reported versions; no dependency installation was performed.
- `npm.cmd test`: passed, 5/5 tests.
- `npm.cmd run lint`: exit 0, 45 warnings: 29 `react(set-state-in-effect)`, 8 `react(incompatible-library)`, 5 `react(only-export-components)`, 2 `eslint(no-unused-vars)`, 1 `react-hooks(exhaustive-deps)`.
- `npm.cmd run build -- --outDir .audit-dist --emptyOutDir`: passed. Vite transformed 2,662 modules; initial JS bundle is 1,258.46 kB (331.03 kB gzip) and triggers the >500 kB chunk warning. The temporary output directory was removed after inspection.
- No browser, API, PostgreSQL or deployed environment was available. Runtime functionality is not claimed.

## Source references

- `frontend/pwa/package.json`, `package-lock.json`, `vite.config.js`, `index.html`
- `frontend/pwa/src/App.jsx`, `src/context/AuthContext.jsx`, `src/context/StepUpContext.jsx`
- `frontend/pwa/src/services/api.js`, `src/services/appService.js`, `src/services/adminService.js`, `src/services/cache.js`
- `frontend/pwa/src/components/auth/RequireAuth.jsx`, `src/components/layout/AdminLayout.jsx`, `AppLayout.jsx`, `ThemeToggle.jsx`
- `frontend/pwa/src/index.css`, `src/services/cache.test.mjs`
